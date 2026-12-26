"""Audit du 26/12/2026, lot 5 : deux réserves démenties par nos propres données."""
import json
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]


def test_bcp_solvabilite_publiee_dans_les_deux_blocs():
    r = json.loads((RACINE / "fondamentaux.json").read_text(encoding="utf-8"))
    r = (r.get("titres") or r)["BCP"]["ratios_publies"]
    assert "solvabilite_globale_absente" not in r and r["solvabilite_globale"]["valeur"] == 13.68


def test_boa_reserve_levee_parce_que_l_alignement_est_fait():
    """La série d'avant le détachement est ajustée (180,00 → 175,91) : la réserve n'a plus d'objet."""
    c = {x["d"]: x["c"] for x in json.loads((RACINE / "pipeline/candles/BOA.json").read_text(encoding="utf-8"))}
    assert abs(c["2026-10-21"] - 180 * 220281881 / 225404715) < 0.01
    for f in ("bpa.json", "datasets/resultats_s1_2026.json"):
        assert "État intermédiaire de l'attribution" not in (RACINE / f).read_text(encoding="utf-8")
