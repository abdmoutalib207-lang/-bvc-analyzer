"""Contexte sectoriel (datasets/contexte_sectoriel/) — 22/12/2026.

Garantit : chaque ligne porte sa source ou sa formule ; totaux et variations se
recalculent ; la seule source recopiée est data.gov.ma (licence ODbL), jamais le
site de l'ACAPS dont la notice légale interdit la recopie ; l'écran cite
l'organisme, la licence, et dit que ce ne sont pas les chiffres du titre.
"""
import json
import re
from pathlib import Path

import pytest

import bvc_config as C

RACINE = Path(__file__).resolve().parent.parent
D = json.loads((RACINE / "datasets" / "contexte_sectoriel" / "assurance.json").read_text(encoding="utf-8"))
ECRAN = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
LIGNES = {ligne["cle"]: ligne for ligne in D["lignes"]}
CARTE = ECRAN[ECRAN.index("// ── FICHE : « LE SECTEUR DE L'ASSURANCE »"):ECRAN.index("// ── TICKER NEWS (inline")]


@pytest.mark.parametrize("cle", LIGNES)
def test_ligne_sourcee_et_recalculee(cle):
    ligne = LIGNES[cle]
    v = ligne["valeurs"]
    assert len(v) == len(D["periodes"]) and all(x > 0 for x in v)
    if ligne["statut"] == "calcule":
        parts = [LIGNES[c]["valeurs"] for c in ligne["formule"].split(" + ")]
        assert v == [round(sum(x), 1) for x in zip(*parts)]
    else:
        assert ligne["document"] in D["documents"] and ligne["libelle_imprime"]
        assert re.fullmatch(r"[A-Z]\d+:[A-Z]\d+", ligne["cellules"])
    attendu = v[-1] - v[-2] if ligne["unite"] == "%" else (v[-1] / v[-2] - 1) * 100
    assert ligne["variation"] == pytest.approx(attendu, abs=0.051)


def test_coherences_du_secteur():
    for i in range(len(D["periodes"])):
        def x(cle):
            return LIGNES[cle]["valeurs"][i]
        assert x("primes_auto") < x("primes_non_vie")
        assert x("placements_actions_cotees") < x("placements")
        # Le ROE imprimé se retrouve : résultat net / fonds propres, à l'arrondi près.
        assert x("resultat_net") / x("fonds_propres") * 100 == pytest.approx(x("roe"), abs=0.2)


def test_seule_la_source_sous_licence_ouverte_est_recopiee():
    assert D["licence"] == "ODbL"
    for doc in D["documents"].values():
        assert doc["url"].startswith("https://data.gov.ma/") and doc["page"].startswith("https://data.gov.ma/")
        assert re.fullmatch(r"[0-9a-f]{64}", doc["sha256"])
    assert set(D["plus_recent"]) == {"libelle", "url"}, "le site de l'ACAPS est un lien, sans chiffre"


def test_les_titres_sont_ceux_du_secteur():
    assert D["titres"] == sorted(t for t, s in C.COMPANY_SECTORS.items() if s == "Assurance" and t in C.TICKERS_ALL)


def test_la_fiche_montre_le_bloc_aux_seuls_titres_du_secteur():
    assert 'r.sector==="Assurance"&&<Pli' in ECRAN
    for texte in ("pas cette société", "data.gov.ma", "{d.licence}", "Rien n'entre dans le Score BVC"):
        assert texte in CARTE
    assert not re.search(r"(?i)acheter|vendre|éviter|surveiller", CARTE)
