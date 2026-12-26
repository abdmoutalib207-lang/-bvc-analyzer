"""Depuis quand court la MA20 d'un titre peu échangé — audit du 26/12/2026.

Vingt clôtures d'un titre qui ne cote pas tous les jours peuvent couvrir trois mois
et demi. La date de la première est publiée (`ma20_du`) dès que la fenêtre dépasse
30 séances du marché ; la moyenne elle-même n'est pas touchée.
"""
from __future__ import annotations

import json
from pathlib import Path

CANDLES = Path(__file__).resolve().parent / "candles"
SEUIL_SEANCES = 30


def _dates(sym: str, dossier: Path) -> list[str]:
    try:
        return [c["d"] for c in json.loads((dossier / f"{sym}.json").read_text(encoding="utf-8"))]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def annexer_periode_ma20(tickers: list, dossier: Path = CANDLES) -> int:
    """Pose `ma20_du` EN PLACE (None si la fenêtre est ordinaire) ; rend le nombre de titres concernés."""
    series = {t.get("symbol"): _dates(t.get("symbol"), dossier) for t in tickers}
    marche = sorted({d for s in series.values() for d in s})
    n = 0
    for t in tickers:
        s = series[t.get("symbol")]
        t["ma20_du"] = None
        if t.get("ma20") is None or len(s) < 20:
            continue
        if sum(1 for d in marche if d >= s[-20]) >= SEUIL_SEANCES:
            t["ma20_du"] = s[-20]
            n += 1
    return n
