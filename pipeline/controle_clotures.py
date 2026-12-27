#!/usr/bin/env python3
"""Nos clôtures contre le bulletin de la cote de la Bourse — 27/12/2026.

Demandé par l'audit du 26/12/2026 (Mo2) : les 83 clôtures relues chaque soir
contre la Bourse elle-même, alerte au-delà de trois écarts. Le bulletin est la
pièce officielle de la séance ; nos cours viennent d'une société de bourse et
d'IDBourse. C'est donc une vérification EXTÉRIEURE, pas un second avis de la
même source.

    python pipeline/controle_clotures.py --seances            → les 2 dernières séances
    python pipeline/controle_clotures.py --dossier D          → lit D/AAAA-MM-JJ.pdf

Deux séances, parce que la Bourse réécrit chaque bulletin le lendemain à 15 h
(en-tête Last-Modified, relevé sur 13 séances de suite en décembre 2026) : si
celui du soir n'est pas encore là, la veille est au moins vérifiée.

Pour chaque action du bulletin (appariée par ISIN, jamais par nom ni par code) :
  T   titre échangé      → notre bougie existe, clôture au centime ;
  NT  titre non échangé  → pas de bougie, ou une bougie à volume nul ;
  S   suspendu           → idem.
Ouverture, plus haut et plus bas sont comparés aussi, mais ne sont que LISTÉS :
l'alerte ne porte que sur les clôtures.

Rejoué le 27/12/2026 sur 135 bulletins, du 01/06 au 25/12/2026 : 8 825 clôtures
échangées comparées, aucune fausse. Seuls écarts : Bank of Africa avant le
22/10 (série ajustée de l'attribution gratuite, 43/44) et 34 volumes recopiés
du 22 au 28/09. Depuis le 22/10 : aucun écart, donc aucune fausse alerte.

Il n'écrit rien dans le dépôt et ne corrige rien (R11 : une correction se fait
sur la pièce, à la main). Code de sortie : 1 au-delà de MAX_ECARTS clôtures en
écart, ou si le bulletin lu n'est pas exploitable ; 0 sinon. Un bulletin pas
encore en ligne n'est pas une erreur de NOS cours : il est dit, sans alerte.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from bvc_config import ISIN_MAP, univers_au  # noqa: E402

CANDLES = RACINE / "pipeline" / "candles"
MAX_ECARTS = 3
TOL = 0.005
MIN_ACTIONS = 60        # en dessous, le bulletin est mal lu : on ne conclut pas
CHAMPS = (("o", "ouverture"), ("h", "haut"), ("l", "bas"))


def bougies(ticker: str, dossier: Path = CANDLES) -> dict:
    try:
        s = json.loads((dossier / f"{ticker}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {b["d"]: b for b in s if isinstance(b, dict) and b.get("d")} if isinstance(s, list) else {}


def dernieres_seances(n: int = 2, dossier: Path = CANDLES) -> list:
    """Les `n` séances les plus récentes portées par nos bougies, la dernière en tête."""
    jours = set()
    for f in dossier.glob("*.json"):
        jours.update(sorted(bougies(f.stem, dossier))[-n:])
    return sorted(jours, reverse=True)[:n]


def comparer(cote: dict, lire=bougies, univers=None) -> dict:
    """Fonction pure : `cote` vient de `bulletin_cote.lire_cote`."""
    jour = cote["seance"]
    titres = list(univers if univers is not None else univers_au(jour))
    actions, res = cote["actions"], {
        "seance": jour, "numero": cote.get("numero"), "compares": 0, "echanges": 0,
        "clotures": [], "extremes": [], "absents_du_bulletin": [],
        "illisibles": list(cote.get("illisibles") or [])}
    for t in titres:
        x = actions.get(ISIN_MAP.get(t))
        if x is None:
            res["absents_du_bulletin"].append(t)
            continue
        res["compares"] += 1
        b = lire(t).get(jour)
        if x["statut"] != "T":
            if b is not None and (b.get("v") or 0) > 0:
                res["clotures"].append({"titre": t, "nous": b.get("c"), "bourse": None,
                                        "motif": f"{b['v']} titres chez nous, non échangé à la Bourse"})
            continue
        res["echanges"] += 1
        if b is None:
            res["clotures"].append({"titre": t, "nous": None, "bourse": x["cloture"],
                                    "motif": "séance absente de nos bougies"})
            continue
        if b.get("c") is None or x["cloture"] is None or abs(b["c"] - x["cloture"]) > TOL:
            res["clotures"].append({"titre": t, "nous": b.get("c"), "bourse": x["cloture"],
                                    "motif": "clôture différente"})
        for k, nom in CHAMPS:
            if b.get(k) is None or x[nom] is None or abs(b[k] - x[nom]) > TOL:
                res["extremes"].append({"titre": t, "champ": nom, "nous": b.get(k), "bourse": x[nom]})
    return res


def verdict(res: dict, attendue: str | None = None) -> tuple[bool, str]:
    """(conforme, phrase). Un bulletin mal lu n'est jamais un « tout va bien »."""
    if attendue and res["seance"] != attendue:
        return False, f"le bulletin lu porte la séance {res['seance']}, {attendue} attendue"
    if res["illisibles"]:
        return False, f"{len(res['illisibles'])} ligne(s) du bulletin illisible(s)"
    if res["compares"] < MIN_ACTIONS:
        return False, f"{res['compares']} titres lus au bulletin, {MIN_ACTIONS} au moins attendus"
    n = len(res["clotures"])
    return n <= MAX_ECARTS, (f"{res['compares']} titres comparés, {res['echanges']} échangés, "
                             f"{n} clôture(s) en écart (alerte au-delà de {MAX_ECARTS})")


