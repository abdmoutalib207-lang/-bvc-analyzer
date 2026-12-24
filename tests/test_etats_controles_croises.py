"""Contrôles croisés sur datasets/etats_financiers/<TICKER>.json (lot 13, relecture indépendante).

Trois fautes de lecture sont revenues deux fois et ne se voient pas dans une cellule isolée :

(a) une valeur IDENTIQUE entre une période et la précédente, sur une ligne de flux ou de trésorerie
    (MIC H1-2024 : trésorerie du 31/12/2023 prise pour celle du 30/06/2024 ; MGL H1-2026 : colonne de
    l'exercice 2025 prise pour le semestre) ;
(b) des flux d'exploitation, d'investissement et de financement qui ne bouclent pas avec la variation de
    trésorerie (AFM FY2024 : ligne décalée par l'émetteur) ;
(c) un dividende qui ne redonne pas le report à nouveau (MGL : le C3 « colonne N » est le dividende versé
    pendant N, au titre de N-1) : RAN N+1 = RAN N + résultat − dividende × nombre d'actions.

Chaque contrôle a son contrôle négatif. Les violations des lots précédents ne sont pas corrigées ici : elles sont
déclarées en xfail strict, nommées, avec leur raison.
"""
import json
import re
from pathlib import Path

import pytest

DOSSIER = Path(__file__).resolve().parent.parent / "datasets" / "etats_financiers"
FICHIERS = sorted(DOSSIER.glob("*.json"))
CLES_FLUX = ("flux_exploitation", "flux_investissement")


def _charge(chemin):
    return json.loads(chemin.read_text(encoding="utf-8"))


def _chrono(doc):
    return sorted(doc["periodes"].items(), key=lambda kv: kv[1]["cloture"])


def _lignes(cellule, cle):
    """(nom de ligne, valeur, note) : la cellule, et les composantes de trésorerie d'une dette nette."""
    if cellule.get("valeur_mdh") is None:
        return
    if cle in CLES_FLUX:
        yield cle, cellule["valeur_mdh"], cellule.get("note") or ""
    for nom, comp in (cellule.get("composantes") or {}).items() if cle == "dette_nette" else ():
        if nom.startswith("tresorerie") and comp.get("valeur_mdh") is not None:
            yield f"dette_nette/{nom}", comp["valeur_mdh"], comp.get("note") or ""


# ── (a) valeur identique à celle de la période précédente ─────────────────────────────────────

def doublons_inter_periodes(doc):
    """Lignes dont la valeur non nulle est identique à celle de la période chronologiquement précédente,
    sans note qui le justifie (le mot « identique »)."""
    precedent = {}
    out = []
    for per, p in _chrono(doc):
        vus = {}
        for cle, cellule in p["donnees"].items():
            for nom, v, note in _lignes(cellule, cle):
                vus[nom] = (v, note)
        for nom, (v, note) in vus.items():
            if nom in precedent and v != 0 and abs(v - precedent[nom][1]) < 1e-9 and "identique" not in note.lower():
                out.append((precedent[nom][0], per, nom, v))
        for nom, (v, _) in vus.items():
            precedent[nom] = (per, v)
    return out


# Violations connues d'autres lots : à relire, non corrigées ici.
DOUBLONS_CONNUS = {
    "DHO": "lot 9 : flux d'investissement FY2019 et S1 2020 identiques (−104,595032), à relire à la pièce, non corrigé ici",
    "HPS": "lot 9 : trésorerie passif FY2025 et S1 2026 identiques (40,0), à relire à la pièce, non corrigé ici",
}


def _params():
    return [pytest.param(c, id=c.stem, marks=pytest.mark.xfail(strict=True, reason=DOUBLONS_CONNUS[c.stem]) if c.stem in DOUBLONS_CONNUS else ()) for c in FICHIERS]


@pytest.mark.parametrize("chemin", _params())
def test_aucune_valeur_identique_sans_justification(chemin):
    assert doublons_inter_periodes(_charge(chemin)) == []


def test_controle_negatif_doublon():
    doc = {"periodes": {
        "FY2023": {"cloture": "2023-12-31", "donnees": {"flux_investissement": {"valeur_mdh": 0.593}}},
        "H1-2024": {"cloture": "2024-06-30", "donnees": {"flux_investissement": {"valeur_mdh": 0.593}}}}}
    assert doublons_inter_periodes(doc) == [("FY2023", "H1-2024", "flux_investissement", 0.593)]
    doc["periodes"]["H1-2024"]["donnees"]["flux_investissement"]["note"] = "valeur identique à celle de l'exercice : vérifiée à la page 3"
    assert doublons_inter_periodes(doc) == []


