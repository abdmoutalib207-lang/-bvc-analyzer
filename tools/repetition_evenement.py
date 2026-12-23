#!/usr/bin/env python3
"""Répétition générale d'un jour d'événement de cote — lot 1c (19/12/2026).

POURQUOI
────────
Le 15/12/2026, jour de la bascule Label'Vie (LBV) → Label Vie Groupe (LBG),
quinze passages d'`update_bvc` ont été refusés de 07h26 à 18h55 : le terminal
est resté sur le 14/12 pendant 27 heures (#412). Le registre (`CONVERSIONS`)
était juste, et le moteur avait même été rejoué au 15/12 dès le 08/12
(`tests/test_bascule_lbg_run_complet.py`). Ce qui n'avait jamais été joué,
c'est la GARDE — la suite de tests entière — sur le fichier que le moteur
produirait ce jour-là. Six tests relisaient l'univers d'avant.

Le 16/11 (introduction de JET ENERGY), même famille : le titre n'était dans
aucun registre, et la publication a été bloquée 16 heures (#357).

CE QUE FAIT LA RÉPÉTITION
─────────────────────────
Pour un jour J (une date d'INTRODUCTIONS, de CONVERSIONS, ou n'importe quelle
séance) :
  1. copie le dépôt dans un dossier temporaire — le dépôt n'est jamais touché ;
  2. retire de la copie toute séance ≥ J (chandelles, cache, MASI) et toute
     ligne d'un titre qui n'existe pas encore à J ;
  3. fait tourner le MOTEUR hors réseau avec `BVC_DATE_ANALYSE=J` : l'univers
     est celui de J (`bvc_config.univers_au`). Les deux sources de tête sont
     simulées par le chemin réel du moteur — CDG (chandelier complet et
     indice MASI, réponses HTTP imitées) et IDBourse (cours et
     capitalisation) — à partir du data.json de la copie : +0,5 % (sinon le
     détecteur de séance fantôme ramènerait la séance à la veille), un titre
     admis à J à son prix d'introduction +1 %, un titre radié à J absent.
     Volume de l'indice = somme des montants par titre : les recoupements
     de la synthèse passent, ce n'est pas ce que la répétition éprouve.
     Un titre sans échange la veille ne cote pas. L'horloge de chaque
     interpréteur de la copie est fixée à J 18h05, heure de Casablanca
     (voir HORLOGE) ;
  4. lance la GARDE de publication (`-m "not registre_exterieur"`) sur le
     résultat, comme `update_bvc` le fera ce jour-là ;
  5. rend la liste des tests en échec.

À lancer sur la PR qui inscrit l'événement au registre, et de nouveau la veille.
Sortie 0 : la garde passerait ; 1 : elle refuserait (liste écrite) ; 2 : la
répétition elle-même n'a pas pu tourner.

    python3 tools/repetition_evenement.py 2026-12-15
    python3 tools/repetition_evenement.py 2026-12-15 --garder   # garde la copie
    python3 tools/repetition_evenement.py 2026-12-15 -- -x tests/test_univers.py
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

PILOTE = r'''
import json, socket, sys
sys.path.insert(0, ".")

def _refus(*a, **k):
    raise OSError("réseau interdit pendant la répétition")
socket.socket.connect = _refus
socket.getaddrinfo = _refus
import update_data as u

JOUR, ADMIS, RADIES = sys.argv[1], json.loads(sys.argv[2]), set(json.loads(sys.argv[3]))
J_FR = "/".join(reversed(JOUR.split("-")))
data = json.load(open("data.json"))

# Un titre échangé la veille « cote » à J : +0,5 %, sur sa quantité de la veille.
# Un titre sans échange la veille ne cote pas à J (quantité 0) : il en faut,
# certains contrôles portent justement sur eux. Un titre admis à J cote à son
# prix d'introduction +1 %.
cotes = {}
for t in data["tickers"]:
    s = t["symbol"]
    if s in RADIES or s in ADMIS or not t.get("price"):
        continue
    q = int(t.get("vol") or 0)
    r = float(t["price"])
    cotes[s] = (r, round(r * 1.005, 2) if q > 0 else r, q, (t.get("cap") or 0) * 1e6, t.get("name") or s)
for tk, prix in ADMIS.items():
    cotes[tk] = (float(prix), round(float(prix) * 1.01, 2), 100, 0, tk)
echanges = {s: v for s, v in cotes.items() if v[2] > 0}

# ── IDBourse (cours + capitalisation) ──────────────────────────────────────
lignes_idb = [{"name": s, "url": "https://idbourse.invalid/instruments/" + u.IDB_TICKER_MAP.get(s, s),
               "dernier_cours": c, "variation": round((c / r - 1) * 100, 2),
               "volume_en_titres": str(q), "ouverture": str(r),
               "capitalisation_boursiere": str(cap) if cap else "",
               "updated_at": JOUR + "T00:00:00"}
              for s, (r, c, q, cap, _) in cotes.items()]

# ── CDG : MARKET-RESUME (chandelier complet) et INDICE-SYNTHESE (MASI) ─────
lignes_cdg = [{"Symbol": u.IDB_TICKER_MAP.get(s, s), "Libelle": nom, "Cours": c,
               "Variation": round((c / r - 1) * 100, 2), "CoursDeReferance": r,
               "Ouverture": r, "PlusHaut": max(r, c), "PlusBas": min(r, c),
               "QteEchangee": q, "Volumes": round(q * c, 2), "SeuilBas": "", "SeuilHaut": "",
               "DateDernierCours": J_FR + " 15:30:00"}
              for s, (r, c, q, cap, nom) in echanges.items()]
# CDG laisse VIDES les champs d'un titre qui n'a pas coté (seule la référence
# est remplie) : c'est ce qui le déclare non coté.
lignes_cdg += [{"Symbol": u.IDB_TICKER_MAP.get(s, s), "Libelle": nom, "Cours": "",
                "Variation": "", "CoursDeReferance": r, "Ouverture": "", "PlusHaut": "",
                "PlusBas": "", "QteEchangee": "", "Volumes": "", "SeuilBas": "", "SeuilHaut": "",
                "DateDernierCours": ""}
               for s, (r, c, q, cap, nom) in cotes.items() if s not in echanges]
volume = round(sum(l["Volumes"] for l in lignes_cdg if l["Volumes"] != ""), 2)
m = data.get("masi") or {}
hist = json.load(open("pipeline/marche_history.json")).get("seances", {})
veille_m = hist[max(hist)] if hist else {}
v0 = float(m.get("value") or veille_m.get("cours") or 0)
indice = {"Libelle": "MASI", "Cours": round(v0 * 1.005, 4), "CoursVeille": v0,
          "VariationP": 0.5, "VariationV": round(v0 * 0.005, 4),
          "NbrHausse": len(echanges), "NbrBaisse": 0, "NbrInchange": 0,
          "NbrValeur": len(echanges), "NbrTransaction": len(echanges),
          "QteEchange": sum(v[2] for v in echanges.values()), "Volume": volume,
          "PlusBas": v0, "PlusHaut": round(v0 * 1.005, 4),
          "PlusHautAnnee": veille_m.get("plus_haut_annee"), "PlusBasAnnee": veille_m.get("plus_bas_annee"),
          "CoursPremiereCotation": veille_m.get("cloture_annee_precedente"),
          "DateCotation": J_FR + " 08:03:01"} if v0 else None

class _Reponse:
    status_code = 200
    def __init__(self, corps): self._corps = corps
    def json(self): return self._corps

_post_reel = u.requests.post
def _post(url, json=None, **k):
    if url == u.CDG_API and json:
        action = json["ACTIONS"][0]["ACTION"]["NAME"]
        params = {p["NAME"]: p["VALUE"] for p in json["ACTIONS"][0]["PARAMS"]}
        if action == "MARKET-RESUME":
            return _Reponse([{action: {"Valid": True, "Data": lignes_cdg}}])
        if action == "INDICE-SYNTHESE" and params.get("Indice_") == "MASI" and indice:
            return _Reponse([{action: {"Valid": True, "Data": [indice]}}])
    return _post_reel(url, json=json, **k)        # refusé : réseau coupé
u.requests.post = _post
u.idb_get = lambda endpoint, timeout=10: lignes_idb if endpoint == "/api/proxy/get_all_data" else None
resultat = u.run(dry_run=False, push=False)
print("RUN_TERMINE" if resultat is not None else "RUN_SANS_ECRITURE")
'''


# Horloge de la copie. Le moteur lit l'heure réelle à plusieurs endroits
# (`datetime.now()` : semaine close du Score BVC, bougie de la séance du jour,
# horodatage). Rejouer J un autre jour faussait la répétition dans les deux
# sens, mesuré le 19/12 sur le 15/12 :
#   - après J, la semaine de J est déjà close → Score BVC de LBG « PARTIEL »
#     au lieu de « NON_CALCULABLE », un échec qui n'a pas eu lieu le 15/12 ;
#   - avant J (l'usage normal : répéter la veille), `preparer()` ignore une
#     séance postérieure à aujourd'hui → aucune bougie écrite.
# Ce module est chargé au démarrage de CHAQUE interpréteur Python de la copie
# (moteur, garde, et les moteurs que certains tests relancent eux-mêmes) par
# PYTHONPATH. Il charge d'abord le sitecustomize du système qu'il masque.
HORLOGE = r"""
import importlib.util as _iu, os as _os, sys as _sys
_ici = _os.path.dirname(_os.path.abspath(__file__))
for _p in _sys.path:
    _f = _os.path.join(_p or ".", "sitecustomize.py")
    if _os.path.abspath(_p or ".") != _ici and _os.path.isfile(_f):
        _spec = _iu.spec_from_file_location("_sitecustomize_systeme", _f)
        _spec.loader.exec_module(_iu.module_from_spec(_spec))
        break

