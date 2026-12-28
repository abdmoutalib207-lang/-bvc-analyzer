"""SGTM : dette nette ÷ EBITDA au 30/06/2026, dates appariées (28/12/2026).

La fiche affichait 0,06 (fin 2025) quand la société déclare 2,4 milliards de
dette nette au 30/06/2026. Les trois EBITDA étaient déjà sur pièce.
"""
import json
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def _lire(p):
    return json.loads((RACINE / p).read_text(encoding="utf-8"))


EBITDA = _lire("datasets/bilan_ebitda_s1_2026.json")["titres"]["SGTM"]
PERIODES = _lire("datasets/etats_financiers/SGTM.json")["periodes"]


def _dossier(periode, cle):
    return PERIODES[periode]["donnees"][cle]


def test_le_releve_reprend_le_dossier_des_etats_financiers():
    """Deux fichiers portent ces montants : ils ne doivent jamais diverger."""
    for cle, periode in (("ebitda_s1_2026", "H1-2026"), ("ebitda_s1_2025", "H1-2025")):
        c = _dossier(periode, "ebitda_ajuste")
        assert (EBITDA[cle]["valeur"], EBITDA[cle]["page"]) == (c["valeur_mdh"], c["page"]), cle
        assert EBITDA["source"].endswith(c["document"])
    d = _dossier("H1-2026", "dette_nette_publiee")
    assert (EBITDA["dette_nette_30_06_2026"]["valeur"], EBITDA["dette_nette_30_06_2026"]["page"]) == (
        d["valeur_mdh"], d["page"])


def test_les_trois_ebitda_ont_la_meme_base():
    """Résultat d'exploitation (dossier) + dotations nettes (SGTM_RFS_S1_26.pdf p. 8, SGTM_RFA_2025.pdf p. 88)."""
    for periode, dotations in (("H1-2026", 286.755), ("H1-2025", 260.811), ("FY2025", 537.175)):
        somme = _dossier(periode, "resultat_exploitation")["valeur_mdh"] + dotations
        assert somme == pytest.approx(_dossier(periode, "ebitda_ajuste")["valeur_mdh"], abs=0.5), periode


def test_ratio_publie_a_dates_appariees():
    r = _lire("fondamentaux.json")["SGTM"]["ratios_publies"]
    x = r["dette_nette_ebitda"]
    assert (x["valeur"], x["date"], x["ebitda_12m"]) == (0.9, "2026-06-30", 2652.0)   # 2 400 ÷ (2 489 + 1 416 − 1 253)
    assert x["reserve"] and r["dette_nette_ebitda_31_12_2025"]["valeur"] == 0.06


def test_la_marge_d_ebitda_est_celle_de_la_societe():
    """Elle écrit 21,4 % ; le rapport des montants arrondis donnerait 21,5 %."""
    from pipeline.fiche_comptes import comptes_s1
    rel = _lire("datasets/resultats_s1_2026.json")["titres"]["SGTM"]
    m = [x for x in comptes_s1("SGTM", rel, ebitda=EBITDA)["lignes"] if x["cle"] == "marge_ebitda"][0]
    assert (m["s1_2025"], m["s1_2026"], m["variation_pts"]) == (17.6, 21.4, 3.8)
    sans = {k: v for k, v in EBITDA.items() if k != "marge_ebitda_publiee"}
    m = [x for x in comptes_s1("SGTM", rel, ebitda=sans)["lignes"] if x["cle"] == "marge_ebitda"][0]
    assert m["s1_2026"] == 21.5 and "÷" in m["calcul"]
