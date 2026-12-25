"""Fiche « l'essentiel groupé » (25/12/2026), essai sur Alliances seule.

Demande d'Abd Moutalib : une présentation mieux organisée, sans copier un
autre site. Ces tests gardent trois choses : l'essai ne touche qu'Alliances,
chaque chiffre publié est écrit une fois dans l'essentiel, et rien n'y est
calculé qui ne vienne des fichiers publiés.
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


def _node(expression):
    script = f"""const React={{createElement(){{}}}};{JS}
const e=JSON.parse(require('fs').readFileSync({json.dumps(str(RACINE / "datasets/etats_publies/ADI.json"))},'utf8'));
console.log(JSON.stringify({expression}));"""
    r = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _releve(periode, cle):
    d = json.loads((RACINE / "datasets/etats_financiers/ADI.json").read_text(encoding="utf-8"))
    return d["periodes"][periode]["donnees"][cle]


def test_l_essai_ne_touche_qu_alliances():
    assert re.search(r'const FICHE_PILOTE = \["ADI"\];', JS)
    assert "const pilote=FICHE_PILOTE.includes(sym);" in SRC


def test_charge_avant_le_bloc_compile():
    assert SRC.index('<script src="fiche_essentiel.js"></script>') < SRC.index('<script type="text/babel">')


def test_chaque_chiffre_une_seule_fois():
    lignes = re.findall(r'\bL\("(\w+)"', JS) + re.findall(r'FeLigne, \{ cle: "(\w+)"', JS)
    assert sorted(lignes) == ["cap", "dette", "div", "pb", "pe", "pe12", "roe"]
    assert JS.count("exactBVC(vBVC)") == 1 and JS.count("${px(price)} DH`)") == 1


def test_la_fiche_classique_garde_ses_cartes():
    for bloc in ("<ScoreBVC s={r.score_bvc}", "<TroisChiffres ", "<EnTeteEssentiel ", "<SourcesRatios r={r}/>"):
        assert bloc in SRC, bloc


def test_le_grand_graphique_reste_en_haut():
    # « Je préfère que tu garde l'ancien graphique en haut » (25/12/2026).
    assert "graphique={tel?graphique:null}" in SRC and "{!(pilote&&tel)&&graphique}" in SRC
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
