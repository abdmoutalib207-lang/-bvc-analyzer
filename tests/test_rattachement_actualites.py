"""Audit du 26/12/2026, lot 2 : une actualité va à la bonne société, ou à aucune."""
import importlib.util
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "pipeline"))
sys.path.insert(0, str(RACINE))
_spec = importlib.util.spec_from_file_location("fetch_news_rattachement", RACINE / "pipeline/fetch_news.py")
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

# Titres réels du fil du 26/12/2026.
CAS = [
    ("La Caisse marocaine des retraites réussit l'audit de son système de management", []),
    ("NSIA Asset Management : faire de l'épargne populaire un levier", []),
    ("Eqdom annonce des changements majeurs dans le top management", ["EQD"]),
    ("Holcim Maroc accélère sa diversification avec deux acquisitions", ["LHM"]),
    ("Cartier Saada - Avis de convocation à l'AGM du 9 janvier 2027", ["CAR"]),
    ("La SRM Casablanca-Settat sécurise l'alimentation en eau", []),
    ("Service Client de l'Année 2027: M-AUTOMOTIV, un parc estimarqué", []),
    ("Meknès: le Groupe LabelVie inaugure un nouvel hypermarché", ["LBG"]),
    ("Label’Vie publie ses résultats", ["LBG"]),
    ("Label&#8217;Vie publie ses résultats", ["LBG"]),
    # Contrôle négatif : les vraies citations restent rattachées.
    ("Managem reporte le démarrage de la production gazière de Tendrara", ["MNG"]),
    ("Ciments du Maroc publie ses indicateurs", ["CIM"]),
    ("Réalisations Mécaniques - CP relatif aux indicateurs", ["SRM"]),
    ("Agma - CP relatif aux indicateurs du 3ème trimestre", ["AGM"]),
    ("Maghreb Oxygène - CP relatif aux indicateurs", ["MOX"]),
    ("Jet Contractors - CP relatif aux indicateurs", ["JET"]),
    ("AtlantaSanad - acquisition de la BMCI", ["ATL", "BMC"]),
    ("Med Paper et T2S en hausse", ["MDP", "T2S"]),
]


@pytest.mark.parametrize("titre,attendu", CAS)
def test_rattachement(titre, attendu):
    assert F._tag_tickers(titre) == attendu


def test_chaque_titre_cote_a_un_alias():
    """Un titre sans alias ne reçoit jamais d'actualité, sans que rien ne le dise."""
    import json
    cotes = {t["symbol"] for t in json.loads((RACINE / "data.json").read_text(encoding="utf-8"))["tickers"]}
    assert cotes - set(F.TICKER_ALIASES) == set()


def test_le_nom_officiel_de_chaque_societe_la_retrouve():
    """Aller-retour : le nom affiché dans le terminal suffit à rattacher l'article."""
    from bvc_config import COMPANY_NAMES
    rates = {t: n for t, n in COMPANY_NAMES.items()
             if t in F.TICKER_ALIASES and t not in ("LBV", "TIM") and t not in F._tag_tickers(f"{n} publie ses comptes")}
    # « Banque Populaire » seul est aussi le nom d'un réseau français : BCP se
    # retrouve par « BCP », « banques populaires », « groupe banque populaire ».
    assert set(rates) <= {"BCP"}, rates


def test_texte_propre_sans_entites_et_identifiant_garde():
    a = F._texte_propre({"id": "x", "title": "L&#8217;IPO &amp; la cote", "summary": None})
    assert a == {"id": "x", "title": "L’IPO & la cote", "summary": None}
