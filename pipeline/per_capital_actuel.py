#!/usr/bin/env python3
"""Le PER après une augmentation de capital : sur les actions d'aujourd'hui.

Règle du 26/12/2026 (accord d'Abd Moutalib, après l'audit du même jour) : quand
le capital a été augmenté en numéraire depuis le début de l'exercice,

    PER = cours × nombre d'actions actuel ÷ résultat net part du groupe.

Le cours d'aujourd'hui est celui d'un capital élargi : le diviser par un
bénéfice par action compté sur les anciennes actions donne un PER trop bas
(CIH : 9,4 au lieu de 10,9). Pour TGCC, ce calcul redonne le bénéfice par action
que la société publie elle-même (27,46 DH). L'ancien chiffre reste écrit à côté
(`per_bpa`), et `bpa` ne change pas.

Ne lit que des faits sur pièce : `bvc_config.HISTORIQUE_ACTIONS` (R11) et le
résultat relevé dans `datasets/etats_financiers/`. Le Score BVC ne lit pas le PER (R8).
"""
from __future__ import annotations

import json
from pathlib import Path

DOSSIERS = Path(__file__).resolve().parent.parent / "datasets" / "etats_financiers"


def per_capital_actuel(ticker: str, cours: float | None, au: str, historique: dict,
                       exercice: int = 2025, dossiers: Path = DOSSIERS) -> dict | None:
    """Le bloc `per_capital` d'un titre, ou None si son capital n'a pas été augmenté
    en numéraire entre le début de l'exercice et `au` (date ISO)."""
    e = historique.get(ticker) or {}
    if not cours or e.get("denominateur_ambigu"):
        return None
    try:
        p = json.loads((dossiers / f"{ticker}.json").read_text(encoding="utf-8"))["periodes"][f"FY{exercice}"]
    except (OSError, ValueError, KeyError):
        return None
    d = p.get("donnees") or {}
    pdg = d.get("resultat_net_part_groupe") or {}
    rn = pdg.get("valeur_mdh")
    if rn is None and "comptes sociaux" in str(pdg.get("raison_null")):
        # Société sans filiale consolidée (Jet Energy) : pas de part du groupe.
        rn = (d.get("resultat_net_ensemble") or {}).get("valeur_mdh")
    mvts = sorted((m for m in e.get("mouvements", []) if f"{exercice}-01-01" < m["date"] <= au),
                  key=lambda m: m["date"])
    # Une division change l'unité du cours : hors de ce calcul.
    if not mvts or any(m["nature"] != "numeraire" for m in mvts) or not rn or rn <= 0:
        return None
    actions = mvts[-1]["apres"]
    return {"valeur": round(cours * actions / (rn * 1e6), 1), "actions": actions,
            "actions_avant": mvts[-1]["avant"], "date": mvts[-1]["date"],
            "resultat_mdh": rn, "exercice": exercice}


def appliquer(tickers: list, au: str, historique: dict, bpa: dict) -> int:
    """Reprend `pe`, `pe_annuel` et `pe_12m` sur les actions actuelles ; renvoie le nombre de titres."""
    n = 0
    for t in tickers:
        b = per_capital_actuel(t.get("symbol"), t.get("price"), au, historique)
        if not b or t.get("pe") is None or not str(t.get("pe_base") or "").startswith("exercice"):
            continue
        b["per_bpa"] = t["pe"]
        t["pe"] = t["pe_annuel"] = b["valeur"]
        rn12 = (bpa.get(t["symbol"]) or {}).get("rnpg_12m")
        if t.get("pe_12m") is not None and rn12 and rn12 > 0:
            b["per_12m_bpa"], b["resultat_12m_mdh"] = t["pe_12m"], rn12
            t["pe_12m"] = round(t["price"] * b["actions"] / (rn12 * 1e6), 1)
        t["per_capital"] = b
        n += 1
    return n
