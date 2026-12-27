#!/usr/bin/env python3
"""Ajouter des séances qui ont eu lieu et manquent à notre série — sur instruction.

`corrections_acceptees/` réécrit une bougie fausse et refuse d'en créer une ;
`seances_retirees/` retire une bougie sans séance. Ce registre couvre le cas
restant : une séance ouverte, établie sur pièce, absente de la série (Zellidja,
30/06 au 02/07/2026).

Quatre refus : un document d'un autre titre ; une séance hors de l'intérieur de
la série (prolonger est le travail du moteur) ; une séance déclarée annulée ou
sans cotation ; une séance déjà présente avec d'AUTRES valeurs. Le dernier
interdit l'écriture, comme pour une correction.

    python3 pipeline/seances_ajoutees.py ZLD --ecrire
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
AJOUTEES = RACINE / "datasets" / "seances_ajoutees"
CHAMPS = ("o", "h", "l", "c", "v")


def charger(ticker: str, dossier: Path | None = None) -> dict | None:
    f = (dossier or AJOUTEES) / f"{ticker}.json"
    if not f.exists():
        return None
    d = json.loads(f.read_text(encoding="utf-8"))
    if d.get("ticker") != ticker:
        raise ValueError(f"{f.name} porte le ticker « {d.get('ticker')} » : refus")
    return d


def appliquer(ticker: str, bougies: list[dict], dossier: Path | None = None,
              exclues: set | frozenset = frozenset()) -> tuple[list[dict], dict]:
    """Insère les séances nommées. `bougies` n'est pas muté."""
    doc = charger(ticker, dossier)
    r = {"ajoutees": [], "deja_presentes": [], "hors_serie": [], "refus": []}
    if doc is None or not bougies:
        return bougies, r
    par_date = {b["d"]: b for b in bougies}
    debut, fin = min(par_date), max(par_date)
    for ligne in doc.get("lignes", []):
        d, voulue = ligne["d"], ligne["ajoutee"]
        if d in par_date:
            etat = {k: par_date[d].get(k) for k in CHAMPS}
            if etat == voulue:
                r["deja_presentes"].append(d)
            else:
                r["refus"].append({"seance": d, "actuel": etat,
                                   "motif": "séance déjà présente avec d'autres valeurs que l'ajout reçu"})
        elif d in exclues or not debut < d < fin:
            r["hors_serie"].append(d)
        else:
            par_date[d] = {"d": d, **voulue}
            r["ajoutees"].append(d)
    if not r["ajoutees"]:
        return bougies, r
    return [par_date[d] for d in sorted(par_date)], r


def sans_ajouts(ticker: str, bougies: list[dict], dossier: Path | None = None) -> list[dict]:
    """La série d'avant l'ajout — sert à `verifier_correction.py`."""
    doc = charger(ticker, dossier) or {}
    ajouts = {ligne["d"]: ligne["ajoutee"] for ligne in doc.get("lignes", [])}
    return [b for b in bougies if {k: b.get(k) for k in CHAMPS} != ajouts.get(b["d"])]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tickers", nargs="+")
    ap.add_argument("--ecrire", action="store_true")
    a = ap.parse_args()
    for t in a.tickers:
        f = RACINE / "pipeline" / "candles" / f"{t}.json"
        out, r = appliquer(t, json.loads(f.read_text(encoding="utf-8")))
        if a.ecrire and r["ajoutees"] and not r["refus"]:
            f.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
        print(json.dumps({"ticker": t, **r}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
