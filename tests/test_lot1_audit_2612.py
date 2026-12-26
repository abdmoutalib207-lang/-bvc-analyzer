"""Audit du 26/12/2026, lot 1 : libellés d'assureur, dette ancienne, liens, accueil."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
FICHE = (RACINE / "fiche_essentiel.js").read_text(encoding="utf-8")


def _node(corps):
    if not shutil.which("node"):
        pytest.skip("node absent")
    debut = FICHE.index("const feLibelle")
    fonctions = FICHE[debut:FICHE.index("/* La dette publiée", debut)]
    code = f"""const feSerie=(e,k,n)=>e.serie.slice(-n), feNom=e=>e.nom;
{fonctions}
{corps}"""
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _serie(ticker):
    e = json.loads((RACINE / f"datasets/etats_publies/{ticker}.json").read_text(encoding="utf-8"))
    v = e["vues"]["annuel"]
    return [{"an": p["cloture"][:4], "v": c.get("v"), "c": c.get("c")}
            for p, c in zip(v["periodes"], v["cellules"]["chiffre_affaires"])]


@pytest.mark.parametrize("ticker,nom,seul", [
    ("WAF", "Produits des activités d'assurance", True),
    ("SAF", "Chiffre d'affaires", True),
    ("ATL", "Primes émises", False),   # normes marocaines : la mesure n'a pas changé
])
def test_assureur_porte_le_libelle_de_la_piece(ticker, nom, seul):
    e = json.dumps({"nom": "Primes émises", "serie": _serie(ticker)}, ensure_ascii=False)
    a = _node(f"console.log(JSON.stringify(feActivite({e},3)))")
    assert a["nom"] == nom
    assert (len([x for x in a["serie"] if x["v"] is not None]) == 1) is seul
    assert (a["avant"] is not None) is seul


def test_dette_d_avant_le_dernier_exercice_pas_en_avant():
    assert "detteLue.cloture >= an ? detteLue : null" in FICHE
    assert "trop ancien pour dire sa dette d'aujourd'hui" in FICHE


def test_rangee_score_sans_cours_perime():
    assert "meta(r).conf>=2&&!meta(r).stale&&valeurBVC(r)!=null" in SRC


def test_lien_code_officiel_aller_retour_sur_tous_les_titres():
    """Chaque adresse porte le code officiel et rouvre le même titre."""
    if not shutil.which("node"):
        pytest.skip("node absent")
    m = re.search(r"const x=(rows\.find\(y=>tk\(y\)===c\)\|\|rows\.find\(y=>y\.symbol===c\));", SRC)
    assert m
    rows = [{"symbol": t["symbol"], "code_bvc": t.get("code_bvc")}
            for t in json.loads((RACINE / "data.json").read_text(encoding="utf-8"))["tickers"]]
    code = f"""const tk=r=>r&&(r.code_bvc||r.symbol)||"";const rows={json.dumps(rows)};
const ouvre=c=>{m.group(1)};
console.log(JSON.stringify({{faux:rows.filter(r=>(ouvre(tk(r))||{{}}).symbol!==r.symbol),
 sna:ouvre("SNA").symbol,sid:ouvre("SID").symbol,rien:ouvre("ZZZ")||null,
 ancien:(rows.find(y=>y.symbol==="SNA")||{{}}).symbol}}))"""
    r = json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=30).stdout)
    assert len(rows) >= 83 and r["faux"] == []
    assert (r["sna"], r["sid"], r["rien"]) == ("STK", "SNA", None)
    assert r["ancien"] == "SNA"   # contrôle négatif : l'ancienne lecture ouvrait Sonasid


def test_code_inconnu_dit_valeur_inconnue():
    assert "data-inconnue" in SRC and "Valeur inconnue" in SRC


@pytest.mark.parametrize("ticker,cle", [("OUL", "dette_nette_societe_seule"), ("BAL", "dette_nette_societe_seule"),
                                         ("SNP", "dette_nette_perimetre_nd")])
def test_dette_recente_sur_une_autre_base_est_lue_et_dite(ticker, cle):
    """Oulmès publiait 1 707,3 M DH au 30/06/2026 ; la fiche montrait 2019."""
    e = json.loads((RACINE / f"datasets/etats_publies/{ticker}.json").read_text(encoding="utf-8"))
    v = e["vues"]["semestriel"]
    assert v["periodes"][-1]["cloture"] == "2026-06-30" and v["cellules"][cle][-1]["v"] is not None
    assert f'["{cle}", ", ' in FICHE and "feDette(E, r.trimestre)" in FICHE


def test_dette_du_trimestre_passe_devant_celle_du_semestre():
    t = {"fin_periode": "2026-09-30", "sources": [{"url": "u", "pages": [1]}], "precisions": [],
         "soldes": [{"cle": "endettement_net", "unite": "MDH", "valeur": 3831.4, "source": 0}]}
    code = FICHE[FICHE.index("const FE_DETTES"):FICHE.index("const feDate")]
    code = "const feDerniere=(e,k)=>k==='dette_nette_publiee'?{v:2100,cloture:'2026-06-30'}:null;" + code
    code += f"const t={json.dumps(t)};console.log(JSON.stringify([feDette({{}},t).v,feDette({{}},null).v]))"
    if not shutil.which("node"):
        pytest.skip("node absent")
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=30)
    assert json.loads(r.stdout) == [3831.4, 2100], r.stderr
