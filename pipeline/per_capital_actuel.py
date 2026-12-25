#!/usr/bin/env python3
"""Le PER de l'exercice, relu avec le nombre d'actions d'aujourd'hui (25/12/2026).

Le PER affiché divise le cours par le bénéfice par action PUBLIÉ par la
société, donc sur les actions de l'exercice. Après une augmentation de capital
en numéraire postérieure à la clôture, un autre site qui divise la
capitalisation actuelle par le même bénéfice trouve un autre chiffre (Crédit
du Maroc : 11,4 publié, 12,2 sur 11 626 499 actions). Les deux sont exacts :
ce module écrit le second, pour l'expliquer à côté du premier.

Ne lit que des faits sur pièce : `bvc_config.HISTORIQUE_ACTIONS` (R11) et le
résultat net part du groupe relevé dans `datasets/etats_financiers/`.
Affichage seulement : `pe`, `pb` et le Score BVC n'en dépendent pas (R8).
"""
from __future__ import annotations

import json
from pathlib import Path

DOSSIERS = Path(__file__).resolve().parent.parent / "datasets" / "etats_financiers"


def per_capital_actuel(ticker: str, cours: float | None, au: str, historique: dict,
                       exercice: int = 2025, dossiers: Path = DOSSIERS) -> dict | None:
    """Le bloc `per_capital` d'un titre, ou None si son capital n'a pas changé
    en numéraire entre la clôture de l'exercice et `au` (date ISO)."""
    e = historique.get(ticker) or {}
    if not cours or e.get("denominateur_ambigu"):
        return None
    try:
        p = json.loads((dossiers / f"{ticker}.json").read_text(encoding="utf-8"))["periodes"][f"FY{exercice}"]
    except (OSError, ValueError, KeyError):
        return None
    rn = ((p.get("donnees") or {}).get("resultat_net_part_groupe") or {}).get("valeur_mdh")
    cloture = p.get("cloture") or f"{exercice}-12-31"
    mvts = sorted((m for m in e.get("mouvements", []) if cloture < m["date"] <= au), key=lambda m: m["date"])
    # Une division après la clôture change l'unité du cours : hors de ce calcul.
    if not mvts or any(m["nature"] != "numeraire" for m in mvts) or not rn or rn <= 0:
        return None
    actions = mvts[-1]["apres"]
    return {"valeur": round(cours * actions / (rn * 1e6), 1), "actions": actions,
            "actions_avant": mvts[0]["avant"], "date": mvts[-1]["date"],
            "resultat_mdh": rn, "exercice": exercice}
