"""« Dernier trimestre » sur la fiche (lot 2, 19/12/2026) — pipeline/fiche_trimestre.py.

Le bloc RANGE les cellules relevées dans datasets/indicateurs_trimestriels/ :
aucune ligne sans chiffre imprimé, aucune conversion de devise, variation
recalculée sur deux cellules imprimées, solde à une date hors du tableau,
« sans objet » jamais présenté comme un silence de la société, hors Score BVC.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from pipeline import fiche_trimestre as FT

RACINE = Path(__file__).resolve().parent.parent
JEUX = FT.charger()


def _cellule(doc, cle):
    return (doc.get("indicateurs") or {}).get(cle) or {}


def _attendu(c):
    if c.get("valeur_mdh") is not None:
        return c["valeur_mdh"], "MDH"
    if c.get("unite") == "DT":
        return round(c["valeur"] * 1e-6, 3), "M DT"
    return c.get("valeur"), c.get("unite")


@pytest.mark.parametrize("ticker", sorted(JEUX))
def test_chaque_ligne_est_une_cellule_imprimee(ticker):
    doc = JEUX[ticker]
    b = FT.bloc_trimestre(doc)
    cles = {k: (a, n1) for k, a, n1, _ in FT._LIGNES}
    for l in b["lignes"]:
        an, n1 = cles[l["cle"]]
        c = _cellule(doc, an)
        assert c.get("statut") == "publie", (ticker, l["cle"])
        v, u = _attendu(c)
        assert (l["n"], l["unite"]) == (v, u), (ticker, l["cle"])
        c1 = _cellule(doc, n1)
        if l["n1"] is not None:
            assert c1.get("statut") == "publie"
            assert l["n1"] == _attendu(c1)[0]
            if l["n1"] > 0:
                assert l["variation_pct"] == round((l["n"] / l["n1"] - 1) * 100, 1)
        else:
            assert l["variation_pct"] is None and l["variation_motif"]
    for x in b["soldes"]:
        assert _cellule(doc, "endettement_net").get("statut") == "publie"
        assert x["valeur"] == _attendu(_cellule(doc, "endettement_net"))[0]


@pytest.mark.parametrize("ticker", sorted(JEUX))
def test_un_indicateur_vide_n_est_jamais_une_ligne(ticker):
    doc = JEUX[ticker]
    b = FT.bloc_trimestre(doc)
    for k, an, _, _ in FT._LIGNES:
        if _cellule(doc, an).get("statut") == "vide":
            assert k not in {l["cle"] for l in b["lignes"]}
    if _cellule(doc, "endettement_net").get("statut") == "vide":
        assert not b["soldes"]


def test_l_endettement_net_est_un_solde_hors_du_tableau():
    b = FT.bloc_trimestre(JEUX["ADH"])
    assert "endettement_net" not in {l["cle"] for l in b["lignes"]}
    assert b["soldes"] and b["soldes"][0]["libelle"] == "Endettement net au 30/09/2026"


def test_aucune_conversion_de_devise():
    """ENK publie en dinars : on change d'échelle (millions), jamais de devise."""
    b = FT.bloc_trimestre(JEUX["ENK"])
    assert b["lignes"] and all(l["unite"] == "M DT" for l in b["lignes"])
    assert all("(M DT)" in l["libelle"] for l in b["lignes"])
    assert {l["unite"] for v in JEUX.values() for l in FT.bloc_trimestre(v)["lignes"]} <= {"MDH", "M DT"}


def test_sans_objet_n_est_pas_un_silence():
    b = FT.bloc_trimestre(JEUX["ATW"])
    libs = {x["libelle"] for x in b["non_publies"]}
    assert "endettement net" not in libs and "investissements sur 9 mois" not in libs


def test_un_ecart_releve_est_une_reserve():
    b = FT.bloc_trimestre(JEUX["ENK"])
    assert any(r["libelle"] == "Écart relevé" for r in b["reserves"])
    assert not any("écart" in p["texte"].lower() for p in b["precisions"] if p["libelle"] == "Note du relevé")


def test_annexion_sur_data_json():
    data = json.loads((RACINE / "data.json").read_text(encoding="utf-8"))
    calcul = FT.annexer_trimestre(data["tickers"])
    releves = [t for t, v in calcul.items() if v and v["etat"] == "releve"]
    # 74 fichiers T3-2026, dont LBV radié (hors data.json depuis le 15/12/2026).
    assert len(releves) >= 70
    sans = [x["symbol"] for x in data["tickers"] if "trimestre" not in x]
    assert all(calcul[t] is None for t in sans)


def test_le_moteur_pose_le_bloc_sans_bloquer():
    src = (RACINE / "update_data.py").read_text(encoding="utf-8")
    i = src.index("from pipeline.fiche_trimestre import annexer_trimestre")
    avant, apres = src[i - 400:i], src[i:i + 500]
    assert "try:" in avant and "except Exception" in apres and "logger.exception" in apres


def test_hors_score_bvc():
    for f in ("pipeline/score_bvc.py",):
        assert "trimestre" not in (RACINE / f).read_text(encoding="utf-8")


def test_le_terminal_affiche_le_pli():
    s = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    assert "trimestre:t.trimestre" in s
    assert 'Pli titre={`Dernier trimestre (${r.trimestre.periode})`}' in s
    assert "non audités" in s


def test_exercice_decale_le_cumul_est_dit_sur_six_mois():
    """Cartier Saada (exercice avril-mars) : son cumul de 6 mois n'est jamais présenté comme un cumul de 9 mois."""
    b = FT.bloc_trimestre(JEUX["CAR"])
    libs = {l["cle"]: l["libelle"] for l in b["lignes"]}
    assert "ca_9m" not in libs and "6 mois" in libs["ca_6m"]
    assert any(p["libelle"] == "Exercice" and "avril" in p["texte"] for p in b["precisions"])
