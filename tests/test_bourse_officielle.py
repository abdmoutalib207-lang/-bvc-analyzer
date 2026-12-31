"""Relais par le site officiel de la Bourse (30/12/2026). Aucun réseau ici.

Les lignes ATW, LHM et SNA reprennent le format relevé le 30/12/2026.
"""
import json
import ssl
from datetime import datetime, timezone

import pytest

import update_data as ud
from pipeline import bourse_officielle as bo
from pipeline.session_candles import preparer

VEILLE, JOUR = "2026-12-29", "2026-12-30"
ATW = {"symbol": "ATW  ", "emetteur": {"fr": "ATTIJARIWAFA BANK"}, "statut": {"fr": "T"},
       "ouverture": 661.5, "plusHaut": 665, "plusBas": 661.3, "dernierCours": 661.3,
       "reference": 664, "variation": -0.406626506, "volume": 497280.8, "quantite": 749}
LHM = {"symbol": "LHM", "emetteur": {"fr": "HOLCIM MAROC"}, "statut": {"fr": "NT"},
       "ouverture": None, "plusHaut": None, "plusBas": None, "dernierCours": 1566,
       "reference": 1566, "variation": None, "volume": None, "quantite": None}
STOKVIS = {**ATW, "symbol": "SNA", "emetteur": {"fr": "STOKVIS NORD AFRIQUE"},
           "ouverture": 62, "plusHaut": 63, "plusBas": 61, "dernierCours": 62.5, "quantite": 100}
B_ATW = dict(d=VEILLE, o=665.0, h=665.0, l=661.0, c=664.0, v=49149)
FERME = lambda j: datetime.fromisoformat(j).weekday() >= 5  # noqa: E731


def _session(jour=JOUR, h=11, m=22):
    t = datetime.fromisoformat(jour + "T12:00:00").replace(tzinfo=timezone.utc)
    return {"status": "open", "timestamp": int(t.timestamp()), "time": {"h": h, "m": m, "s": 0}}


def _bloc(*actions, session=None, n=84):
    vides = [{**LHM, "symbol": f"ZZ{i}"} for i in range(n - len(actions))]
    return {"actions": [*actions, *vides], "session": session or _session()}


def _lire(bloc, bougies=None):
    return bo.cotations(ud.IDB_TICKER_INV, (bougies or {"ATW": B_ATW}).get, FERME, bloc=bloc)


def test_les_champs_de_la_page_et_leur_unite():
    cotes, _ = _lire(_bloc(ATW, LHM))
    assert cotes["ATW"] == {
        "price": 661.3, "chg": -0.41, "reference": 664.0, "open": 661.5, "high": 665.0,
        "low": 661.3, "vol": 749, "echange_dh": 497280.8, "seuil_bas": None,
        "seuil_haut": None, "src": "bourse_officielle", "asof": JOUR}


def test_un_titre_non_traite_n_est_pas_cote_et_le_dit():
    cotes, lignes = _lire(_bloc(ATW, LHM))
    assert "LHM" not in cotes
    assert next(l for l in lignes if l["Symbol"] == "LHM")["Cours"] is None


def test_le_code_officiel_sna_est_stokvis_pas_sonasid():
    cotes, _ = _lire(_bloc(ATW, STOKVIS))
    assert cotes["STK"]["price"] == 62.5 and "SNA" not in cotes


@pytest.mark.parametrize("session,attendu", [
    (_session(), JOUR),
    (_session(h=9, m=29), ""),                 # avant l'ouverture : la veille
    (_session(jour="2027-01-02"), ""),         # un samedi
    ({}, "")])                                 # page sans horloge
def test_la_seance_ne_se_deduit_pas_du_jour_de_lecture(session, attendu):
    cotes = bo.coter([ATW], ud.IDB_TICKER_INV)
    assert bo.dater(cotes, session, {"ATW": B_ATW}.get, FERME) == attendu


@pytest.mark.parametrize("session", [_session(h=8), _session(jour="2027-01-02"), _session(h=12)])
def test_une_page_restee_a_la_seance_enregistree_garde_sa_date(session):
    bougie = dict(d=VEILLE, o=661.5, h=665, l=661.3, c=661.3, v=749)
    cotes, _ = _lire(_bloc(ATW, session=session), {"ATW": bougie})
    assert cotes["ATW"]["asof"] == VEILLE


def test_une_page_tronquee_est_ecartee():
    assert _lire(_bloc(ATW, n=20)) == ({}, []) and _lire({}) == ({}, [])


def test_la_fusion_garde_la_provenance_et_ecrit_la_chandelle(tmp_path):
    cotes, lignes = _lire(_bloc(ATW, LHM))
    live = {"ATW": dict(price=664.0, vol=49149, cap=142854, asof=VEILLE),
            "LHM": dict(price=1750.0, vol=192, cap=41005, asof=JOUR)}
    ref = ud.fusionner_cotations(live, VEILLE, cdg=cotes, bmce={}, lignes_cdg=lignes,
                                 derniere_bougie={"ATW": B_ATW}.get)
    assert ref == JOUR and live["ATW"]["src"] == "bourse_officielle"
    assert live["ATW"]["cap"] == 142854
    assert live["LHM"]["asof"] == ""            # non traité : aucune source ne le date du jour
    (tmp_path / "ATW.json").write_text(json.dumps([B_ATW]))
    serie = preparer(live, JOUR, JOUR, tmp_path, ["ATW", "LHM"])
    assert list(serie) == ["ATW"]
    assert serie["ATW"][-1] == dict(d=JOUR, o=661.5, h=665.0, l=661.3, c=661.3, v=749)


