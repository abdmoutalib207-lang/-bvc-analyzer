"""25/12/2026 — « Ennakl et CDM » : le PER 2025 d'Ennakl et, pour Crédit du
Maroc, pourquoi un autre site peut afficher 12,2 là où la banque publie 11,4."""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from bvc_config import HISTORIQUE_ACTIONS  # noqa: E402
from pipeline.per_capital_actuel import per_capital_actuel  # noqa: E402
from pipeline.ratios_devise import ratios_en_devise  # noqa: E402

SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")


def test_credit_du_maroc_avec_les_actions_actuelles():
    b = per_capital_actuel("CDM", 907.0, "2026-12-24", HISTORIQUE_ACTIONS)
    assert (b["valeur"], b["actions"], b["actions_avant"], b["date"]) == (12.2, 11626499, 10881214, "2026-07-23")
    # Le PER publié, lui, reste le cours ÷ 79,36 DH, sur les actions de l'exercice.
    assert round(907.0 / (b["resultat_mdh"] * 1e6 / b["actions_avant"]), 1) == 11.4


def test_rien_avant_l_operation_ni_sans_operation():
    assert per_capital_actuel("CDM", 907.0, "2026-07-22", HISTORIQUE_ACTIONS) is None
    assert per_capital_actuel("ATW", 700.0, "2026-12-24", HISTORIQUE_ACTIONS) is None
    assert per_capital_actuel("CDM", None, "2026-12-24", HISTORIQUE_ACTIONS) is None


def test_une_division_du_titre_est_hors_de_ce_calcul():
    h = {"CDM": {"mouvements": [{"date": "2026-07-01", "nature": "division", "ratio": 10}]}}
    assert per_capital_actuel("CDM", 90.7, "2026-12-24", h) is None


def test_ennakl_per_2025_en_dinars():
    cap = {"valeur": 395.0, "devise": "TND", "taux": 0.30017, "date_taux": "2026-12-23"}
    x = ratios_en_devise("ENK", cap)["ratios"]["per_2025"]
    assert x["valeur"] == 6.6 and x["sources"][0]["page"] == 78
    # Recoupement : résultat consolidé par action publié, 1,989 dinar (rapport 2025, p. 89).
    assert round(43.85 * 0.30017 / 1.989, 1) == 6.6


def test_le_score_n_en_depend_pas():
    for f in ("pipeline/score_bvc.py", "pipeline/score_descriptif.py"):
        assert "per_capital" not in (RACINE / f).read_text(encoding="utf-8")


def test_le_terminal_affiche_les_deux():
    assert "per_capital:t.per_capital" in SRC and "avec les actions créées en" in (RACINE / "fiche_essentiel.js").read_text(encoding="utf-8") and "${txtCapital(r)}" in SRC
    # L'étalement vient après les champs qu'il remplace, sinon ils l'écrasent.
    i = SRC.index("...perDevise(t)")
    assert all(0 < SRC.rindex(k, 0, i) for k in ("pe:t.pe,", "pe_12m:t.pe_12m,", "pe_base:t.pe_base,"))


def test_flux_publie_un_bloc_coherent():
    for t in json.loads((RACINE / "data.json").read_text(encoding="utf-8"))["tickers"]:
        b = t.get("per_capital")
        if b:
            assert b["valeur"] == round(t["price"] * b["actions"] / (b["resultat_mdh"] * 1e6), 1), t["symbol"]
            assert t["pe"] is not None, t["symbol"]
