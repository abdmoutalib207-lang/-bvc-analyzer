"""Pilier technique neutralisé sur les titres peu liquides et au fixing.

⚠️ Pourquoi : rejoué sur trois ans (étape 0 du calibrage), le pilier
technique y annonce l'INVERSE de la suite. Règle : `pipeline/technique_fiable.py`.
Accord d'Abd Moutalib, 03/10/2026 (R8).

Les attendus sont écrits en dur, jamais recalculés par la fonction testée.
"""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from pipeline.technique_fiable import SEUIL_DH, technique_non_fiable  # noqa: E402


def _bougies(n, prix, volume, plate=False):
    return [{"d": f"2026-09-{i + 1:02d}", "o": prix, "h": prix if plate else prix * 1.02,
             "l": prix if plate else prix * 0.98, "c": prix, "v": volume} for i in range(n)]


def test_le_seuil_est_la_convention_du_29_12_2026():
    # Une convention choisie, pas le résultat de l'étape 0 (125 947, en archive).
    assert SEUIL_DH == 100_000
    src = (RACINE / "pipeline" / "technique_fiable.py").read_text(encoding="utf-8")
    assert "PAS un résultat de mesure" in src
    assert (RACINE / "datasets/calibrage_technique/LISEZ_MOI_SEUIL.md").exists()


def test_un_titre_liquide_en_continu_garde_son_pilier_technique():
    # 100 DH × 5 000 titres = 500 000 DH par séance, bougies à extrêmes réels
    assert technique_non_fiable(_bougies(20, 100.0, 5_000)) is None


def test_un_titre_peu_liquide_est_neutralise():
    # 100 DH × 999 titres = 99 900 DH ; à 100 000 DH pile, le titre est lisible
    m = technique_non_fiable(_bougies(20, 100.0, 999))
    assert m["motif"] == "peu liquide" and m["montant_median_dh"] == 99_900
    assert technique_non_fiable(_bougies(20, 100.0, 1_000)) is None
    # L'arrondi ne publie pas « 100 000 » pour un titre jugé sous 100 000.
    assert technique_non_fiable(_bougies(20, 1.0, 99_999.7))["montant_median_dh"] == 99_999


def test_la_bande_rejoue_le_passe_et_ne_memorise_rien():
    """90 000 / 110 000 DH (29/12/2026) : l'état se déduit de la seule série."""
    s = lambda *m: [x for m_ in m for x in _bougies(20, 100.0, m_ / 100)]       # noqa: E731
    assert technique_non_fiable(s(200_000, 95_000)) is None
    m = technique_non_fiable(s(50_000, 105_000))
    assert m["motif"] == "peu liquide" and m["montant_median_dh"] == 105_000
    # Trois allers-retours entre 95 000 et 105 000 : aucun changement d'état.
    for debut, attendu in ((200_000, True), (50_000, False)):
        serie, etats = s(debut), set()
        for v in (95_000, 105_000) * 3:
            for b in s(v):
                serie.append(b)
                if len(serie) >= 40:
                    etats.add(technique_non_fiable(serie) is None)
        assert etats == {attendu}
    # L'arrondi ne publie jamais une borne pour un titre jugé dessous.
    assert technique_non_fiable(s(200_000) + _bougies(20, 1.0, 89_999.7))["montant_median_dh"] == 89_999


def test_un_titre_au_fixing_est_neutralise_meme_s_il_echange_beaucoup():
    m = technique_non_fiable(_bougies(20, 100.0, 50_000, plate=True))
    assert m["motif"] == "coté au fixing" and m["seances_plates"] == 20


def test_seules_les_20_dernieres_seances_echangees_comptent():
    # 30 vieilles séances illiquides, puis 20 liquides : le titre est lisible
    vieilles = _bougies(30, 100.0, 100)
    recentes = _bougies(20, 100.0, 5_000)
    sans_echange = [{**b, "v": 0} for b in _bougies(5, 100.0, 0)]
    assert technique_non_fiable(vieilles + recentes + sans_echange) is None


def test_sans_aucune_seance_echangee_le_titre_est_neutralise():
    assert technique_non_fiable([{**b, "v": 0} for b in _bougies(20, 100.0, 0)])["seances_echangees"] == 0
    assert technique_non_fiable(None)["motif"] == "aucune chandelle"


# ⚠️ 06/11/2026 — retrait de la note v5.3 (lot 2). La neutralisation reversait
# la part du technique au fondamental (`get_weights`) et plafonnait ACHETER à
# SURVEILLER (`_signal_publie`) : les deux sont retirés avec la note. Le motif
# reste publié (`technique_neutralise`), lu par la règle A
# (`_meta.non_comparable`) et par le pilier technique v2 en mode ombre.
# Tests d'origine : archive/tests/test_technique_fiable_lot2_2026-11-06.py.

def test_le_motif_reste_publie_et_ne_module_plus_aucune_note():
    src = (RACINE / "update_data.py").read_text(encoding="utf-8")
    assert '"technique_neutralise": _tech_nf,' in src
    assert "tech_non_fiable" not in src.split("def run(dry_run=False")[1]
