"""Le P/B se calcule sur le DERNIER bilan relevé (commande du 24/12/2026).

32 fiches affichaient un P/B au 31/12/2025 alors que leur bilan du 30/06/2026
était déjà relevé dans `datasets/etats_financiers/`.
"""
import json
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def moteur():
    import update_data
    if not update_data.FAITS_DATA:
        update_data.FAITS_DATA = json.loads(
            (RACINE / "pipeline" / "faits_financiers.json").read_text(encoding="utf-8"))
    return update_data


def _dernier_bilan(d):
    from pipeline.fonds_propres_ratio import fonds_propres_pour_ratio
    c = [(p["cloture"], fonds_propres_pour_ratio(p["donnees"]).get("valeur_mdh")) for p in d["periodes"].values()]
    c = [x for x in c if x[1] is not None]
    return max(c) if c else None


def test_aucun_pb_en_retard_d_un_bilan_deja_releve(moteur):
    """Le défaut d'origine : un bilan au dossier, un P/B sur le précédent."""
    retard = []
    for f in sorted((RACINE / "datasets" / "etats_financiers").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        b, det = _dernier_bilan(d), moteur._pb_detail(f.stem, 100.0)
        if b and det and det["fonds_propres_au"] < b[0]:
            retard.append(f"{f.stem} : P/B au {det['fonds_propres_au']}, bilan relevé au {b[0]}")
    assert not retard, retard


def test_un_bilan_releve_sans_pb_dit_toujours_pourquoi(moteur):
    muets = []
    for f in sorted((RACINE / "datasets" / "etats_financiers").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        t = f.stem
        if t not in moteur.TICKERS_ALL or d.get("devise", "MAD") != "MAD" or not _dernier_bilan(d):
            continue
        if moteur._pb_detail(t, 100.0) is None and not moteur._motif_pb_absent(t) \
                and not moteur._pb_declare_ns(t, _dernier_bilan(d)[0]):
            muets.append(t)
    assert not muets, muets


@pytest.mark.parametrize("t, attendu", [("NRJ", "16/11/2026"), ("LPH", "25/11/2026"),
                                        ("CIH", "28/07/2026"), ("CDM", "23/07/2026")])
def test_actions_emises_apres_le_bilan_pas_de_pb_et_la_date_est_dite(moteur, t, attendu):
    assert moteur._pb_detail(t, 100.0) is None
    assert attendu in moteur._motif_pb_absent(t)


def test_fonds_propres_negatifs_dits(moteur):
    for t in ("STK", "STR"):
        assert moteur._pb_detail(t, 100.0) is None
        assert "négatifs" in moteur._motif_pb_absent(t)


def test_auto_hall_garde_son_pb_avec_sa_reserve(moteur):
    d = moteur._pb_detail("HAL", 60.0)
    assert d["fonds_propres_au"] == "2026-06-30" and "surestimé" in d["reserve"]


def test_ennakl_en_dinars_n_entre_jamais(moteur):
    assert moteur._cp_dossier("ENK") is None


def test_le_releve_s1_reste_prioritaire_a_date_egale(moteur):
    """Dari : consolidé au relevé S1 (346,433), social au dossier (361,186)."""
    assert moteur._fonds_propres_pb("DAR")["valeur"] == pytest.approx(346.433, abs=0.001)


def test_controle_negatif_un_dossier_plus_recent_est_vu(moteur, tmp_path):
    (tmp_path / "XXX.json").write_text(json.dumps({"unite": "MDH", "periodes": {
        "A": {"cloture": "2025-12-31", "donnees": {"capitaux_propres_part_groupe": {
            "valeur_mdh": 10.0, "document": "a.pdf", "page": 1}}},
        "B": {"cloture": "2026-06-30", "donnees": {"capitaux_propres_part_groupe": {
            "valeur_mdh": 12.0, "document": "b.pdf", "page": 2}}},
        "C": {"cloture": "2026-12-31", "donnees": {"capitaux_propres_part_groupe": {
            "valeur_mdh": 99.0}}}}}), encoding="utf-8")   # sans pièce : ignoré
    assert moteur._charger_cp_dossiers(tmp_path) == {
        "XXX": {"valeur": 12.0, "date": "2026-06-30", "source": "b.pdf, p. 2"}}


def test_la_fiche_affiche_la_raison():
    assert "m.pb_motif" in (RACINE / "terminal.src.html").read_text(encoding="utf-8")
