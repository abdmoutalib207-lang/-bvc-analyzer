"""La base « depuis le 1er janvier » est notre clôture de fin décembre, ou rien.

⚠️ 01/01/2027. La source sert la base annuelle (`CoursPremiereCotation`) et le
moteur la croyait sur parole. Si elle tarde à la remettre à neuf, la séance du
4 janvier publierait environ −13 % — la baisse de 2026 — sous « depuis
janvier ». Sans base vérifiée, la case reste vide et le motif est écrit.
"""
import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "pipeline"))

from pipeline import marche_history as mh  # noqa: E402

J = "2027-01-04"


@pytest.fixture
def series(tmp_path, monkeypatch):
    masi, marche = tmp_path / "masi.json", tmp_path / "marche.json"
    masi.write_text(json.dumps({"seances": {"2025-12-31": 18846.35, "2026-12-30": 16310.7237,
                                            "2026-12-31": 16321.9698}}), encoding="utf-8")
    marche.write_text(json.dumps({"seances": {}, "clotures_masi20": {
        "2025-12-31": 1485.6472, "2026-12-31": 1213.9235}}), encoding="utf-8")
    monkeypatch.setattr(mh, "CHEMIN_MASI", masi)
    monkeypatch.setattr(mh, "CHEMIN", marche)
    return masi, marche


def _jour(marche, base, jour=J, cours=16403.58):
    ligne = {"Cours": cours, "Volume": 1e8, "NbrValeur": 60, "VariationAnneeP": -13.39}
    if base is not None:
        ligne["CoursPremiereCotation"] = base
    assert mh.enregistrer(ligne, jour, aujourd_hui=jour)
    return json.loads(marche.read_text(encoding="utf-8"))["seances"][jour]


def test_base_juste_le_chiffre_est_publie(series):
    e = _jour(series[1], 16321.9698)
    assert e["ytd_pct"] == 0.5 and "ytd_motif" not in e


def test_base_perimee_la_case_reste_vide(series):
    """Le cas redouté : 16 403,58 rapporté à 18 846,35 donnerait −12,96 %."""
    e = _jour(series[1], 18846.3502)
    assert e["ytd_pct"] is None and e["ytd_motif"] == mh.MOTIF_BASE_PERIMEE
    assert e["cours"] == 16403.58, "seule la performance annuelle est retenue"


def test_base_absente_la_case_reste_vide(series):
    e = _jour(series[1], None)
    assert e["ytd_pct"] is None and e["ytd_motif"] == mh.MOTIF_BASE_ABSENTE


def test_la_case_se_remplit_des_que_la_source_se_met_a_jour(series):
    assert _jour(series[1], 18846.3502)["ytd_pct"] is None
    e = _jour(series[1], 16321.9698)
    assert e["ytd_pct"] == 0.5 and "ytd_motif" not in e


def test_la_veille_de_la_cloture_n_est_pas_la_base(series):
    assert _jour(series[1], 16310.7237)["ytd_pct"] is None


def test_l_annee_ecoulee_garde_sa_propre_base(series):
    """Le 31/12/2026 se mesure depuis le 31/12/2025, même relu en janvier."""
    assert _jour(series[1], 18846.3502, "2026-12-31", 16321.9698)["ytd_pct"] == -13.39


def test_sans_notre_cloture_on_ne_sait_pas(series):
    series[0].write_text(json.dumps({"seances": {"2026-11-30": 16000.0}}), encoding="utf-8")
    e = _jour(series[1], 16321.9698)
    assert e["ytd_pct"] is None and e["ytd_motif"] == mh.MOTIF_BASE_INCONNUE


@pytest.mark.parametrize("base,attendu", [(1213.9235, 0.5), (1485.6472, None)])
def test_le_masi20_suit_la_meme_regle(series, base, attendu, monkeypatch):
    import update_data as ud
    monkeypatch.setattr(ud, "ECRITURE_AUTORISEE", False)
    monkeypatch.setattr(ud, "_ligne_indice_cdg", lambda code: {
        "Cours": 1219.99, "CoursPremiereCotation": base, "VariationP": 0.5,
        "DateCotation": "04/01/2027 15:30:00", "Libelle": "MASI 20"})
    m = ud.fetch_masi20()
    assert m["ytd_pct"] == attendu and bool(m.get("ytd_motif")) is (attendu is None)


@pytest.mark.parametrize("ytd,attendu", [(0.5, 0.5), (-17.88, None)])
def test_le_masi20_du_site_officiel_suit_la_meme_regle(series, ytd, attendu, monkeypatch):
    import update_data as ud
    monkeypatch.setattr(ud, "ECRITURE_AUTORISEE", False)
    monkeypatch.setattr(ud, "_ligne_indice_cdg", lambda code: None)
    monkeypatch.setattr(ud, "_indice_officiel", lambda code: {
        "value": 1219.9931, "chg": 0.5, "ytd_pct": ytd, "ytd_exact": ytd, "asof": J})
    assert ud.fetch_masi20()["ytd_pct"] == attendu


def test_une_cloture_du_masi20_par_an_et_jamais_en_arriere(series):
    marche = series[1]
    lire = lambda: json.loads(marche.read_text(encoding="utf-8"))["clotures_masi20"]  # noqa: E731
    assert mh.enregistrer_masi20(1219.99, J)
    assert mh.enregistrer_masi20(1221.0, "2027-01-05")
    assert not mh.enregistrer_masi20(1219.99, J), "une séance passée n'écrase pas la dernière"
    assert lire() == {"2025-12-31": 1485.6472, "2026-12-31": 1213.9235, "2027-01-05": 1221.0}


def test_le_briefing_dit_pourquoi_la_case_est_vide():
    source = (RACINE / "pipeline" / "briefing.py").read_text(encoding="utf-8")
    assert 'masi.get("ytd_motif")' in source


def test_les_clotures_de_2026_sont_au_registre():
    """Bulletin de la cote du 31/12/2026 : MASI 16 321,97, MASI 20 1 213,92."""
    assert round(mh.cloture_de_decembre(J), 2) == 16321.97
    assert round(mh.cloture_de_decembre(J, "MASI20"), 2) == 1213.92
