"""Source de tête en panne : IDBourse la relaie, chandelles comprises (30/12/2026).

Ce jour-là, la source de tête répondait HTTP 521 et BMCE était injoignable. Les
cours d'IDBourse entraient sans chandelle : la garde aurait refusé la séance.
Aucun réseau ici : les lignes sont écrites en toutes lettres.
"""
import json

import pytest

import update_data as ud
from pipeline.session_candles import preparer

VEILLE, SEANCE = "2026-12-28", "2026-12-29"
ATW = dict(price=664.0, chg=0.56, open=665.0, high=665.0, low=661.0, vol=49149,
           cap=142854, asof=SEANCE)
B_VEILLE = dict(d=VEILLE, o=660.0, h=663.0, l=658.0, c=660.3, v=31000)


def _fusion(lignes, bougies, cdg=None):
    lignes = {s: dict(v) for s, v in lignes.items()}
    ref = ud.fusionner_cotations(lignes, SEANCE, cdg=cdg or {}, bmce={},
                                 lignes_cdg=[], derniere_bougie=bougies.get)
    return ref, lignes


def test_un_titre_echange_ecrit_sa_chandelle(tmp_path):
    ref, l = _fusion({"ATW": ATW}, {"ATW": B_VEILLE})
    assert ref == SEANCE and l["ATW"]["relais"] is True
    (tmp_path / "ATW.json").write_text(json.dumps([B_VEILLE]))
    serie = preparer(l, SEANCE, SEANCE, tmp_path, ["ATW"])["ATW"]
    assert serie[-1] == dict(d=SEANCE, o=665.0, h=665.0, l=661.0, c=664.0, v=49149)


def test_un_titre_non_cote_garde_la_date_de_sa_vraie_seance():
    ligne = {**ATW, "price": 660.3, "vol": 0, "open": None}
    _, l = _fusion({"ATW": ligne}, {"ATW": B_VEILLE})
    assert l["ATW"]["asof"] == VEILLE and "relais" not in l["ATW"]
    assert l["ATW"]["cap"] == 142854          # IDBourse seule fournit la capitalisation


def test_un_cours_non_cote_qui_ne_recoupe_rien_reste_sans_date():
    _, l = _fusion({"ATW": {**ATW, "price": 700.0, "vol": 0}}, {"ATW": B_VEILLE})
    assert l["ATW"]["asof"] == ""


def test_la_copie_de_la_veille_ne_devient_pas_une_seance(tmp_path):
    copie = {**ATW, "price": 660.3, "open": 660.0, "high": 663.0, "low": 658.0, "vol": 31000}
    _, l = _fusion({"ATW": copie}, {"ATW": B_VEILLE})
    assert "relais" not in l["ATW"] and l["ATW"]["asof"] == VEILLE
    (tmp_path / "ATW.json").write_text(json.dumps([B_VEILLE]))
    assert not preparer(l, SEANCE, SEANCE, tmp_path, ["ATW"])


def test_deuxieme_passage_sur_une_seance_deja_enregistree():
    """La bougie du jour existe : la ligne reste datée du jour, sans erreur."""
    bougie = dict(d=SEANCE, o=665.0, h=665.0, l=661.0, c=664.0, v=49149)
    _, l = _fusion({"ATW": ATW}, {"ATW": bougie})
    assert l["ATW"]["asof"] == SEANCE and l["ATW"]["relais"] is True


def test_pas_de_relais_quand_la_source_de_tete_repond():
    cdg = {"IAM": dict(price=90.0, chg=0.0, open=90.0, high=90.0, low=90.0,
                       vol=10, asof=SEANCE)}
    _, l = _fusion({"ATW": ATW, "IAM": {**ATW, "price": 90.0}}, {}, cdg=cdg)
    assert not any("relais" in v for v in l.values())


def test_une_ligne_ancienne_n_est_pas_relayee():
    _, l = _fusion({"ATW": {**ATW, "asof": VEILLE}}, {"ATW": B_VEILLE})
    assert "relais" not in l["ATW"] and l["ATW"]["asof"] == VEILLE


@pytest.mark.parametrize("patch", [{"high": None}, {"low": 664.5}, {"relais": "oui"}, {"relais": False}])
def test_une_ligne_relayee_incomplete_n_ecrit_rien(tmp_path, patch):
    q = {**ATW, "relais": True, **patch}
    assert not preparer({"ATW": q}, SEANCE, SEANCE, tmp_path, ["ATW"])


@pytest.mark.parametrize("brut,attendu", [("1 742,00", 1742.0), ("1\u202f742,5", 1742.5),
                                          ("665.0", 665.0), ("-", None), ("", None),
                                          (None, None), ("0", None)])
def test_lecture_des_extremes(brut, attendu):
    assert ud._idb_cours(brut) == attendu
