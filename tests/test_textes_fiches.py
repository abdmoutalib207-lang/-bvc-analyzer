"""Les 83 fiches ne disent « absent » que d'un chiffre absent (28/12/2026).

Trente-sept fiches expliquaient un ROE vide par « Terme manquant dans les
comptes relevés », dont trente et une à tort : fonds propres négatifs, entrée en
bourse récente, exercice décalé, ou ratio jamais tiré de chiffres pourtant
relevés plus bas. Cinq écrivaient « Dernier semestre : non relevé » à côté de
« dernier semestre relevé ✓ ». Sept portaient « Publication à lire » (voir aussi
tests/test_fondamentaux_frais.py). Dari Couspate mêlait deux jeux de comptes.

Les règles sont rejouées ici sur chaque titre, à partir des registres : aucun
test n'attend une valeur du jour, un nouveau relevé ne les fait pas rougir.
"""
from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from pipeline import depots_ammc, fiche_comptes as F, fondamentaux_frais as ff  # noqa: E402
from pipeline.comptes_releves import derniere_cloture  # noqa: E402

JS = (RACINE / "fiche_essentiel.js").read_text(encoding="utf-8")
SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
NODE = shutil.which("node")
sans_node = pytest.mark.skipif(NODE is None, reason="Node absent")
RATIOS = ("roe_2025", "roe_12m", "marge_nette_s1_2026")


def _titres():
    """Les titres publiés, avec les blocs de fiche recalculés par le code relu ici."""
    titres = copy.deepcopy(json.loads((RACINE / "data.json").read_text(encoding="utf-8"))["tickers"])
    F.annexer_fiche(titres, jour="2026-12-28")
    return titres


