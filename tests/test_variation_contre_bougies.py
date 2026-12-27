"""Variation et référence du jour contre nos chandelles — 27/12/2026.

Constat de l'audit interne du 26/12 : BOA à +4,71 % au lieu de +1,71 %, avec une
référence fausse assortie, passait tous les contrôles.
"""
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

import tools.audit_chaine as A  # noqa: E402
from pipeline.technique_fiable import motif_serie_courte  # noqa: E402

BOUGIES = [{"d": "2026-12-23", "c": 175.0}, {"d": "2026-12-24", "c": 175.0}, {"d": "2026-12-25", "c": 178.0}]


def _fiche(price=178.0, chg=1.71, reference=175.0, **meta):
    return {"price": price, "chg": chg, "reference": reference,
            "_meta": {"prix_asof": "2026-12-25", "stale": False, "suspendu": False, **meta}}


def _leves(fiche, bougies=BOUGIES, sym="BOA"):
    return {i["controle"] for i in A.controler_variation(sym, fiche, bougies) if i["gravite"] == A.ERREUR}


def test_la_fiche_juste_passe():
    assert _leves(_fiche()) == set()


def test_variation_et_reference_fausses_ensemble():
    faux = _fiche(chg=4.71, reference=170.0)
    assert (faux["price"] / faux["reference"] - 1) * 100 == pytest.approx(4.71, abs=0.01)   # cohérentes entre elles
    assert "arith.chg" not in {i["controle"] for i in A.controler_arithmetique("BOA", faux, None)}
    assert _leves(faux) == {"bougies.chg", "bougies.reference"}


def test_un_zero_publie_un_jour_de_baisse():
    """NRJ, 11/12/2026 à 09h10 : 0 % publié, sans référence, pour 202 contre 214."""
    b = [{"d": "2026-12-10", "c": 214.0}]
    assert _leves(_fiche(202.0, 0, None, prix_asof="2026-12-11"), b, "NRJ") == {"bougies.chg"}


@pytest.mark.parametrize("fiche,bougies", [
    (_fiche(chg=4.71, stale=True), BOUGIES),            # cours périmé : pas de variation du jour
    (_fiche(chg=4.71, suspendu=True), BOUGIES),
    (_fiche(chg=4.71), []),                             # aucune mémoire
    (_fiche(chg=4.71), [BOUGIES[-1]]),                  # première séance
    (_fiche(37.79, -0.03, 37.80), [{"d": "2026-12-24", "c": 37.80}]),   # un centime d'arrondi
])
def test_ce_que_le_controle_ne_juge_pas(fiche, bougies):
    assert _leves(fiche, bougies) == set()


def test_jour_de_reprise_ou_de_split_la_reference_vient_de_la_piece():
    vieux = [{"d": "2026-07-01", "c": 13690.0}]
    for sym, jour in (("CMT", "2026-09-16"), ("MNG", "2026-07-27")):
        assert _leves(_fiche(prix_asof=jour), vieux, sym) == set(), sym
        assert _leves(_fiche(prix_asof="2026-12-25"), vieux, sym), sym


def test_serie_courte_ne_se_dit_pas_sans_chandelle():
    m = motif_serie_courte([{"d": "2026-12-24", "v": 5}, {"d": "2026-12-25", "v": 0}])
    assert m == {"motif": "historique trop court : 2 séances depuis le 24/12/2026, il en faut 20",
                 "seances_echangees": 1}
    assert motif_serie_courte([]) is None and motif_serie_courte(None) is None


def test_l_ecran_n_invente_pas_une_perte():
    src = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    assert "pas de bénéfice par action positif" not in src