def rapport(res: dict, ok: bool, phrase: str) -> str:
    L = [f"### Clôtures contre le bulletin de la cote n° {res['numero']} — séance du {res['seance']}", "",
         ("✅ " if ok else "❌ ") + phrase, ""]
    if res["clotures"]:
        L += ["| titre | nous | Bourse | motif |", "|---|---:|---:|---|"]
        L += [f"| {e['titre']} | {e['nous']} | {e['bourse']} | {e['motif']} |" for e in res["clotures"]]
        L.append("")
    if res["extremes"]:
        L.append("Ouverture, plus haut, plus bas (sans alerte) : " + " ; ".join(
            f"{e['titre']} {e['champ']} {e['nous']} contre {e['bourse']}" for e in res["extremes"]))
    if res["absents_du_bulletin"]:
        L.append("Absents du bulletin : " + ", ".join(res["absents_du_bulletin"]))
    if res["illisibles"]:
        L += ["Lignes illisibles :"] + [f"- `{x}`" for x in res["illisibles"]]
    return "\n".join(L) + "\n"


def _dire(texte: str) -> None:
    print(texte)
    resume = os.environ.get("GITHUB_STEP_SUMMARY")
    if resume:
        with open(resume, "a", encoding="utf-8") as fh:
            fh.write(texte + "\n")


def controler(seance: str, pdf_chemin: Path) -> bool:
    import pdfplumber
    from pipeline.bulletin_cote import lire_cote
    with pdfplumber.open(pdf_chemin) as pdf:
        cote = lire_cote(pdf)
    if not cote["seance"]:
        _dire(f"❌ Bulletin du {seance} : aucune cote lisible, la mise en page a changé.")
        return False
    res = comparer(cote)
    ok, phrase = verdict(res, seance)
    _dire(rapport(res, ok, phrase))
    return ok


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seances", action="store_true")
    ap.add_argument("--dossier", type=Path)
    a = ap.parse_args(argv)
    jours = dernieres_seances()
    if a.seances or not a.dossier:
        print("\n".join(jours))
        return 0 if jours else 1
    ok, lus = True, 0
    for j in jours:
        f = a.dossier / f"{j}.pdf"
        if f.is_file():
            lus += 1
            ok = controler(j, f) and ok
        else:
            _dire(f"⚠️ Clôtures du {j} NON vérifiées : bulletin de la cote pas en ligne.")
    if not lus:
        # Le site d'un tiers en panne n'est pas une erreur de nos cours : dit, sans alerte.
        print("::warning::Clôtures non vérifiées : aucun bulletin de la cote lisible ce soir.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
