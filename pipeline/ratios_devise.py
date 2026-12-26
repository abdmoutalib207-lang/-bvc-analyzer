#!/usr/bin/env python3
"""Ratios d'un titre dont les comptes sont publiés dans une autre monnaie (Ennakl : TND).

Décision d'Abd Moutalib du 19/12/2026 : calculer le PER, le P/B et le ROE
d'Ennakl en DINARS, avec le taux de change et sa date affichés (règle g,
option 2 : `pipeline/change_bct.cap_en_devise`).

Règles appliquées ici :
  · aucun ratio ne mêle deux monnaies : la capitalisation est convertie en TND
    (bloc `cap_devise_comptes`), puis rapportée à des comptes en TND ;
  · le ROE ne dépend d'aucun taux : résultat et fonds propres sont tous deux
    en TND ;
  · le résultat sur douze mois n'additionne que des comptes d'UN MÊME
    référentiel (exercice 2025 + S1 2026 − S1 2025) ; sinon il n'est pas
    calculé, et le motif le dit ;
  · chaque chiffre porte son document et sa page, tels que
    `datasets/etats_financiers/<T>.json` les a relevés.

⚠️ R8 — de ce bloc, le Score BVC ne lit que `roe_2025` (accord d'Abd Moutalib du
26/12/2026, fonction `roe_publie`), et seulement quand aucun ROE en
dirhams n'existe. Le PER et le P/B n'entrent pas dans le score.
"""
from __future__ import annotations

import json
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
ETATS = RACINE / "datasets" / "etats_financiers"


def _lire(ticker: str, racine: Path | None = None) -> dict | None:
    p = (racine or RACINE) / "datasets" / "etats_financiers" / f"{ticker}.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _champ(doc: dict, periode: str, cle: str) -> dict | None:
    d = (((doc.get("periodes") or {}).get(periode) or {}).get("donnees") or {}).get(cle)
    return d if isinstance(d, dict) and d.get("valeur_mdh") is not None else None


def _src(c: dict, periode: str) -> dict:
    return {"periode": periode, "document": c.get("document"), "page": c.get("page"),
            "citation": c.get("citation"), "referentiel": c.get("referentiel")}