_instant = _os.environ.get("BVC_REPETITION_HORLOGE")
if _instant:
    # pandas bâtit son Timestamp en C sur la classe `datetime` réelle : le
    # remplacer avant son import fait planter l'interpréteur (segfault mesuré
    # le 19/12). On le charge donc d'abord ; `pd.Timestamp.now()` garde
    # l'horloge réelle (limite écrite dans la procédure).
    try:
        import pandas as _pd  # noqa: F401
    except Exception:
        pass
    import datetime as _dt
    _Reel, _ReelJour = _dt.datetime, _dt.date
    _fixe = _Reel.fromisoformat(_instant)
    _depart = _Reel.now(_dt.timezone.utc)

    class _Horloge(_Reel):
        @classmethod
        def now(cls, tz=None):
            t = _fixe + (_Reel.now(_dt.timezone.utc) - _depart)
            t = t.astimezone(tz) if tz else t.astimezone().replace(tzinfo=None)
            return cls(t.year, t.month, t.day, t.hour, t.minute, t.second,
                       t.microsecond, t.tzinfo)
        @classmethod
        def today(cls):
            return cls.now()
        @classmethod
        def utcnow(cls):
            return cls.now(_dt.timezone.utc).replace(tzinfo=None)

    class _Jour(_ReelJour):
        @classmethod
        def today(cls):
            t = _Horloge.now()
            return cls(t.year, t.month, t.day)

    _dt.datetime, _dt.date = _Horloge, _Jour