# ── (b) les flux bouclent avec la variation de trésorerie ─────────────────────────────────────

def ecarts_bouclage(doc, tol=0.0025):
    out = []
    for per, p in doc["periodes"].items():
        fx, fi = p["donnees"].get("flux_exploitation") or {}, p["donnees"].get("flux_investissement") or {}
        b = fx.get("bouclage_flux")
        if not b or fx.get("valeur_mdh") is None or fi.get("valeur_mdh") is None:
            continue
        somme = fx["valeur_mdh"] + fi["valeur_mdh"] + b["financement_mdh"] + b.get("incidence_change_mdh", 0.0)
        if abs(somme - b["variation_tresorerie_mdh"]) > tol:
            out.append((per, round(somme, 6), b["variation_tresorerie_mdh"]))
    return out


@pytest.mark.parametrize("chemin", FICHIERS, ids=lambda p: p.stem)
def test_les_flux_bouclent(chemin):
    assert ecarts_bouclage(_charge(chemin)) == []


def test_bouclage_effectivement_exerce():
    n = sum(1 for c in FICHIERS for p in _charge(c)["periodes"].values() if (p["donnees"].get("flux_exploitation") or {}).get("bouclage_flux"))
    assert n >= 4, "le bouclage doit porter au moins AFM FY2024-FY2025 et MGL FY2024-FY2025"


def test_controle_negatif_bouclage():
    doc = {"periodes": {"FY2024": {"donnees": {
        "flux_exploitation": {"valeur_mdh": 52.437, "bouclage_flux": {"financement_mdh": -19.598614, "incidence_change_mdh": -0.032992, "variation_tresorerie_mdh": 20.443978}},
        "flux_investissement": {"valeur_mdh": 7.7099}}}}}
    assert ecarts_bouclage(doc) != []
    doc["periodes"]["FY2024"]["donnees"]["flux_investissement"]["valeur_mdh"] = -12.361237
    assert ecarts_bouclage(doc) == []


# ── (c) pont du report à nouveau ─────────────────────────────────────────────────────────────

def _composante(doc, per, nom):
    x = doc["periodes"][per]["donnees"]
    c = x.get("capitaux_propres_pg_somme") or x.get("capitaux_propres_part_groupe") or {}
    comp = (c.get("composantes") or {}).get(nom)
    return comp["valeur_mdh"] if comp else None


def ecarts_pont_ran(doc, tol_par_action=0.05):
    """Archétype bank en comptes sociaux : le dividende par action implicite du pont du report à nouveau,
    (RAN N + résultat N − RAN N+1 − variation des réserves) ÷ nombre d'actions, redonne le dividende relevé
    (tolérance 0,05 DH : arrondi en milliers de dirhams des quatre postes)."""
    if doc.get("archetype") != "bank" or doc.get("perimetre_principal") != "social":
        return []
    annees = sorted(p for p in doc["periodes"] if p.startswith("FY"))
    out = []
    for a, b in zip(annees, annees[1:]):
        if int(b[2:]) != int(a[2:]) + 1:
            continue
        ran_a, rn_a, ran_b = _composante(doc, a, "report_a_nouveau"), _composante(doc, a, "resultat_net_de_l_exercice"), _composante(doc, b, "report_a_nouveau")
        res_a, res_b = _composante(doc, a, "reserves_et_primes_liees_au_capital"), _composante(doc, b, "reserves_et_primes_liees_au_capital")
        div = (doc["periodes"][a]["donnees"].get("dividende_par_action_propose") or {}).get("valeur_mdh")
        nb = (doc["periodes"][a]["donnees"].get("nombre_actions") or {}).get("valeur_mdh") or (doc["periodes"][b]["donnees"].get("nombre_actions") or {}).get("valeur_mdh")
        if None in (ran_a, rn_a, ran_b, div, nb):
            continue
        dres = (res_b - res_a) if None not in (res_a, res_b) else 0.0
        implicite = (ran_a + rn_a - ran_b - dres) * 1e6 / nb
        if abs(implicite - div) > tol_par_action:
            out.append((a, round(implicite, 3), div))
    return out


@pytest.mark.parametrize("chemin", FICHIERS, ids=lambda p: p.stem)
def test_pont_du_report_a_nouveau(chemin):
    assert ecarts_pont_ran(_charge(chemin)) == []


