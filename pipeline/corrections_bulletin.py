#!/usr/bin/env python3
"""Champs de bougies corrigés sur le bulletin de la cote de la Bourse — 27/12/2026.

`corrections_acceptees/` réimpose des bougies ENTIÈRES, un document et un export
d'opérateur par titre. Ici la pièce est commune à tous les titres (le bulletin de
la séance) et l'erreur porte sur un seul champ : un volume recopié de la veille
sur un titre non échangé, une ouverture relevée après la première transaction.
D'où un registre unique, un CHAMP par ligne : `datasets/corrections_bulletin.json`.

Mêmes règles que les corrections réceptionnées : une séance absente est signalée,
jamais créée ; un champ qui ne vaut ni l'ancienne ni la nouvelle valeur est
refusé, et un refus interdit l'écriture de la série. Réappliqué avant chaque
écriture par `candle_write_policy.py`, sinon le prochain import le déferait.

    python3 pipeline/corrections_bulletin.py --ecrire
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
REGISTRE = RACINE / "datasets" / "corrections_bulletin.json"
CHAMPS = ("o", "h", "l", "v")          # jamais la clôture : aucune n'était fausse


def lignes(ticker: str | None = None, registre: Path | None = None) -> list[dict]:
    f = registre or REGISTRE
    if not f.exists():
        return []
    doc = json.loads(f.read_text(encoding="utf-8"))
    return [x for x in doc["lignes"] if ticker is None or x["titre"] == ticker]


def titres(registre: Path | None = None) -> list[str]:
    return sorted({x["titre"] for x in lignes(registre=registre)})


def appliquer(ticker: str, bougies: list[dict], registre: Path | None = None,
              retablir: bool = False) -> tuple[list[dict], dict]:
    """Réimpose les champs corrigés. `bougies` n'est pas muté.

    `retablir=True` rend la série d'AVANT (mesure de l'effet)."""
    r = {"corrections": 0, "deja_conformes": 0, "seances_absentes": [], "refus": []}
    a_faire = lignes(ticker, registre)
    if not a_faire:
        return bougies, r
    voulu, ancien = ("remplace", "corrige") if retablir else ("corrige", "remplace")
    par_date = {b.get("d"): i for i, b in enumerate(bougies)}
    out = list(bougies)
    for x in a_faire:
        if x["champ"] not in CHAMPS:
            raise ValueError(f"{ticker} {x['d']} : champ « {x['champ']} » non corrigeable")
        i = par_date.get(x["d"])
        if i is None:
            r["seances_absentes"].append(x["d"])
            continue
        actuel = out[i].get(x["champ"])
        if actuel == x[voulu]:
            r["deja_conformes"] += 1
        elif actuel == x[ancien]:
            out[i] = {**out[i], x["champ"]: x[voulu]}
            r["corrections"] += 1
        else:
            r["refus"].append({"seance": x["d"], "champ": x["champ"], "actuel": actuel,
                               "motif": "ni l'ancienne ni la nouvelle valeur : la série a "
                                        "changé depuis la lecture du bulletin"})
    return out, r


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ecrire", action="store_true")
    a = ap.parse_args()
    for t in titres():
        f = RACINE / "pipeline" / "candles" / f"{t}.json"
        out, r = appliquer(t, json.loads(f.read_text(encoding="utf-8")))
        if a.ecrire and r["corrections"] and not r["refus"]:
            f.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
        print(t, json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
