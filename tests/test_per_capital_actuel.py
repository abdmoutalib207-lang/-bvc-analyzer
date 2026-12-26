"""25/12/2026 — « Ennakl et CDM » : le PER 2025 d'Ennakl et, pour Crédit du
Maroc, pourquoi un autre site peut afficher 12,2 là où la banque publie 11,4."""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from bvc_config import HISTORIQUE_ACTIONS  # noqa: E402
from pipeline.per_capital_actuel import appliquer, per_capital_actuel  # noqa: E402
from pipeline.ratios_devise import ratios_en_devise  # noqa: E402

SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")


def test_credit_du_maroc_avec_les_actions_actuelles():
    b = per_capital_actuel("CDM", 907.0, "2026-12-24", HISTORIQUE_ACTIONS)
    assert (b["valeur"], b["actions"], b["actions_avant"], b["date"]) == (12.2, 11626499, 10881214, "2026-07-23")
    assert round(907.0 / (b["resultat_mdh"] * 1e6 / b["actions_avant"]), 1) == 11.4


def test_tgcc_redonne_le_benefice_par_action_publie_par_la_societe():
    """RFA 2025, note 13 : résultat de base par action 27,46 DH."""
    b = per_capital_actuel("TGCC", 570.0, "2026-12-24", HISTORIQUE_ACTIONS)
    assert round(b["resultat_mdh"] * 1e6 / b["actions"], 2) == 27.46 and b["valeur"] == 20.8


def test_rien_sans_augmentation_de_capital():
    assert per_capital_actuel("CDM", 907.0, "2026-07-22", HISTORIQUE_ACTIONS) is None
    assert per_capital_actuel("ATW", 700.0, "2026-12-24", HISTORIQUE_ACTIONS) is None
    assert per_capital_actuel("CDM", None, "2026-12-24", HISTORIQUE_ACTIONS) is None


def _t(s, prix, pe, pe12, base="exercice 2025"):
    return {"symbol": s, "price": prix, "pe": pe, "pe_annuel": pe, "pe_12m": pe12, "pe_base": base, "bpa": 1.0}


def test_le_per_affiche_est_celui_des_actions_actuelles():
    lot = [_t("CDM", 926.0, 11.7, 10.6), _t("ATW", 700.0, 15.0, 14.0), _t("HAL", 55.0, None, None)]
    assert appliquer(lot, "2026-12-26", HISTORIQUE_ACTIONS, {"CDM": {"rnpg_12m": 950.096}}) == 1
    c = lot[0]
    assert (c["pe"], c["pe_annuel"], c["pe_12m"]) == (12.5, 12.5, 11.3)
    assert (c["per_capital"]["per_bpa"], c["per_capital"]["per_12m_bpa"], c["bpa"]) == (11.7, 10.6, 1.0)
    assert lot[1]["pe"] == 15.0 and "per_capital" not in lot[1] and lot[2]["pe"] is None


def test_le_per_est_repris_avant_le_rang_sectoriel():
    u = (RACINE / "update_data.py").read_text(encoding="utf-8")
    assert u.index("per_capital_actuel import appliquer") < u.index("rang_sectoriel import rangs")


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


def test_le_terminal_dit_le_calcul_et_l_ancien_chiffre():
    js = (RACINE / "fiche_essentiel.js").read_text(encoding="utf-8")
    assert "per_capital:t.per_capital" in SRC and "actions actuelles${marque(" in js
    assert "sur les actions de la période, ce PER serait de" in SRC and "txtCapital(surCapital(r),price,12)" in SRC
    # L'étalement vient après les champs qu'il remplace, sinon ils l'écrasent.
    i = SRC.index("...perDevise(t)")
    assert all(0 < SRC.rindex(k, 0, i) for k in ("pe:t.pe,", "pe_12m:t.pe_12m,", "pe_base:t.pe_base,"))


def test_flux_publie_un_bloc_coherent():
    for t in json.loads((RACINE / "data.json").read_text(encoding="utf-8"))["tickers"]:
        b = t.get("per_capital")
        if b:
            assert b["valeur"] == round(t["price"] * b["actions"] / (b["resultat_mdh"] * 1e6), 1), t["symbol"]
            assert t["pe"] is not None, t["symbol"]
            if "per_bpa" in b:                     # publié depuis le 26/12/2026
                assert t["pe"] == b["valeur"], t["symbol"]


def test_introductions_recentes_sur_les_actions_cotees():
    """Jet Energy (comptes sociaux, sans part du groupe) et Laprophan : PER = capitalisation ÷ bénéfice publié."""
    from bvc_config import HISTORIQUE_ACTIONS, INTRODUCTIONS
    for s, cours, resultat, per in (("NRJ", 207.0, 71.442, 38.0), ("LPH", 330.0, 109.117, 52.4)):
        b = per_capital_actuel(s, cours, "2026-12-26", HISTORIQUE_ACTIONS)
        assert b["actions"] == INTRODUCTIONS[s]["actions"]
        assert (b["resultat_mdh"], b["valeur"]) == (resultat, per)
