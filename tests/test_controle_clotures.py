"""Clôtures contre le bulletin de la cote (audit du 26/12/2026, Mo2)."""
import copy
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from pipeline import bulletin_cote as BC  # noqa: E402
from pipeline import controle_clotures as K  # noqa: E402

PIECES = RACINE / "datasets" / "pieces_reglementaires"


@pytest.fixture(scope="module")
def cote():
    pdfplumber = pytest.importorskip("pdfplumber")
    with pdfplumber.open(PIECES / "BCFR_20261112.pdf") as pdf:
        return BC.lire_cote(pdf)


def test_bulletin_lu_en_entier_et_nos_clotures_concordent(cote):
    assert (cote["seance"], cote["numero"], len(cote["actions"])) == ("2026-11-12", 210, 81)
    res = K.comparer(cote)
    assert res["compares"] == 80 and res["echanges"] > 50
    assert (res["clotures"], res["extremes"], res["illisibles"]) == ([], [], [])
    assert K.verdict(res, "2026-11-12")[0]


def test_valeurs_relevees_a_la_main_sur_la_page_1(cote):
    x = cote["actions"]["MA0000012585"]       # Akdital
    assert (x["ouverture"], x["cloture"], x["haut"], x["bas"], x["statut"]) == (1099.0, 1070.0, 1099.0, 1060.0, "T")
    assert (x["reference"], x["reference_suivante"]) == (1062.0, 1070.0)
    y = cote["actions"]["MA0000010381"]       # Crédit du Maroc, non échangé
    assert (y["statut"], y["ouverture"], y["cloture"]) == ("NT", None, 970.0)


def test_l_annee_du_detachement_n_est_pas_avalee_par_la_reference():
    """« 21/07/26 361,00 » s'était lu 26 361,00."""
    x = BC.lire_ligne_cote("22 078 588 100 IMM C 4,00 2025 21/07/26 361,00 21/07/26 365,00 "
                           "MA0000011819 ALLIANCES 362,00 365,00 366,00 360,00 T 364,00 365,00 571,00 321,20")
    assert x["reference"] == 361.0 and x["cloture"] == 365.0


def _fausser(cote, n):
    c = copy.deepcopy(cote)
    echanges = [i for i, x in c["actions"].items() if x["statut"] == "T" and i in K.ISIN_MAP.values()]
    for i in echanges[:n]:
        c["actions"][i]["cloture"] += 0.5
    return c


def test_trois_ecarts_passent_le_quatrieme_alerte(cote):
    r3, r4 = K.comparer(_fausser(cote, 3)), K.comparer(_fausser(cote, 4))
    assert len(r3["clotures"]) == 3 and K.verdict(r3)[0]
    assert len(r4["clotures"]) == 4 and not K.verdict(r4)[0]


def test_seance_manquante_et_volume_recopie_sont_des_ecarts(cote):
    vide = K.comparer(cote, lire=lambda t: {})
    assert len(vide["clotures"]) == vide["echanges"] and not K.verdict(vide)[0]
    recopie = {"d": "2026-11-12", "o": 970.0, "h": 970.0, "l": 970.0, "c": 970.0}
    for v, attendu in ((0, 0), (5, 1)):
        r = K.comparer(cote, lire=lambda t: {"2026-11-12": {**recopie, "v": v}}, univers=["CDM"])
        assert len(r["clotures"]) == attendu


def test_un_bulletin_mal_lu_ou_d_un_autre_jour_n_est_jamais_un_accord(cote):
    res = K.comparer(cote)
    assert not K.verdict(res, "2026-11-13")[0]
    assert not K.verdict({**res, "illisibles": ["x"]})[0]
    assert not K.verdict({**res, "compares": 12})[0]


def test_bulletin_absent_dit_sans_alerte(tmp_path, capsys):
    assert K.main(["--dossier", str(tmp_path)]) == 0
    sortie = capsys.readouterr().out
    assert sortie.count("NON vérifiées") == 2 and "::warning::" in sortie


def test_le_controle_du_soir_peut_echouer():
    """La comparaison ne doit pas être `continue-on-error` : l'échec EST l'alerte."""
    y = (RACINE / ".github" / "workflows" / "verifier_seance.yml").read_text(encoding="utf-8")
    etape = y.split("- name: Clôtures contre le bulletin de la cote")[1].split("- name:")[0]
    assert "controle_clotures.py --dossier" in etape and "continue-on-error" not in etape