"""


def evenements(jour: str) -> dict:
    """Ce que les registres prévoient pour `jour`, lu dans la vue unique
    `bvc_config.evenements_cote()`. Sur un état du dépôt antérieur au 19/12
    (rejeu d'un incident), la vue n'existe pas : lecture directe des registres."""
    sys.path.insert(0, str(RACINE))
    import bvc_config as c
    if hasattr(c, "evenements_cote"):
        ev = c.evenements_cote(jour, jour)
        admis = {e["ticker"]: float(e["prix"]) for e in ev
                 if e["nature"] == "introduction" and e.get("prix") is not None}
        radies = sorted({e["ticker"] for e in ev
                         if e["nature"] in ("conversion_radiation", "radiation")})
        conversions = {e["ticker"]: e["vers"] for e in ev if e["nature"] == "conversion_radiation"}
        autres = [e for e in ev if e["nature"] in ("suspension", "reprise", "split")]
    else:
        admis = {tk: float(e["prix"]) for tk, e in c.INTRODUCTIONS.items() if e.get("date") == jour}
        radies = sorted([a for a, e in c.CONVERSIONS.items() if e.get("date") == jour]
                        + [t for t, e in c._VALEURS_RADIEES_ECRITES.items() if e.get("date") == jour])
        conversions = {a: e["vers"] for a, e in c.CONVERSIONS.items() if e.get("date") == jour}
        autres = []
    return {"jour": jour, "admis": admis, "radies": radies, "conversions": conversions,
            "autres": autres}


def instant_du_soir(jour: str) -> str:
    """J à 18h05 heure de Casablanca (le filet du soir), en UTC avec son décalage."""
    from datetime import datetime, timedelta, timezone
    sys.path.insert(0, str(RACINE))
    import bvc_config as c
    h = c.decalage_maroc(jour) if hasattr(c, "decalage_maroc") else 0
    local = datetime.fromisoformat(f"{jour}T18:05:00").replace(tzinfo=timezone(timedelta(hours=h)))
    return local.isoformat()


def copier(dest: Path) -> Path:
    shutil.copytree(RACINE, dest, ignore=shutil.ignore_patterns(
        ".git", "node_modules", "__pycache__", ".pytest_cache", ".ci", "worktrees"))
    # Un index git, sans historique : plusieurs tests relisent `git ls-files`
    # (skills versionnés, fichiers suivis). Sans lui ils échoueraient pour une
    # raison qui n'existe pas en production.
    subprocess.run(["git", "init", "-q"], cwd=dest, check=True)
    subprocess.run(["git", "add", "-A"], cwd=dest, check=True)
    # … et UN commit : la quarantaine lit l'état publié par `git show HEAD:…`
    # (tests/test_quarantaine_titres.py). Constaté le 23/12/2026 (Watec).
    subprocess.run(["git", "-c", "user.name=repetition", "-c", "user.email=repetition@localhost",
                    "-c", "commit.gpgsign=false", "commit", "-q", "-m", "état publié"],
                   cwd=dest, check=True)
    return dest


def ramener_avant(dossier: Path, jour: str, admis: list) -> dict:
    """La copie dans l'état de la veille de `jour` : aucune séance ≥ jour, aucun
    titre admis à `jour`. Rend ce qui a été retiré."""
    retire = {"bougies": 0, "titres": []}
    for f in (dossier / "pipeline" / "candles").glob("*.json"):
        if f.stem in admis:
            f.unlink()
            retire["titres"].append(f.stem)
            continue
        serie = json.loads(f.read_text(encoding="utf-8"))
        if isinstance(serie, list):
            garde = [b for b in serie if str(b.get("d") or "")[:10] < jour]
            if len(garde) != len(serie):
                retire["bougies"] += len(serie) - len(garde)
                f.write_text(json.dumps(garde), encoding="utf-8")
    cache = dossier / "pipeline" / "historical_data.json"
    if cache.exists():
        h = json.loads(cache.read_text(encoding="utf-8"))
        for tk in admis:
            h.pop(tk, None)
        for v in h.values():
            if isinstance(v, dict) and isinstance(v.get("candles"), list):
                v["candles"] = [b for b in v["candles"] if str(b.get("d") or "")[:10] < jour]
        cache.write_text(json.dumps(h, ensure_ascii=False, indent=2), encoding="utf-8")
    for nom in ("masi_history.json", "marche_history.json"):
        f = dossier / "pipeline" / nom
        if f.exists():
            m = json.loads(f.read_text(encoding="utf-8"))
            if isinstance(m.get("seances"), dict):
                m["seances"] = {j: v for j, v in m["seances"].items() if j < jour}
                f.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    d = json.loads((dossier / "data.json").read_text(encoding="utf-8"))
    d["tickers"] = [t for t in d["tickers"] if t.get("symbol") not in admis]
    (dossier / "data.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return retire


def echecs_pytest(sortie: str) -> list[str]:
    return sorted({m.group(1) for m in re.finditer(r"^(?:FAILED|ERROR) (\S+)", sortie, re.MULTILINE)})


def repeter(jour: str, args_pytest: list[str], garder: bool = False) -> dict:
    ev = evenements(jour)
    base = Path(tempfile.mkdtemp(prefix=f"repetition_{jour}_"))
    dossier = copier(base / "depot")
    rapport = {**ev, "copie": str(dossier) if garder else None}
    try:
        rapport["retire"] = ramener_avant(dossier, jour, list(ev["admis"]))
        (dossier / "_pilote.py").write_text(PILOTE, encoding="utf-8")
        (dossier / ".repetition").mkdir()
        (dossier / ".repetition" / "sitecustomize.py").write_text(HORLOGE, encoding="utf-8")
        env = {**os.environ, "BVC_DATE_ANALYSE": jour,
               "BVC_REPETITION_HORLOGE": instant_du_soir(jour),
               "PYTHONPATH": os.pathsep.join(filter(None, [str(dossier / ".repetition"),
                                                           os.environ.get("PYTHONPATH")]))}
        rapport["horloge"] = env["BVC_REPETITION_HORLOGE"]
        run = subprocess.run([sys.executable, "_pilote.py", jour, json.dumps(ev["admis"]),
                              json.dumps(ev["radies"])], cwd=dossier, env=env,
                             capture_output=True, text=True, timeout=1200)
        if "RUN_TERMINE" not in run.stdout:
            rapport.update(moteur="échec", detail=(run.stderr or run.stdout)[-3000:])
            return rapport
        d = json.loads((dossier / "data.json").read_text(encoding="utf-8"))
        symboles = {t["symbol"] for t in d["tickers"]}
        rapport["moteur"] = "terminé"
        rapport["titres_publies"] = len(symboles)
        rapport["admis_publies"] = sorted(set(ev["admis"]) & symboles)
        rapport["radies_encore_publies"] = sorted(set(ev["radies"]) & symboles)
        garde = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider",
                                "--tb=line", "-m", "not registre_exterieur", *args_pytest],
                               cwd=dossier, env=env, capture_output=True, text=True, timeout=3000)
        rapport["garde"] = "passerait" if garde.returncode == 0 else "refuserait"
        rapport["echecs"] = echecs_pytest(garde.stdout)
        if garde.returncode not in (0, 1):
            rapport["detail"] = garde.stdout[-3000:] + garde.stderr[-2000:]
        return rapport
    finally:
        if not garder:
            shutil.rmtree(base, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args[0]):
        print(__doc__.strip().splitlines()[-3], file=sys.stderr)
        return 2
    jour, reste = args[0], args[1:]
    garder = "--garder" in reste
    args_pytest = reste[reste.index("--") + 1:] if "--" in reste else []
    r = repeter(jour, args_pytest, garder)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    if r.get("moteur") != "terminé":
        return 2
    return 0 if r.get("garde") == "passerait" else 1


if __name__ == "__main__":
    sys.exit(main())
