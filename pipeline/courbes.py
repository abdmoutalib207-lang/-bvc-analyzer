#!/usr/bin/env python3
"""Petites courbes du classement : trois mois de clôtures par titre.

Demande d'Abd Moutalib du 25/12/2026. Le terminal lisait les chandelles d'un
titre à l'ouverture de sa fiche ; en lire 83 pour dessiner le classement
pèserait 4 Mo. Ce module en tire un seul petit fichier, `courbes.json` :

    {"au": "2026-12-25", "du": "2026-09-26",
     "titres": {"ADI": {"du": …, "au": …, "c": [378.0, …]}}}

Rien n'est calculé : ce sont les clôtures des chandelles, telles quelles. Un
titre qui a moins de `MINIMUM` clôtures sur la période n'a pas de courbe — on
ne prolonge pas une série, et un trait entre deux points ne décrit rien.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
CANDLES = RACINE / "pipeline" / "candles"
SORTIE = RACINE / "courbes.json"
JOURS = 90      # même fenêtre que le bouton « 3M » du graphique
MINIMUM = 5


def construire(dossier: Path = CANDLES) -> dict:
    series = {}
    for f in sorted(dossier.glob("*.json")):
        brut = json.loads(f.read_text(encoding="utf-8"))
        points = brut if isinstance(brut, list) else brut.get("candles", [])
        series[f.stem] = [(p["d"], p["c"]) for p in points if p.get("c")]
    dates = [s[-1][0] for s in series.values() if s]
    if not dates:
        raise ValueError("aucune chandelle lue")
    au = max(dates)
    du = (date.fromisoformat(au) - timedelta(days=JOURS)).isoformat()
    titres = {}
    for sym, s in series.items():
        s = [(d, c) for d, c in s if d >= du]
        if len(s) >= MINIMUM:
            titres[sym] = {"du": s[0][0], "au": s[-1][0], "c": [c for _, c in s]}
    return {"du": du, "au": au, "titres": titres}


def ecrire(sortie: Path = SORTIE, dossier: Path = CANDLES) -> int:
    doc = construire(dossier)
    sortie.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return len(doc["titres"])


if __name__ == "__main__":
    print(f"courbes.json : {ecrire()} titres")