def _etats(sym):
    f = RACINE / "datasets" / "etats_publies" / f"{sym}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def _node(expression, donnees):
    """Exécute `expression` avec D = donnees. Le formateur est celui du terminal."""
    formats = SRC[SRC.index("const efA=v=>"):SRC.index("/* Dans le tableau, le nombre d'actions")]
    prog = (f"const React={{createElement(){{}}}};const perNSr=()=>false;{formats}{JS}\n"
            f"const D=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify({expression}));")
    r = subprocess.run([NODE, "-e", prog], input=json.dumps(donnees), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _valeur(e, vue, cloture, cles):
    v = (e or {}).get("vues", {}).get(vue) or {"periodes": [], "cellules": {}}
    for i, p in enumerate(v["periodes"]):
        if p["cloture"] == cloture:
            for k in cles:
                c = (v["cellules"].get(k) or [])
                if i < len(c) and (c[i] or {}).get("v") is not None:
                    return c[i]["v"]
    return None


BENEFICE, FONDS = ("resultat_net_part_groupe", "resultat_net_ensemble"), ("capitaux_propres_part_groupe",)


def _termes(e, cle):
    """Les chiffres dont le ratio a besoin, lus dans les états publiés."""
    an, sem = (e["vues"][v]["periodes"][-1]["cloture"] for v in ("annuel", "semestriel"))
    avant = f"{int(sem[:4]) - 1}{sem[4:]}"
    if cle == "roe_2025":
        return [_valeur(e, "annuel", an, BENEFICE), _valeur(e, "annuel", an, FONDS)]
    if cle == "roe_12m":
        return [_valeur(e, "annuel", an, BENEFICE), _valeur(e, "semestriel", sem, BENEFICE),
                _valeur(e, "semestriel", avant, BENEFICE), _valeur(e, "semestriel", sem, FONDS)]
    return [_valeur(e, "semestriel", sem, BENEFICE), _valeur(e, "semestriel", sem, ("chiffre_affaires",))]


@sans_node
def test_un_chiffre_releve_n_est_jamais_dit_absent():
    cas = [(t, _etats(t["symbol"]), cle) for t in _titres() for cle in RATIOS
           if not (t.get("ratios_publies") or {}).get(cle)]
    textes = _node("D.map(x=>feSansRatio(x.cle,x.r,x.E))", [{"r": t, "E": e, "cle": c} for t, e, c in cas])
    assert cas and len(textes) == len(cas)
    for (t, e, cle), x in zip(cas, textes):
        assert x and "undefined" not in x and "NaN" not in x and "null" not in x, (t["symbol"], cle, x)
        if e is None or t["_meta"].get("comptes_absents"):
            assert "relevé" not in x, (t["symbol"], cle, x)
            continue
        complets = all(v is not None for v in _termes(e, cle))
        dit_absent = bool(re.search(r"absent|manquant|non relevé", x, re.I))
        assert not (complets and dit_absent), (t["symbol"], cle, x)
        if "sont relevés" in x:
            assert complets, (t["symbol"], cle, x)


@sans_node
def test_la_raison_est_la_vraie():
    """Un cas par raison, sur des comptes fixes : ils ne bougent pas avec le jour."""
    def e(an, sem, rn, fp, rns=(1, 1), fps=10, motif="Non relevé : la page manque."):
        c = lambda v: {"v": v} if v is not None else {"n": 0}  # noqa: E731
        avant = f"{int(sem[:4]) - 1}{sem[4:]}"
        return {"ticker": "X", "textes": [motif], "lignes": [], "vues": {
            "annuel": {"periodes": [{"cloture": an}], "cellules": {
                "resultat_net_part_groupe": [c(rn)], "capitaux_propres_part_groupe": [c(fp)]}},
            "semestriel": {"periodes": [{"cloture": avant}, {"cloture": sem}], "cellules": {
                "resultat_net_part_groupe": [c(rns[0]), c(rns[1])], "capitaux_propres_part_groupe": [c(None), c(fps)],
                "chiffre_affaires": [c(100), c(None)]}}}}
    sain = e("2025-12-31", "2026-06-30", 5, 50)
    intro = "introduite en bourse le 16/11/2026, après le dernier bilan relevé (30/06/2026) : …"
    fusion = {"etiquette": "avant fusion — Sanlam Maroc seule, sans Allianz Maroc"}
    cas = [("roe_2025", {}, e("2025-12-31", "2026-06-30", 0.476, -340.9), "Fonds propres négatifs (−340,9 millions de DH au 31/12/2025)"),
           ("roe_2025", {}, e("2026-03-31", "2025-09-30", -25.6, 167.1), "Exercice décalé"),
           ("roe_2025", {}, e("2026-03-31", "2025-09-30", -25.6, 167.1), "perte de 25,6 millions de DH"),
           ("roe_2025", {"_meta": {"pb_motif": intro}}, sain, "Entrée en bourse le 16/11/2026"),
           ("roe_2025", {"ratios_publies": {"roe_2025_avant_fusion": fusion}}, sain, "Sanlam Maroc seule, sans Allianz Maroc"),
           ("roe_2025", {"_meta": {"comptes_absents": {"dernier_depot": "2022-04-29"}}}, None, "dernier dépôt le 29/04/2022"),
           ("roe_2025", {}, None, "la raison se lira avec eux"),
           ("roe_12m", {}, sain, "n'en est pas encore tiré"),
           ("roe_12m", {}, e("2025-12-31", "2026-06-30", 5, 50, fps=None), "fonds propres au 30/06/2026.\nNon relevé : la page manque."),
           ("marge_nette_s1_2026", {}, sain, "chiffre d'affaires au 30/06/2026")]
    textes = _node("D.map(x=>feSansRatio(x.cle,x.r,x.E))", [{"cle": c, "r": r, "E": x} for c, r, x, _ in cas])
    for (c, _, _, attendu), t in zip(cas, textes):
        assert attendu in t, (c, attendu, t)


@sans_node
def test_le_dernier_semestre_ne_se_contredit_pas():
    """« Non relevé » et « dernier semestre relevé ✓ » ne cohabitent plus."""
    titres = _titres()
    dits = _node("D.map(x=>feSemestre(x.r,x.E))", [{"r": t, "E": _etats(t["symbol"])} for t in titres])
    for t, d in zip(titres, dits):
        c = t["comptes_s1"]
        if c["etat"] == "releve":
            assert d is None, t["symbol"]
            continue
        garantie = any(g["ok"] and g["critere"].startswith("Dernier semestre relevé") for g in t["_meta"].get("garanties") or [])
        assert bool(d) or not garantie, t["symbol"]
    assert 'ailleurs?ailleurs.court:"non relevé"' in SRC and "ailleurs={semestre}" in SRC


def test_aucun_texte_ne_dit_non_releves_des_comptes_releves():
    for t in _titres():
        s = t["symbol"]
        if (derniere_cloture(s) or "") < t["comptes_s1"]["fin_periode"]:
            continue
        textes = [t["comptes_s1"].get("motif") or "", *((t["comptes_s1"].get("ratios_ns") or {}).values())]
        for x in textes:
            assert not re.search(r"(ne sont|n'est|sont) pas encore relevé", x), (s, x)


def test_la_date_de_label_vie_groupe_vient_du_releve():
    ns = F.ratios_ns_conversion("LBG", "2026-12-28")
    if ns is None:                      # comptes d'après l'échange relevés : la raison ne tient plus
        return
    assert F._date_fr(derniere_cloture("LBG")) in ns["pe"] and "datent d'avant cet échange" in ns["pb"]


def test_aucune_publication_deja_relevee_n_est_a_lire():
    titres = _titres()
    a_lire = ff.par_ticker(titres, [], depots_ammc.depots_par_ticker(depots_ammc.charger()))
    for s, d in a_lire.items():
        assert not ff.deja_releve(d, derniere_cloture(s)), s
        p = ff.periode_du_titre(d["titre"])
        assert not p or p > (derniere_cloture(s) or "") or "rectif" in d["titre"].lower(), (s, d["titre"])


@sans_node
def test_deux_jeux_de_comptes_sont_nommes():
    """Une barre et un ratio qui ne partent pas du même bénéfice disent chacun le leur."""
    titres = [t for t in _titres() if (t.get("ratios_publies") or {}).get("roe_2025") and _etats(t["symbol"])]
    vus = _node("D.map(x=>fePerimetres(x.r,x.E))", [{"r": t, "E": _etats(t["symbol"])} for t in titres])
    for t, deux in zip(titres, vus):
        # même exercice des deux côtés : un exercice plus récent dans les barres n'est pas un écart
        barre = _valeur(_etats(t["symbol"]), "annuel", t["ratios_publies"]["roe_2025"]["date"], BENEFICE)
        num = re.match(r"\s*([−\-\d.,]+)", t["ratios_publies"]["roe_2025"]["formule"])[1]
        num = float(num.replace("−", "-").replace(",", "."))
        ecart = barre is not None and abs(barre - num) > max(1.0, 0.01 * abs(num))
        assert deux or not ecart, (t["symbol"], barre, num)
    if _etats("DAR")["perimetre"] != "social":
        return
    dar = _node("[fePerimetres(D[0].r,D[0].E)]", [{"r": next(t for t in _titres() if t["symbol"] == "DAR"), "E": _etats("DAR")}])
    assert dar == [{"etats": "social", "ratios": "consolidé"}]
    assert JS.count("${cons}") >= 4 and JS.count("soc") >= 2
