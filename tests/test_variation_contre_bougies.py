"""Variation et référence du jour contre nos chandelles — 27/12/2026.

Constat de l'audit interne du 26/12 : BOA à +4,71 % au lieu de +1,71 %, avec une
référence fausse assortie, passait tous les contrôles.
"""
import json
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


# ── Détachements de dividende ──────────────────────────────────────────────
IMI = [{"d": "2026-12-18", "c": 91.69}, {"d": "2026-12-21", "c": 91.0}]


@pytest.mark.parametrize("bougies,fiche", [
    (IMI, _fiche(91.0, 0.34, 90.69, prix_asof="2026-12-21")),        # jour du détachement
    (IMI, _fiche(91.8, 0.88, 91.0, prix_asof="2026-12-22")),         # lendemain
    (IMI[:1], _fiche(91.8, 1.22, 90.69, prix_asof="2026-12-22")),    # séance du 21 absente : fenêtre ouverte
])
def test_immorente_acceptee(bougies, fiche):
    assert _leves(fiche, bougies, "IMI") == set()


def test_immorente_fausse_refusee_le_jour_du_detachement():
    # Clôture brute gardée pour base, puis variation et référence fausses ensemble.
    assert "bougies.chg" in _leves(_fiche(91.0, -0.75, 91.69, prix_asof="2026-12-21"), IMI, "IMI")
    assert _leves(_fiche(91.0, 3.34, 88.06, prix_asof="2026-12-21"), IMI, "IMI") == {"bougies.chg", "bougies.reference"}


@pytest.mark.parametrize("sym,jour,veille,cours,variation", [
    ("CMGP", "2026-09-16", ("2026-09-15", 309.0), 304.0, 0.50),
    ("TQA", "2026-09-16", ("2026-09-15", 1763.0), 1741.0, 0.93),
    ("CTM", "2026-09-18", ("2026-09-16", 868.0), 858.9, 2.01),       # détaché le 17, séance annulée
    ("IMI", "2026-09-23", ("2026-09-22", 92.0), 92.5, 1.65),
])
def test_variation_des_bulletins_de_seance(sym, jour, veille, cours, variation):
    """Variation imprimée au bulletin (pipeline/bulletins/), pas calculée par nous."""
    f = _fiche(cours, variation, None, prix_asof=jour)
    assert _leves(f, [dict(zip("dc", veille))], sym) == set()
    assert _leves({**f, "chg": variation + 1}, [dict(zip("dc", veille))], sym) == {"bougies.chg"}


def _detachements(annee="2026"):
    reg = json.loads((RACINE / "datasets" / "dividendes_bvc.json").read_text(encoding="utf-8"))["dividendes"]
    for sym, lignes in sorted(reg.items()):
        f = RACINE / "pipeline" / "candles" / f"{sym}.json"
        serie = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        for jour in sorted({x["detachement"] for x in lignes if x["detachement"].startswith(annee)}):
            b = next((x for x in serie if x["d"] == jour and x.get("v")), None)
            if b and serie[0]["d"] < jour:
                yield sym, jour, b["c"], serie


def test_aucun_detachement_de_2026_ne_sonne_a_tort(monkeypatch):
    import pandas as pd

    import update_data as ud
    # Suspendus AUJOURD'HUI (BMC, LBV), ils cotaient le jour de leur détachement.
    monkeypatch.setattr(ud, "_suspendu_maintenant", lambda *_: False)
    vus, faux, muets = 0, [], []
    for sym, jour, cours, serie in _detachements():
        vus += 1
        # La variation est celle du MOTEUR, sans référence servie (non archivée).
        chg = ud.recalculer_variation(sym, cours, 0.0, pd.DataFrame(serie), jour, asof_prix=jour)
        if _leves(_fiche(cours, chg, None, prix_asof=jour), serie, sym):
            faux.append((sym, jour, chg))
        if not _leves(_fiche(cours, chg + 3, None, prix_asof=jour), serie, sym):
            muets.append((sym, jour))
    assert vus >= 54 and faux == [] and muets == []