def test_pont_effectivement_exerce():
    doc = _charge(DOSSIER / "MGL.json")
    annees = [p for p in doc["periodes"] if p.startswith("FY") and (doc["periodes"][p]["donnees"].get("dividende_par_action_propose") or {}).get("valeur_mdh") is not None]
    ponts = [a for a in annees if _composante(doc, a, "report_a_nouveau") is not None]
    assert len(ponts) >= 5


def test_controle_negatif_pont():
    def cel(ran, rn):
        return {"capitaux_propres_part_groupe": {"composantes": {"report_a_nouveau": {"valeur_mdh": ran}, "resultat_net_de_l_exercice": {"valeur_mdh": rn}}},
                "dividende_par_action_propose": {"valeur_mdh": 50.0}, "nombre_actions": {"valeur_mdh": 1384182}}
    doc = {"archetype": "bank", "perimetre_principal": "social", "periodes": {"FY2018": {"donnees": cel(234.835, 100.237)}, "FY2019": {"donnees": cel(265.863, 106.619)}}}
    assert ecarts_pont_ran(doc) == []
    doc["periodes"]["FY2018"]["donnees"]["dividende_par_action_propose"]["valeur_mdh"] = 53.0
    assert ecarts_pont_ran(doc) != []


# ── flux d'exploitation : jamais la ligne « avant impôts » (Maroc Telecom, S1 2020 à 2026, corrigé le 23/12/2026) ──
def _flux_avant_impots(doc):
    return [per for per, p in (doc.get("periodes") or {}).items()
            if re.search(r"avant\s+imp[oô]t", (p["donnees"].get("flux_exploitation") or {}).get("citation") or "", re.I)]


def test_flux_exploitation_jamais_avant_impots():
    fautes = {}
    for chemin in sorted((Path(__file__).resolve().parents[1] / "datasets" / "etats_financiers").glob("*.json")):
        f = _flux_avant_impots(json.loads(chemin.read_text(encoding="utf-8")))
        if f:
            fautes[chemin.stem] = f
    assert not fautes, fautes
    # contrôle négatif : la citation fautive d'origine est bien refusée
    faux = {"periodes": {"H1-2025": {"donnees": {"flux_exploitation": {
        "citation": "Flux nets de trésorerie provenant des activités d’exploitation avant impôts 8 553 10 804"}}}}}
    assert _flux_avant_impots(faux) == ["H1-2025"]


def _flux_sans_ligne_nommee(doc):
    """Citation réduite à des chiffres : la note doit dire quelle ligne a été lue (six des sept citations fautives
    de Maroc Telecom n'avaient ni libellé ni note)."""
    return [(per, m) for per, p in (doc.get("periodes") or {}).items() for m in ("flux_exploitation", "flux_investissement")
            for c in [p["donnees"].get(m) or {}]
            if c.get("valeur_mdh") is not None and not re.search(r"[A-Za-zÀ-ÿ]{4}", c.get("citation") or "") and not c.get("note")]


def test_flux_cite_ou_nomme_sa_ligne():
    fautes = {}
    for chemin in sorted((Path(__file__).resolve().parents[1] / "datasets" / "etats_financiers").glob("*.json")):
        f = _flux_sans_ligne_nommee(json.loads(chemin.read_text(encoding="utf-8")))
        if f:
            fautes[chemin.stem] = f
    assert not fautes, fautes
    faux = {"periodes": {"H1-2020": {"donnees": {"flux_exploitation": {"valeur_mdh": 4461.0, "citation": "8 135 4 461"}}}}}
    assert _flux_sans_ligne_nommee(faux) == [("H1-2020", "flux_exploitation")]


def test_maroc_telecom_flux_semestriels_apres_impots():
    """Valeurs de la ligne (a) des tableaux des flux ; exploitation + investissement + financement + change = variation."""
    doc = json.loads((Path(__file__).resolve().parents[1] / "datasets/etats_financiers/IAM.json").read_text(encoding="utf-8"))
    # financement (d), change (g), variation : lus sur la même page que (a) et (b)
    autres = {"H1-2020": (894, 42, 788), "H1-2021": (-3680, -69, -215), "H1-2022": (-3082, -80, 264)}
    for per, (d, g, var) in autres.items():
        x = doc["periodes"][per]["donnees"]
        assert abs(x["flux_exploitation"]["valeur_mdh"] + x["flux_investissement"]["valeur_mdh"] + d + g - var) <= 2, per
