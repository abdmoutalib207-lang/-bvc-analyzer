#!/usr/bin/env python3
"""Garde des deux collecteurs lancés à la main (fetch_historical_data, update_candles).

Compare les chandelles du dossier de travail à celles du dernier commit, liste ce qui
change, et REFUSE (sortie 1) :
  - une séance dont la date n'est pas au registre du MASI (date fabriquée, jour férié) ;
  - une séance retirée ;
  - un volume connu remplacé par un autre ou effacé : une correction de volume passe par
    `datasets/corrections_acceptees/`, avec sa pièce.
Sans refus, sortie 0 : la personne lit la liste, puis relance avec « Publier ».
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DOSSIER = "pipeline/candles"


def comparer(ticker: str, avant: list, apres: list, seances: set) -> tuple[list, list]:
    """(changements, refus) d'une série. `seances` : les séances du MASI, qui commencent à une
    date connue ; plus tôt, on ne peut pas juger et la ligne est refusée si elle est neuve."""
    a, b = ({str(x["d"])[:10]: x for x in s} for s in (avant, apres))
    changes, refus = [], []
    for d in sorted(a.keys() | b.keys()):
        x, y = a.get(d), b.get(d)
        if x == y:
            continue
        if y is None:
            refus.append(f"{ticker} {d} : séance retirée")
        elif x is None:
            changes.append(f"{ticker} {d} : ajoutée")
            if d not in seances:
                refus.append(f"{ticker} {d} : pas une séance connue du MASI")
        else:
            champs = [c for c in "ohlcv" if x.get(c) != y.get(c)]
            changes.append(f"{ticker} {d} : {'/'.join(champs)} modifié(s)")
            if x.get("v") and x.get("v") != y.get("v"):
                refus.append(f"{ticker} {d} : volume connu remplacé")
    return changes, refus


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=RACINE, check=True, capture_output=True, text=True).stdout


def main() -> int:
    seances = set(json.loads((RACINE / "pipeline" / "masi_history.json").read_text(encoding="utf-8"))["seances"])
    suivis = set(_git("ls-tree", "--name-only", "HEAD", f"{DOSSIER}/").split())
    presents = {f"{DOSSIER}/{p.name}" for p in (RACINE / DOSSIER).glob("*.json")}
    changes, refus = [], []
    for f in sorted(suivis | presents):
        avant = json.loads(_git("show", f"HEAD:{f}")) if f in suivis else []
        apres = json.loads((RACINE / f).read_text(encoding="utf-8")) if f in presents else []
        c, r = comparer(Path(f).stem, avant, apres, seances)
        changes += c
        refus += r
    print(f"Chandelles : {len(changes)} changement(s), {len(refus)} refus.")
    for titre, lignes in (("Refus", refus), ("Changements", changes)):
        if lignes:
            print(f"\n{titre} (200 premiers) :\n")
            print("\n".join(f"- {x}" for x in lignes[:200]))
    if refus:
        print("\nRien ne doit être publié : corriger la source ou passer par un registre.")
    return 1 if refus else 0


if __name__ == "__main__":
    sys.exit(main())
