"""Accueil : chaque chiffre du MASI une seule fois, chaque tuile une seule mesure (25/12/2026).

Constat avant : graphique du MASI ouvert, le niveau était écrit trois fois,
la variation et le volume deux fois ; le critère « variation » redonnait les
titres des hausses et des baisses ; « à peu près équilibrées » pour 40 hausses
et 24 baisses. Le graphique mémorisé s'ouvrait aussi en tête de chaque fiche.
"""
import re
from pathlib import Path

import pytest

from pipeline.redaction import redaction_seche

RACINE = Path(__file__).resolve().parent.parent
SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")


def _bloc(debut, fin):
    i = SRC.index(debut)
    return SRC[i:SRC.index(fin, i)]


def test_le_choix_du_graphique_ne_suit_pas_sur_les_autres_onglets():
    c = _bloc("const CarteIndices=(", "\n};\n")
    assert 'vue==="accueil"?graphe:ici' in c
    assert 'vue==="accueil"?setGraphe(' in c and "setIci(" in c
    assert "<CarteIndices masi={masi} vue={tab}" in SRC


def test_une_tuile_une_mesure():
    t = _bloc("const Tuile=(", "\n};\n")
    corps = t[t.index("{ligne?"):]
    assert re.search(r"\{ligne\?.*?:score\?.*?exactBVC.*?:<div.*?fmt\(r\.price\)", corps, re.S)
    assert corps.count("fmt(r.price)") == 1 and corps.count("exactBVC") == 1


def test_le_critere_variation_ne_redit_pas_les_hausses_et_les_baisses():
    a = _bloc("const Accueil=(", "\n};\n")
    assert '"variation"' in a
    assert "séance du jour" not in a


def _lecture(ratio, indice, moment="cloture"):
    return redaction_seche({"moment": moment, "accord": {"ratio": ratio, "sens_indice": indice}}).replace("L'essentiel. ", "").split(".")[0]


@pytest.mark.parametrize("ratio,indice,attendu", [
    (0.05, "hausse", "Hausses et baisses se sont à peu près équilibrées"),
    (0.23, "hausse", "Les hausses l'ont emporté sur les baisses"),
    (0.23, "baisse", "Les hausses l'ont emporté sur les baisses, alors que l'indice recule"),
    (-0.23, "baisse", "Les baisses l'ont emporté sur les hausses"),
    (0.6, "hausse", "La grande majorité des valeurs a progressé"),
    (-0.6, "hausse", "La grande majorité des valeurs a reculé, alors que l'indice progresse"),
])
def test_la_phrase_de_largeur_dit_ce_que_les_comptes_montrent(ratio, indice, attendu):
    assert _lecture(ratio, indice) == attendu


def test_en_seance_la_phrase_reste_au_present():
    assert _lecture(0.23, "hausse", "seance") == "À ce stade, les hausses l'emportent sur les baisses"
