"""Confiance 0–5 sans le corpus gelé, et sociétés qui cotent sans comptes.

06/10/2026 — chasse aux échecs silencieux : deux points de confiance lisaient
le corpus WhatsApp arrêté au 02/07 (32 titres bloqués à 2/5), et IB Maroc,
sans compte déposé depuis 2023 et en redressement judiciaire, affichait 5,2 et
ATTENDRE sans un mot. Attendus écrits à la main.
"""
import json
import sys
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

import update_data as ud  # noqa: E402
from pipeline import comptes_releves as CR  # noqa: E402
from bvc_config import TICKERS_ALL, sans_comptes  # noqa: E402


def test_le_corpus_ne_donne_plus_de_point():
    """Le corpus n'entre plus dans la confiance — et depuis le 28/10/2026
    (retrait du pilier NLP, lot 2) il n'y a même plus de paramètre pour l'y
    faire entrer : `_meta_ticker` n'a plus d'argument `sent`."""
    import inspect
    assert "sent" not in inspect.signature(ud._meta_ticker).parameters


def _dossier(tmp_path, **periodes):
    """{cle: (type, cloture, resultat, capitaux)} → un dossier d'états financiers."""
    (tmp_path / "XXX.json").write_text(json.dumps({"periodes": {
        c: {"type": t, "cloture": d, "donnees": {"resultat_net_ensemble": {"valeur_mdh": r},
                                                 "capitaux_propres_part_groupe": {"valeur_mdh": k}}}
        for c, (t, d, r, k) in periodes.items()}}), encoding="utf-8")
    return tmp_path


def test_une_periode_relevee_a_son_resultat_et_ses_capitaux_propres(tmp_path):
    """25/12/2026 : CMGP n'a publié pour le S1 2026 qu'un communiqué (résultat seul)."""
    d = _dossier(tmp_path, a=("annuel", "2025-12-31", 10.0, 80.0), s0=("semestriel", "2025-06-30", 4.0, 70.0),
                 s1=("semestriel", "2026-06-30", 5.0, None))
    assert CR.comptes_releves("XXX", "2026-12-25", d) == {"annuel": True, "semestriel": False}
    assert CR.comptes_releves("ABSENT", "2026-12-25", d) == {"annuel": False, "semestriel": False}


def test_le_critere_vieillit_au_delai_de_depot_de_la_societe():
    """Quatre mois après la clôture pour un exercice, trois pour un semestre."""
    assert CR.a_jour("2025-12-31", "annuel", "2027-04-30") and not CR.a_jour("2025-12-31", "annuel", "2027-05-01")
    assert CR.a_jour("2025-06-30", "semestriel", "2026-09-30")
    assert not CR.a_jour("2025-06-30", "semestriel", "2026-10-01")
    # Cartier Saada, semestre clos le 30/09 : le suivant se dépose jusqu'au 31/12.
    assert CR.a_jour("2025-09-30", "semestriel", "2026-12-31") and not CR.a_jour("2025-09-30", "semestriel", "2027-01-01")
    assert not CR.a_jour(None, "annuel", "2026-12-25")


def test_exercice_et_semestre_releves_comptent_un_point_chacun(monkeypatch):
    def conf(a, s):
        monkeypatch.setattr(ud, "comptes_releves", lambda t, au: {"annuel": a, "semestriel": s})
        return ud._meta_ticker("ATW", "cdg", "2026-10-06", df)["confidence"]
    df = pd.DataFrame([{"d": f"2026-09-{j:02d}", "o": 700, "h": 700 + j, "l": 690, "c": 699 + j / 2, "v": 9000}
                       for j in range(1, 29)])
    assert [conf(True, True) - conf(False, False), conf(True, False) - conf(False, False)] == [2, 1]


def test_un_titre_sans_echange_mesure_reste_a_deux(monkeypatch):
    """Label'Vie et Watec, cotés depuis quelques jours : comptes relevés, liquidité inconnue."""
    monkeypatch.setattr(ud, "comptes_releves", lambda t, au: {"annuel": True, "semestriel": True})
    assert ud._meta_ticker("LBG", "cdg", "2099-01-01", None)["confidence"] == 2


def test_des_comptes_releves_ne_disent_jamais_donnees_insuffisantes():
    """Le défaut corrigé : 12 titres à 1/5, comptes relevés, faute de note interne."""
    for t in ("LES", "SNP", "STR", "INV", "ENK", "SAF", "STK", "NRJ", "LPH", "LBG", "WTC"):
        assert CR.comptes_releves(t, "2026-12-25") == {"annuel": True, "semestriel": True}, t
    assert CR.comptes_releves("IBM", "2026-12-25") == {"annuel": False, "semestriel": False}


def test_ib_maroc_sans_comptes_est_plafonne_et_motive():
    c = sans_comptes("IBM")
    assert c["dernier_depot"] == "2023-10-31" and "redressement" in c["motif"]
    m = ud._meta_ticker("IBM", "cdg", "2026-10-06", None)
    assert m["confidence"] <= 1 and m["comptes_absents"]["dernier_depot"] == "2023-10-31"
    assert ud._meta_ticker("ATW", "cdg", "2026-10-06", None)["comptes_absents"] is None


def test_bpa_json_ne_contient_que_nos_tickers():
    bpa = json.loads((RACINE / "bpa.json").read_text(encoding="utf-8"))
    # Une valeur radiée garde son BPA, archivé (LBV à partir du 15/12/2026,
    # bvc_config.CONVERSIONS) : ce n'est pas un ticker inconnu.
    from bvc_config import VALEURS_RADIEES
    connus = set(TICKERS_ALL) | set(VALEURS_RADIEES)
    assert set(bpa) <= connus, sorted(set(bpa) - connus)
