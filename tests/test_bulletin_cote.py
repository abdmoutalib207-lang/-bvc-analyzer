"""Physionomie du bulletin de la cote : colonnes lues par position, en-tête
répété ignoré, contrôles d'addition, branchement dans le briefing (20/12/2026)."""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from pipeline import briefing as B  # noqa: E402
from pipeline import bulletin_cote as BC  # noqa: E402


def _mot(texte, x0, x1, top):
    return {"text": texte, "x0": x0, "x1": x1, "top": top}


def _ligne(top, label, cours, qte, montant, n):
    m = [_mot(t, 27 + 30 * i, 50 + 30 * i, top) for i, t in enumerate(label.split())]
    if cours:
        m.append(_mot(cours, 259, 277, top))
    m += [_mot(qte, 333, 351, top), _mot(montant, 419, 460, top), _mot(n, 561, 565, top)]
    return m


class _Page:
    def __init__(self, lignes):
        self.mots = [w for ln in lignes for w in ln]

    def extract_text(self):
        return "Séance du 18/12/2026 Bulletin de la cote N°235\nPHYSIONOMIE DES TRANSACTIONS"

    def extract_words(self, **_):
        return self.mots


class _Pdf:
    def __init__(self, pages):
        self.pages = pages


def _pdf():
    entete = _ligne(10, "MARCHE CENTRAL", None, "10", "1 000,50", "3")
    p1 = _Page([entete, _ligne(20, "ACTIONS", None, "10", "1 000,50", "3"),
                _ligne(30, "AFRIC INDUSTRIES", "100,05", "10", "1 000,50", "3"),
                _ligne(40, "MARCHE DE BLOCS", None, "91 732", "117 050 032,00", "2")])
    # La page suivante répète l'en-tête du marché central : les blocs continuent.
    p2 = _Page([entete, _ligne(20, "ACTIONS", None, "91 732", "117 050 032,00", "2"),
                _ligne(30, "OULMES", "1 276,00", "91 732", "117 050 032,00", "2"),
                _ligne(40, "TOTAL GENERAL", None, "91 742", "117 051 032,50", "5")])
    return _Pdf([p1, p2])


def test_lecture_par_colonnes_et_en_tete_repete():
    ph = BC.lire_physionomie(_pdf())
    assert ph["seance"] == "2026-12-18" and ph["numero"] == 235
    mb = ph["marches"]["marche_de_blocs"]
    assert mb["montant_dh"] == 117050032.0 and mb["quantite"] == 91732
    assert mb["instruments"] == [{"nom": "OULMES", "categorie": "ACTIONS", "cours": 1276.0,
                                  "quantite": 91732, "montant_dh": 117050032.0, "contrats": 2}]
    assert ph["marches"]["marche_central"]["montant_dh"] == 1000.5
    assert all(ph["controles"].values()) and len(ph["controles"]) == 3


def test_un_controle_faux_refuse_l_enregistrement(tmp_path):
    ph = BC.lire_physionomie(_pdf())
    ph["controles"]["somme_des_marches_egale_total"] = False
    assert not BC.enregistrer(ph, "u", "s", chemin=tmp_path / "h.json")
    assert not (tmp_path / "h.json").exists()


def test_url_du_bulletin():
    assert BC.url_du_bulletin("2026-12-18").endswith("/bulletins/2026-12/fr/BCFR_20261218.pdf")


def test_historique_publie_recoupe_l_audit_du_11_11():
    h = json.loads((RACINE / "pipeline" / "physionomie_history.json").read_text(encoding="utf-8"))
    s = h["seances"]["2026-11-11"]
    assert s["marches"]["marche_central"]["montant_dh"] == 134765180.59
    assert s["marches"]["marche_de_blocs"]["montant_dh"] == 936940000.0
    assert s["marches"]["transferts"]["montant_dh"] == 42250.0
    for v in h["seances"].values():
        assert all(v["controles"].values()) and v["source"]["sha256"] and v["source"]["url"]


def _brief():
    return {"seance": "2026-12-18", "constats": [], "a_surveiller": {}, "niveaux": {}}


def test_le_briefing_lit_les_blocs_de_la_seance():
    ph = BC.lire_physionomie(_pdf())
    data = {"masi": {"volume_mad": 1000.5}, "tickers": []}
    a = B.parties(_brief(), data, {"physionomie": {"2026-12-18": ph}}, bougies={})["activite"]
    assert a["blocs"]["valeur"] == 117050032.0
    assert a["blocs"]["instruments"][0]["nom"] == "OULMES"
    assert a["ecart_central_indice_dh"] == 0.0 and a["total_general_dh"] == 117051032.5


def test_sans_bulletin_de_la_seance_les_blocs_restent_inconnus():
    ph = BC.lire_physionomie(_pdf())
    a = B.parties(_brief(), {"masi": {}, "tickers": []},
                  {"physionomie": {"2026-12-17": ph}}, bougies={})["activite"]
    assert a["blocs"]["valeur"] is None and "non relevé" in a["blocs"]["raison"]