def _fr(x: float, d: int = 1) -> str:
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def ratios_en_devise(ticker: str, cap_devise: dict | None, racine: Path | None = None) -> dict | None:
    """Le bloc `ratios_devise` d'un titre, ou None s'il publie en MAD.

    `cap_devise` est le bloc `cap_devise_comptes` (capitalisation convertie,
    taux, date du taux). Pure, hors lecture de `datasets/etats_financiers/`."""
    if not isinstance(cap_devise, dict):
        return None
    devise = cap_devise.get("devise")
    doc = _lire(ticker, racine)
    out = {"devise": devise, "unite": f"M{devise}", "ratios": {}, "non_calcules": {}}
    cap = cap_devise.get("valeur")
    if cap is not None:
        out["capitalisation"] = {"valeur": cap, "taux": cap_devise.get("taux"),
                                 "date_taux": cap_devise.get("date_taux"),
                                 "date_cours": cap_devise.get("date_cours") or cap_devise.get("date_taux"),
                                 "ecart_jours": cap_devise.get("ecart_jours", 0),
                                 "source_taux": cap_devise.get("source"),
                                 "formule": cap_devise.get("formule")}
    if not doc:
        out["non_calcules"]["tous"] = f"états financiers de {ticker} non relevés"
        return out

    rn25 = _champ(doc, "FY2025", "resultat_net_part_groupe")
    rn26 = _champ(doc, "H1-2026", "resultat_net_part_groupe")
    rn25s = _champ(doc, "H1-2025", "resultat_net_part_groupe")
    cp26 = _champ(doc, "H1-2026", "capitaux_propres_part_groupe")
    cp25 = _champ(doc, "FY2025", "capitaux_propres_part_groupe")

    # ROE 2025 : même définition que la colonne ROE du terminal (résultat de
    # l'exercice ÷ fonds propres de clôture). Ne dépend d'aucun taux.
    if rn25 and cp25 and cp25["valeur_mdh"] > 0:
        v = round(rn25["valeur_mdh"] / cp25["valeur_mdh"] * 100, 1)
        out["ratios"]["roe_2025"] = {
            "valeur": v, "unite": "%",
            "formule": f"{_fr(rn25['valeur_mdh'], 3)} ÷ {_fr(cp25['valeur_mdh'], 3)} M{devise} × 100 "
                       "(résultat net part du groupe 2025 ÷ fonds propres au 31/12/2025)",
            "sources": [_src(rn25, "FY2025"), _src(cp25, "FY2025")],
            "taux_utilise": False}
    else:
        out["non_calcules"]["roe_2025"] = "résultat 2025 ou fonds propres au 31/12/2025 non relevés"

    if cap is None:
        motif = cap_devise.get("motif") or "capitalisation en devise non calculée"
        for k in ("per_2025", "per_12m", "pb"):
            out["non_calcules"][k] = motif
        return out

    # PER de l'exercice (25/12/2026) : même règle que les titres en dirhams, le
    # dernier exercice publié d'abord, les douze mois ensuite.
    if rn25 and rn25["valeur_mdh"] > 0:
        out["ratios"]["per_2025"] = {
            "valeur": round(cap / rn25["valeur_mdh"], 1), "unite": "x",
            "formule": f"{_fr(cap)} ÷ {_fr(rn25['valeur_mdh'], 3)} M{devise} (capitalisation ÷ résultat net part "
                       "du groupe 2025)",
            "sources": [_src(rn25, "FY2025")], "taux_utilise": True}
    else:
        out["non_calcules"]["per_2025"] = "résultat 2025 non relevé, négatif ou nul"

    # PER 12 mois : exercice 2025 + S1 2026 − S1 2025, d'un seul référentiel.
    trio = (rn25, rn26, rn25s)
    refs = {c.get("referentiel") for c in trio if c}
    if all(trio) and len(refs) == 1:
        rn12 = rn25["valeur_mdh"] + rn26["valeur_mdh"] - rn25s["valeur_mdh"]
        if rn12 > 0:
            out["ratios"]["per_12m"] = {
                "valeur": round(cap / rn12, 1), "unite": "x",
                "resultat_12m": round(rn12, 3),
                "formule": f"{_fr(cap)} ÷ ({_fr(rn25['valeur_mdh'], 3)} + {_fr(rn26['valeur_mdh'], 3)} − "
                           f"{_fr(rn25s['valeur_mdh'], 3)}) M{devise} (capitalisation ÷ résultat net part du "
                           "groupe sur douze mois au 30/06/2026)",
                "sources": [_src(rn25, "FY2025"), _src(rn26, "H1-2026"), _src(rn25s, "H1-2025")],
                "taux_utilise": True}
        else:
            out["non_calcules"]["per_12m"] = "résultat sur douze mois négatif ou nul : PER non significatif"
    else:
        out["non_calcules"]["per_12m"] = ("comptes de l'exercice 2025 et des deux semestres absents ou de "
                                          "référentiels différents : pas de résultat sur douze mois")

    if cp26 and cp26["valeur_mdh"] > 0:
        out["ratios"]["pb"] = {
            "valeur": round(cap / cp26["valeur_mdh"], 2), "unite": "x",
            "formule": f"{_fr(cap)} ÷ {_fr(cp26['valeur_mdh'], 3)} M{devise} (capitalisation ÷ fonds propres "
                       "part du groupe au 30/06/2026)",
            "sources": [_src(cp26, "H1-2026")],
            "taux_utilise": True}
    else:
        out["non_calcules"]["pb"] = "fonds propres au 30/06/2026 non relevés"
    return out
