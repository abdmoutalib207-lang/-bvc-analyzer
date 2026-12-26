"""Fiabilité 4/5 au plus quand la fiche n'a ni PER ni P/B — audit du 26/12/2026.

Stokvis, Jet Energy et Laprophan affichaient 5/5 avec des cases de ratios vides :
leurs comptes sont relevés, mais aucun ratio n'en est encore tiré. Le plafond est
publié (`_meta.sans_ratio`) pour que l'écran et l'audit de chaîne l'expliquent.
"""
from __future__ import annotations

PLAFOND = 4
_DEVISE = {"per_2025", "per_12m", "pb"}      # ratios affichés en devise des comptes (Ennakl)


def plafonner_sans_ratio(tickers: list) -> list[str]:
    """Pose `_meta.sans_ratio` partout, abaisse la confiance EN PLACE ; rend les titres abaissés."""
    abaisses = []
    for t in tickers:
        m = t.get("_meta")
        if not isinstance(m, dict):
            continue
        m["sans_ratio"] = t.get("pe") is None and t.get("pb") is None and not (
            _DEVISE & {k for k, v in ((t.get("ratios_devise") or {}).get("ratios") or {}).items() if v is not None})
        if m["sans_ratio"] and (m.get("confidence") or 0) > PLAFOND:
            m["confidence"] = PLAFOND
            abaisses.append(t.get("symbol"))
    return abaisses
