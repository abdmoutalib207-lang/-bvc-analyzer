"""Le briefing en six parties (20/12/2026). Chaque partie dit sa source,
chaque absence sa raison ; aucune probabilité subjective, aucun mot d'action."""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from pipeline import briefing as B  # noqa: E402

S = "2026-12-18"


def _b():
    return {"seance": S, "constats": ["Fait marquant de test."],
            "veille": {"ecart_volume_pct": 78.3},
            "concentration": None, "volumes": [], "matieres": [],
            "niveaux": {"masi": None},
            "a_surveiller": {"_regle": "r", "a_publie": [], "a_bouge": [
                {"symbol": "SMI", "name": "SMI", "echange_dh": 5.9e6,
                 "criteres": [{"code": "extreme", "texte": "au plus bas de douze mois"}]}]}}


def _data(m20_asof=S):
    return {"masi": {"value": 16153.36, "change_pct": -0.08, "asof": S,
                     "ytd_pct": -14.29, "volume_mad": 4.29e8},
            "masi20": {"value": 1197.7, "change_pct": -0.26, "ytd_pct": -19.38,
                       "asof": m20_asof},
            "tickers": [{"symbol": "SMI", "price": 3125.0, "chg": -9.99}]}


def _bougies():
    return {"SMI": [{"d": "2026-12-17", "h": 3500, "l": 3400},
                    {"d": S, "h": 3400, "l": 3125}]}


def test_six_parties_et_lecture():
    p = B.parties(_b(), _data(), {"marche": {S: {"capitalisation": 9.45e11}}},
                  bougies=_bougies())
    assert list(p) == ["synthese", "activite", "valeurs_suivies", "scenarios",
                       "macro", "niveaux", "lecture"]
    assert p["lecture"]["titre"] == "Lecture de la séance"
    s = p["synthese"]
    assert s["masi"]["cours"] == 16153.36 and s["capitalisation_dh"] == 9.45e11
    assert s["fait_marquant"] == "Fait marquant de test." and s["source"]


def test_valeur_suivie_porte_zones_datees_et_diagnostic():
    v = B.parties(_b(), _data(), {}, bougies=_bougies())["valeurs_suivies"]["titres"][0]
    assert (v["cloture"], v["variation_pct"], v["montant_dh"]) == (3125.0, -9.99, 5.9e6)
    assert (v["zone_basse"], v["zone_haute"]) == (3125, 3500)
    assert v["fenetre"]["du"] == "2026-12-17" and v["diagnostic"] == "au plus bas de douze mois"


def test_absences_dites_avec_raison():
    p = B.parties(_b(), _data(m20_asof="2026-12-17"), {}, bougies=_bougies())
    for cle in ("masi20", "capitalisation_dh"):
        assert p["synthese"][cle]["valeur"] is None and p["synthese"][cle]["raison"]
    assert p["activite"]["blocs"]["valeur"] is None
    assert p["macro"]["valeur"] is None and p["scenarios"]["valeur"] is None


def test_ni_probabilite_subjective_ni_mot_d_action():
    texte = json.dumps(B.parties(_b(), _data(), {}, bougies=_bougies()),
                       ensure_ascii=False).upper()
    for mot in ("ACHETER", "VENDRE", "ÉVITER", "SURVEILLER", "VERDICT",
                "PROBABILITÉ DE", "OBJECTIF DE COURS"):
        assert mot not in texte, mot


def test_composer_publie_les_parties():
    d = json.loads((RACINE / "data.json").read_text(encoding="utf-8"))
    b = B.composer(d)
    assert "parties" in b and b["parties"]["synthese"]["seance"] == b["seance"]
