"""Fiche « l'essentiel groupé » : une seule présentation pour les 83 titres (25/12/2026).

Demande d'Abd Moutalib : une présentation mieux organisée, sans copier un
autre site ; essai sur Alliances, puis étendue. Ces tests gardent : chaque
chiffre écrit une fois, rien de calculé qui ne vienne des fichiers publiés,
chaque société avec son vocabulaire et ses règles, et ses avertissements.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
JS = (RACINE / "fiche_essentiel.js").read_text(encoding="utf-8")
SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
NODE = shutil.which("node")


def _node(expression, sym="ADI"):
    script = f"""const React={{createElement(){{}}}};const perNSr=()=>false;{JS}
const e=JSON.parse(require('fs').readFileSync({json.dumps(str(RACINE / "datasets/etats_publies"))}+'/{sym}.json','utf8'));
console.log(JSON.stringify({expression}));"""
    r = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _releve(periode, cle):
    d = json.loads((RACINE / "datasets/etats_financiers/ADI.json").read_text(encoding="utf-8"))
    return d["periodes"][periode]["donnees"][cle]


def test_une_seule_presentation_pour_toutes_les_societes():
    assert "PILOTE" not in JS and "pilote" not in SRC
    assert SRC.count("<FicheEssentiel ") == 1
    for ancien in ("TroisChiffres", "EnTeteEssentiel", "RatiosDevise=", "Scénarios de prix"):
        assert ancien not in SRC, ancien


def test_charge_avant_le_bloc_compile():
    assert SRC.index('<script src="fiche_essentiel.js"></script>') < SRC.index('<script type="text/babel">')


def test_chaque_chiffre_une_seule_fois():
    lignes = re.findall(r'\bL\("(\w+)"', JS) + re.findall(r'FeLigne, \{ cle: "(\w+)"', JS)
    # P/B et ROE : deux branches exclusives, comptes en dirhams ou en devise.
    assert sorted(lignes) == ["cap", "dette", "div", "div_ordinaire", "pb", "pb", "pe", "pe12", "roe", "roe"]
    assert JS.count("exactBVC(vBVC)") == 1 and JS.count("${px(price)} DH`)") == 1
    detail = SRC[SRC.index("const Detail="):]
    assert '"roe_2025"' not in detail and "Haut 90j" not in detail
    assert "_52s$/" in detail            # les extrêmes 1 an sont sous le cours


@pytest.mark.skipif(NODE is None, reason="Node absent")
def test_chaque_metier_garde_son_vocabulaire():
    nom = 'feNom(e,"chiffre_affaires","Chiffre d\'affaires")'
    assert _node(nom, "ATW") == "Produit net bancaire"
    assert _node(nom, "WAF") == "Primes émises"
    assert _node(nom, "ADI") == "Chiffre d'affaires"


@pytest.mark.skipif(NODE is None, reason="Node absent")
def test_comptes_sociaux_le_resultat_de_la_societe():
    """Cartier Saada publie des comptes sociaux : pas de part du groupe."""
    assert not [x for x in _node('feSerie(e,"resultat_net_part_groupe",3)', "CAR") if x["v"] is not None]
    serie = _node("feBenefice(e,3)", "CAR")
    assert serie == _node('feSerie(e,"resultat_net_ensemble",3)', "CAR")
    assert any(x["v"] is not None for x in serie)


@pytest.mark.skipif(NODE is None, reason="Node absent")
def test_chaque_avertissement_publie_est_dit():
    titres = json.loads((RACINE / "data.json").read_text(encoding="utf-8"))["tickers"]
    reduit = [{"_meta": {k: t["_meta"].get(k) for k in ("comptes_absents", "rupture_methode", "comptes_plus_recents")},
               "ratios_publies": {"reserve_cac": (t.get("ratios_publies") or {}).get("reserve_cac")}} for t in titres]
    avis = _node(f"{json.dumps(reduit)}.map(r=>feAvis(r).map(a=>a.cle))")
    for t, r, a in zip(titres, reduit, avis):
        m = r["_meta"]
        attendu = (["absents"] if m["comptes_absents"] else []) + ["methode"] * len(m["rupture_methode"] or [])
        attendu += (["recents"] if m["comptes_plus_recents"] else []) + (["cac"] if r["ratios_publies"]["reserve_cac"] else [])
        assert a == attendu, t["symbol"]


def test_le_grand_graphique_reste_en_haut():
    # « Je préfère que tu garde l'ancien graphique en haut » (25/12/2026).
    assert "graphique={tel?graphique:null}" in SRC and "{!tel&&graphique}" in SRC
    assert SRC.count("<StockChart r={r}/>") == 1
    assert JS.index('className: "fe-date"') < JS.index("graphique && feH(") < JS.index("Combien paie-t-on")
    assert "FeCourbe" not in JS


def test_aucun_mot_d_action():
    for mot in ("acheter", "vendre", "éviter", "surveiller", "opportunité"):
        assert not re.search(rf"\b{mot}\b", JS, re.I), mot


@pytest.mark.skipif(NODE is None, reason="Node absent")
def test_barres_egales_aux_releves():
    for cle in ("chiffre_affaires", "resultat_net_part_groupe"):
        serie = _node(f"feSerie(e,{json.dumps(cle)},3)")
        assert len(serie) == 3
        for x in serie:
            c = _releve(f"FY{x['an']}", cle)
            assert x["v"] == pytest.approx(c["valeur_mdh"]) and x["page"] == c["page"]


@pytest.mark.skipif(NODE is None, reason="Node absent")
def test_changement_de_regles_comptables_dit():
    # 2025 : nouvelles règles de vente immobilière ; les barres d'avant ne se comparent pas.
    assert _node('feRupture(feSerie(e,"chiffre_affaires",3))') == "2025"
    assert _node('feRupture([{an:"1",norme:"A"},{an:"2",norme:"A"}])') is None
    assert "ne pas comparer aux années d'avant" in JS


@pytest.mark.skipif(NODE is None, reason="Node absent")
def test_dette_nette_la_plus_recente_publiee_par_la_societe():
    x = _node('feDerniere(e,"dette_nette_publiee")')
    d = json.loads((RACINE / "datasets/etats_financiers/ADI.json").read_text(encoding="utf-8"))["periodes"]
    dernier = max((p for p in d.values() if (p["donnees"].get("dette_nette_publiee") or {}).get("valeur_mdh") is not None),
                  key=lambda p: p["cloture"])
    assert x["cloture"] == dernier["cloture"]
    assert x["v"] == pytest.approx(dernier["donnees"]["dette_nette_publiee"]["valeur_mdh"])
