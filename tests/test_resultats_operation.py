"""Les « résultats » d'une opération financière ne sont pas des comptes (01/01/2027).

Le briefing du 31/12/2026 annonçait un dépôt de résultats d'Attijariwafa bank :
le titre portait sur les résultats d'un emprunt obligataire. Règle commune :
`pipeline.depots_ammc.est_depot_de_resultats`.
"""
import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from pipeline.briefing import depots_du_jour  # noqa: E402
from pipeline.depots_ammc import (_RESULTATS, depots_par_ticker, est_depot_de_resultats,  # noqa: E402
                                  est_resultat_d_operation)
from pipeline.enrich_news import enrich_article  # noqa: E402

# Les cinq titres réels que l'ancienne règle retenait à tort.
OPERATIONS = [
    "Attijariwafa Bank - CP relatif à la publication des résultats de l'emprunt obligataire subordonné d'un montant global de 1 milliard de dhs",
    "WATEC - CP relatif aux résultats de l'opération d'introduction en bourse",
    "CMT - CP relatif aux résultats de l'OPA obligatoire portant sur les actions CMT",
    "Laprophan - CP relatif aux résultats de l'introduction en bourse",
    "Auto Hall - CP relatif aux résultats de l'augmentation de capital",
]
COMPTES = [
    "TGCC - Résultats financiers du 1er semestre 2026",
    "Cartier Saada - Résultats financiers du 1er semestre de l'exercice à cheval 2026-2027",
    "Cartier Saada - CP relatif à un avertissement sur les résultats semestriels au 30 septembre 2026",
    "Promopharm - CP relatif à la publication d'un profit warning sur les résultats du 1er semestre 2026",
    "Vicenne - CP relatif au RFS du 1er semestre 2026",
    "Mutandis - RFS juin 2026",
    "Attijariwafa bank - Résultats de l'exercice 2026",
    "X - Rapport financier annuel 2026",
    # les deux à la fois : les comptes l'emportent
    "X - CP relatif aux résultats de l'augmentation de capital et aux résultats du 1er semestre 2026",
    "X - Résultats de l'OPA et du 1er semestre 2026",
    # opération inconnue de la liste : retenue, un titre de trop vaut mieux que des comptes manqués
    "X - Résultats de l'opération Horizon",
]


@pytest.mark.parametrize("titre", OPERATIONS)
def test_une_operation_n_est_pas_un_depot_de_comptes(titre):
    assert _RESULTATS.search(titre), "le titre doit contenir « résultats », sinon le cas ne teste rien"
    assert not est_depot_de_resultats(titre)


@pytest.mark.parametrize("titre", COMPTES)
def test_les_comptes_et_avertissements_restent_retenus(titre):
    assert est_depot_de_resultats(titre)


def test_les_323_titres_reels_du_registre():
    """Les titres AMMC du 01/01/2027, figés : seules les cinq opérations sont écartées.
    Figés exprès — un nouveau dépôt ne doit pas pouvoir bloquer la publication."""
    titres = json.loads((RACINE / "tests" / "fixtures" / "titres_ammc_2027-01-01.json")
                        .read_text(encoding="utf-8"))["titres"]
    avant = [t for t in titres if _RESULTATS.search(t)]
    assert (len(titres), len(avant)) == (323, 132)
    assert sorted(t for t in avant if not est_depot_de_resultats(t)) == sorted(OPERATIONS)
    assert [t for t in titres if est_depot_de_resultats(t) and t not in avant] == []


def test_une_operation_ne_masque_plus_le_dernier_depot_de_comptes():
    e = [{"date": "2026-12-31", "titre": OPERATIONS[0], "url": "emprunt"},
         {"date": "2026-09-30", "titre": "Attijariwafa Bank - Résultats financiers du 1er semestre 2026", "url": "s1"}]
    assert depots_par_ticker(e)["ATW"]["url"] == "s1"


def test_le_briefing_du_31_12_ne_compte_que_cartier_saada():
    e = [{"date": "2026-12-31", "titre": OPERATIONS[0], "url": "a"},
         {"date": "2026-12-31", "titre": COMPTES[1], "url": "b"}]
    d = depots_du_jour(e, "2026-12-31")
    assert [x["ticker"] for x in d["titres"]] == ["CAR"] and d["autres_emetteurs"] == []


@pytest.mark.parametrize("titre", OPERATIONS)
def test_les_actualites_suivent_la_meme_regle(titre):
    a = enrich_article({"title": titre, "summary": "Publication de l’émetteur référencée par l’AMMC.",
                        "source_tier": "S1", "category": "bvc", "tickers": ["ATW"]})
    assert a["event_type"] == "operation_capital"


def test_les_actualites_de_comptes_restent_des_resultats():
    assert enrich_article({"title": COMPTES[0], "tickers": ["TGCC"]})["event_type"] == "resultats"
    assert not est_resultat_d_operation("Résultat net en hausse, offre commerciale élargie")
