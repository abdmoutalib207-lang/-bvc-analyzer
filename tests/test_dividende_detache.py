"""22/12/2026 — le jour où un dividende se détache, la Bourse baisse la
référence : la variation se lit contre CETTE référence, pas contre notre
dernière clôture.

Cas réel : Immorente Invest, 1,00 DH détaché le 21/12/2026. Bulletin de la cote
du 21/12 : cours de référence 90,69, clôture 91,00. Le moteur publiait −0,75 %
(base 91,69) au lieu de +0,34 % ; le contrôle de chaîne refusait la séance, et
la séance refusée n'étant pas enregistrée, celle du 22/12 l'était aussi.
"""
import json
import sys
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "tools"))

import audit_chaine as ac  # noqa: E402
import update_data as ud  # noqa: E402

DIV = {"IMI": [{"detachement": "2026-09-23", "montant": 1.0},
               {"detachement": "2026-12-21", "montant": 1.0, "montant_ajuste_split": 1.0}]}
AVANT = [("2026-12-17", 91.57), ("2026-12-18", 91.69)]


def _b(lignes):
    return pd.DataFrame([{"d": d, "c": c} for d, c in lignes])


def _chg(prix, lignes, jour, servie, source=0.0, ticker="IMI", div=DIV):
    return ud.recalculer_variation(ticker, prix, source, _b(lignes), jour, asof_prix=jour,
                                   reference_servie=servie, dividendes=div)


def _alarmes(prix, chg, reference, jour):
    t = {"symbol": "IMI", "price": prix, "chg": chg, "reference": reference,
         "_meta": {"prix_asof": jour}}
    return [i["controle"] for i in ac.controler_arithmetique("IMI", t, None)
            if i["controle"].startswith("arith.chg")]


def test_le_jour_du_detachement():
    assert _chg(91.0, AVANT, "2026-12-21", 90.69) == 0.34
    assert _alarmes(91.0, 0.34, 90.69, "2026-12-21") == []
    # Témoin : l'ancienne base (91,69) est bien celle que le contrôle refusait.
    assert _alarmes(91.0, -0.75, 90.69, "2026-12-21") == ["arith.chg"]


def test_le_lendemain_si_la_seance_du_detachement_manque():
    """Sans quoi le refus d'une séance entraîne celui de la suivante."""
    assert _chg(91.8, AVANT, "2026-12-22", 91.0) == 0.88
    assert _alarmes(91.8, 0.88, 91.0, "2026-12-22") == []


def test_sans_reference_servie_la_cloture_moins_le_dividende():
    assert _chg(91.0, AVANT, "2026-12-21", None) == 0.34


def test_cours_egal_a_la_reference_variation_nulle():
    # `source=-1.09` : la variation calculée plus haut sur la clôture brute.
    assert _chg(90.69, AVANT, "2026-12-21", 90.69, source=-1.09) == 0.0


def test_hors_detachement_rien_ne_change():
    # La veille du détachement.
    assert _chg(91.69, AVANT[:1], "2026-12-18", 91.57) == 0.13
    # Le détachement est déjà dans notre dernière clôture.
    serie = AVANT + [("2026-12-21", 91.0)]
    assert _chg(91.8, serie, "2026-12-22", 91.0) == 0.88
    assert ud.reference_ex_dividende("IMI", _b(serie), 91.0, "2026-12-22", 91.0, DIV) is None
    # La bougie du jour, déjà écrite par un passage précédent, ne ferme pas la fenêtre.
    assert _chg(91.5, serie, "2026-12-21", 90.69) == 0.89
    # Un autre titre, même référence servie différente de la clôture : inchangé.
    assert _chg(91.0, AVANT, "2026-12-21", 90.69, ticker="ADH") == -0.75


def test_le_plafond_de_variation_reste_en_place():
    assert _chg(110.0, AVANT, "2026-12-21", 90.69) == 0.0


def test_calendrier_lu_et_detachement_inscrit():
    lignes = ud._charger_dividendes_detaches()["IMI"]
    assert any(x["detachement"] == "2026-12-21" and x["montant"] == 1.0 for x in lignes)
    assert ud._charger_dividendes_detaches(RACINE / "absent.json") == {}


def test_la_seance_du_21_12_est_enregistree():
    """Bulletin de la cote du 21/12/2026 : 91,51 / 91,51 / 91,00 / 91,00 ;
    1 200 + 203 + 10 + 55 + 20 = 1 488 titres au marché central."""
    serie = json.loads((RACINE / "pipeline/candles/IMI.json").read_text(encoding="utf-8"))
    b = next(x for x in serie if x["d"] == "2026-12-21")
    assert (b["o"], b["h"], b["l"], b["c"], b["v"]) == (91.51, 91.51, 91.0, 91.0, 1488)
