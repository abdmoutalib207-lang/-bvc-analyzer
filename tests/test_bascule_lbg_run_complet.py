"""Run complet rejoué HORS RÉSEAU au 15/12/2026, jour où Label'Vie (LBV) est
radiée et Label Vie Groupe (LBG) cote pour la première fois — 08/12/2026.

Pilote repris de `tests/test_run_complet_comparaison_isolee.py` : le dépôt est
COPIÉ dans un dossier temporaire, toute connexion sortante échoue, et la source
IDBourse est « servie » localement à partir du data.json de la copie. Le run
tourne avec `BVC_DATE_ANALYSE=2026-12-15` : `bvc_config` construit l'univers de
ce jour-là (LBG à la place de LBV, `CONVERSIONS`).

Deux cas, parce que les deux arriveront :
1. la source SERT LBG (5 100, chg=0, vol=120 — le cas mesuré par la relecture) :
   LBV absente, LBG présente avec une variation calculée sur le cours
   d'admission de 5 019 (+1,61 %), et non le 0 de la source (R9) ;
2. la source NE SERT PAS LBG : LBV absente, et aucun prix figé publié pour LBG
   (ni la clôture de LBV, ni le cours d'admission, ni une table statique).

⚠️ Les cours servis sont ceux de data.json majorés de 0,5 % : identiques au
centime aux dernières bougies, ils déclencheraient le détecteur de séance
fantôme (`_recaler_seance_fantome`), qui ramènerait la séance au 08/12. Le
data.json du dépôt n'est jamais touché.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
JOUR = "2026-12-15"

PILOTE = '''
import socket, sys, json
sys.path.insert(0, ".")

def _refus(*a, **k):
    raise OSError("réseau interdit dans ce test")
socket.socket.connect = _refus
socket.getaddrinfo = _refus
import update_data as u

JOUR = "2026-12-15"
data = json.load(open("data.json"))
lignes = [{"name": t["symbol"], "url": "https://idbourse.invalid/instruments/" + u.IDB_TICKER_MAP.get(t["symbol"], t["symbol"]),
           "dernier_cours": round(t["price"] * 1.005, 2), "variation": 0.5, "volume_en_titres": str(t.get("vol") or 0),
           "ouverture": "", "capitalisation_boursiere": str((t.get("cap") or 0) * 1e6),
           "updated_at": JOUR + "T00:00:00"}
          # ⚠️ 15/12/2026 — LBG est exclue AUSSI : depuis la bascule, le data.json
          # généré la contient, et la servir ici faisait « coter » LBG dans le cas
          # où la source est censée ne pas la servir (5 019 × 1,005 = 5 044,09).
          for t in data["tickers"] if t["symbol"] not in ("LBV", "LBG") and t.get("price")]
if sys.argv[1] == "lbg_servie":
    lignes.append({"name": "LABEL VIE GROUPE", "url": "https://idbourse.invalid/instruments/LBG",
                   "dernier_cours": 5100.0, "variation": 0.0, "volume_en_titres": "120",
                   "ouverture": "5019", "capitalisation_boursiere": "", "updated_at": JOUR + "T00:00:00"})
u.idb_get = lambda endpoint, timeout=10: lignes if endpoint == "/api/proxy/get_all_data" else None
resultat = u.run(dry_run=False, push=False)
print("RUN_TERMINE" if resultat is not None else "RUN_SANS_ECRITURE")
'''


def _copier(dest: Path) -> Path:
    shutil.copytree(RACINE, dest, ignore=shutil.ignore_patterns(
        ".git", "node_modules", "__pycache__", ".pytest_cache", ".claude"))
    return dest


def _lancer(dossier: Path, mode: str) -> subprocess.CompletedProcess:
    (dossier / "_pilote.py").write_text(PILOTE, encoding="utf-8")
    env = {**os.environ, "BVC_DATE_ANALYSE": JOUR}
    return subprocess.run([sys.executable, "_pilote.py", mode], cwd=dossier, capture_output=True,
                          text=True, timeout=900, env=env)


def _avant_la_premiere_seance_de_lbg(dossier: Path) -> Path:
    """Remet la copie dans l'état du 15/12 AVANT toute cotation de LBG.

    ⚠️ 15/12/2026 — ce test a été écrit quand le dépôt ne contenait encore
    aucune trace de LBG. Depuis sa première séance, la copie en porte trois :
    une ligne dans data.json, une entrée du cache et une série de chandelles.
    Le moteur les reprenait légitimement (`data_json_precedent`, `candles`), et
    le cas « source muette » ne décrivait plus le premier jour. On les retire
    de la COPIE — le dépôt n'est jamais touché."""
    d = json.loads((dossier / "data.json").read_text(encoding="utf-8"))
    d["tickers"] = [t for t in d["tickers"] if t.get("symbol") != "LBG"]
    (dossier / "data.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    cache = dossier / "pipeline" / "historical_data.json"
    h = json.loads(cache.read_text(encoding="utf-8"))
    if h.pop("LBG", None) is not None:
        cache.write_text(json.dumps(h, ensure_ascii=False, indent=2), encoding="utf-8")
    (dossier / "pipeline" / "candles" / "LBG.json").unlink(missing_ok=True)
    return _sans_seance_posterieure(dossier)


def _sans_seance_posterieure(dossier: Path) -> Path:
    """Retire de la COPIE toute séance postérieure au 15/12.

    ⚠️ 15/12/2026 — ce test rejoue une journée FIXE sur un dépôt qui, lui,
    avance. Dès qu'une bougie du 16/12 existe, le cliquet de séance
    (`_cliquet_seance`) écarte, à juste titre, toutes les lignes datées du 15 :
    reproduit sur une copie avancée d'une séance, « 82 ligne(s) écartée(s) »,
    circuit breaker, rien d'écrit, et la garde de publication refusait le
    passage. Le moteur avait raison ; c'est la copie qui doit rester au 15/12
    (chandelles, cache, historique du MASI). Le dépôt n'est jamais touché."""
    for f in (dossier / "pipeline" / "candles").glob("*.json"):
        serie = json.loads(f.read_text(encoding="utf-8"))
        if isinstance(serie, list) and any(str(b.get("d") or "")[:10] > JOUR for b in serie):
            f.write_text(json.dumps([b for b in serie if str(b.get("d") or "")[:10] <= JOUR]),
                         encoding="utf-8")
    cache = dossier / "pipeline" / "historical_data.json"
    h = json.loads(cache.read_text(encoding="utf-8"))
    touche = False
    for v in h.values():
        if isinstance(v, dict) and isinstance(v.get("candles"), list):
            garde = [b for b in v["candles"] if str(b.get("d") or "")[:10] <= JOUR]
            if len(garde) != len(v["candles"]):
                v["candles"], touche = garde, True
    if touche:
        cache.write_text(json.dumps(h, ensure_ascii=False, indent=2), encoding="utf-8")
    masi = dossier / "pipeline" / "masi_history.json"
    m = json.loads(masi.read_text(encoding="utf-8"))
    if any(j > JOUR for j in m.get("seances", {})):
        m["seances"] = {j: v for j, v in m["seances"].items() if j <= JOUR}
        masi.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    return dossier


@pytest.fixture(scope="module")
def deux_runs(tmp_path_factory):
    base = tmp_path_factory.mktemp("bascule_lbg")
    servie = _avant_la_premiere_seance_de_lbg(_copier(base / "servie"))
    muette = _avant_la_premiere_seance_de_lbg(_copier(base / "muette"))
    return servie, muette, _lancer(servie, "lbg_servie"), _lancer(muette, "lbg_muette")


def _tickers(dossier: Path) -> dict:
    d = json.loads((dossier / "data.json").read_text(encoding="utf-8"))
    return {t["symbol"]: t for t in d["tickers"]}


def test_les_deux_runs_du_15_12_ecrivent_data_json(deux_runs):
    servie, muette, r_s, r_m = deux_runs
    assert "RUN_TERMINE" in r_s.stdout, r_s.stderr[-3000:]
    assert "RUN_TERMINE" in r_m.stdout, r_m.stderr[-3000:]


def test_source_servant_lbg_lbv_absente_lbg_variation_sur_5019(deux_runs):
    servie, _, r_s, _ = deux_runs
    t = _tickers(servie)
    assert "LBV" not in t, "LBV est radiée le 15/12 : elle ne doit plus être publiée"
    assert "LBG" in t, r_s.stderr[-3000:]
    g = t["LBG"]
    assert g["price"] == 5100.0
    assert g["_meta"]["prix_asof"] == JOUR and g["_meta"]["stale"] is False
    # R9 : la source dit 0 ; la variation sur le cours d'admission vaut +1,61 %
    assert g["chg"] == round((5100 - 5019) / 5019 * 100, 2) == 1.61
    # Score BVC : NON_CALCULABLE au 15/12 (semaine close le 11/12, aucune séance)
    sb = g.get("score_bvc") or {}
    assert sb.get("etat") == "NON_CALCULABLE" and sb.get("valeur") is None
    # la séance n'a pas été prise pour une séance fantôme
    assert sum(1 for x in t.values() if (x.get("_meta") or {}).get("prix_asof") == JOUR) >= 50


def test_source_muette_lbv_absente_aucun_prix_fige_pour_lbg(deux_runs):
    _, muette, r_m, _ = deux_runs
    t = _tickers(muette)
    assert "LBV" not in t, "LBV est radiée le 15/12 : elle ne doit plus être publiée"
    g = t.get("LBG")
    if g is not None:
        m = g.get("_meta") or {}
        # Aucun prix inventé : ni la clôture de LBV (3 650), ni le cours
        # d'admission (5 019), ni une table figée, ni un data.json précédent.
        assert not g.get("price"), f"prix publié sans cotation : {g.get('price')} ({m.get('source_prix')})"
        assert m.get("source_prix") not in ("static", "financial", "data_json_precedent", "historical")
        assert g.get("chg") in (None, 0, 0.0)