def test_la_source_de_tete_revenue_le_site_officiel_n_est_pas_lu(monkeypatch):
    monkeypatch.setattr(ud, "fetch_all_cdg", lambda: {"ATW": dict(price=661.3, vol=1, asof=JOUR)})
    monkeypatch.setattr(ud, "_relais_officiel", lambda: pytest.fail("relais lu à tort"))
    live = {}
    ud.fusionner_cotations(live, VEILLE, bmce={}, lignes_cdg=[], derniere_bougie=lambda s: None)
    assert live["ATW"]["src"] == "cdg"


def test_source_de_tete_muette_le_site_officiel_passe_avant_idbourse(monkeypatch):
    cotes, lignes = _lire(_bloc(ATW, LHM))
    monkeypatch.setattr(ud, "fetch_all_cdg", dict)
    monkeypatch.setattr(ud, "_RELAIS_OFFICIEL", {"cotations": (cotes, lignes)})
    live = {"ATW": dict(price=664.0, vol=49149, cap=142854, asof=VEILLE)}
    ud.fusionner_cotations(live, VEILLE, bmce={}, derniere_bougie={"ATW": B_ATW}.get)
    assert live["ATW"]["src"] == "bourse_officielle" and "relais" not in live["ATW"]


def test_hors_d_un_passage_le_relais_ne_touche_pas_le_reseau(monkeypatch):
    monkeypatch.setattr(ud, "_RELAIS_OFFICIEL", None)
    monkeypatch.setattr(bo, "lire", lambda *_: pytest.fail("réseau"))
    assert ud._relais_officiel() == ({}, []) and ud._indice_officiel("MASI") is None


def test_l_indice_porte_la_date_des_actions():
    bloc = {"indices": {"principaux": [{"code": "MASI", "value": 16286.8496,
            "change_pct": 0.294753651, "change_ytd": -13.58088}]}}
    assert bo.indice("MASI", JOUR, bloc) == {"value": 16286.8496, "chg": 0.294753651,
                                             "ytd_pct": -13.58, "ytd_exact": -13.58088,
                                             "asof": JOUR}
    assert bo.indice("MSI20", JOUR, bloc) is None and bo.indice("MASI", "", bloc) is None


def test_l_etat_du_marche_se_compte_sur_les_lignes_echangees(tmp_path):
    from pipeline.marche_history import dernier, enregistrer
    masi = {"value": 16286.8496, "chg": 0.294753651, "ytd_exact": -13.58088}
    lignes = [ATW, {**STOKVIS, "variation": 1.2, "volume": 6250.0},
              {**ATW, "symbol": "NOUVEAU", "variation": 0.001, "volume": 100, "quantite": 1}, LHM]
    p = tmp_path / "m.json"
    assert enregistrer(bo.synthese(lignes, masi), JOUR, chemin=p, aujourd_hui=JOUR)
    e = dernier(p)
    assert (e["hausses"], e["baisses"], e["inchanges"], e["valeurs_traitees"]) == (1, 1, 1, 3)
    assert e["volume_mad"] == 503630.8 and e["titres_echanges"] == 850
    assert e["ytd_pct"] == -13.58 and e["cloture_annee_precedente"] == pytest.approx(18846.35, abs=0.01)
    assert e["transactions"] is None and e["source"] == "bourse_officielle"


def test_l_etat_d_une_autre_seance_n_est_jamais_publie(monkeypatch):
    import pipeline.marche_history as mh
    monkeypatch.setattr(mh, "dernier", lambda *a: {"date": VEILLE, "hausses": 38})
    assert ud._etat_marche(JOUR) is None and ud._etat_marche(None) is None
    assert ud._etat_marche(VEILLE)["hausses"] == 38


def test_extraction_du_bloc_de_la_page():
    page = ('<script type="application/json" data-drupal-selector="drupal-settings-json">'
            + json.dumps({"path": {}, "live_market": {"actions": [ATW]}}) + "</script>")
    assert bo.extraire(page) == {"actions": [ATW]}
    assert bo.extraire("<html></html>") == {} and bo.extraire(None) == {}


def test_la_verification_tls_reste_entiere():
    """Le magasin AJOUTE l'intermédiaire ; il ne remplace ni ne coupe rien."""
    ctx = ssl.create_default_context(cafile=bo._magasin())
    assert ctx.verify_mode == ssl.CERT_REQUIRED and len(ctx.get_ca_certs()) > 50
    source = open(bo.__file__, encoding="utf-8").read()
    assert "verify=False" not in source and "verify=magasin" in source
