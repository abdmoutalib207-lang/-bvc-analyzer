"""Quels fonds propres servent au P/B et au ROE — 24/12/2026.

Module à part : le moteur ne lit pas `pipeline/etats_publies.py` (voir
tests/test_etats_publies.py, « hors moteur »)."""

from __future__ import annotations


def fonds_propres_pour_ratio(donnees: dict) -> dict:
    """La cellule de fonds propres part du groupe qui sert au P/B et au ROE.

    Le total imprimé par la société, sauf quand il n'existe pas (Jet Contractors,
    Marsa Maroc… n'impriment que l'ensemble) ou quand il porte sur une autre base
    (BCP : fonds spéciaux de garantie compris) : la somme des lignes du bilan,
    dont chaque terme a sa page."""
    c = donnees.get("capitaux_propres_part_groupe") or {}
    somme = donnees.get("capitaux_propres_pg_somme") or {}
    if somme.get("valeur_mdh") is not None and (c.get("valeur_mdh") is None or c.get("base_differente_des_ratios")):
        return somme
    return c
