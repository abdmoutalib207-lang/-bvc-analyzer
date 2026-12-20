"""Outil de revue des fondamentaux (demande du 20/12/2026) : il mesure sans
rien modifier, et range chaque cause comme annoncé dans le rapport."""
import json
import os
import subprocess
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "tools"))

import revue_fondamentaux as R  # noqa: E402


def test_signes_de_la_formule():
    f = "+ dettes_a + tresorerie_passif - tresorerie_actif - credit_bail_plus_d_un_an — INCLUS : …"
    assert R.signes_formule(f) == {"dettes_a": 1, "tresorerie_passif": 1, "tresorerie_actif": -1,
                                   "credit_bail_plus_d_un_an": -1}


def test_credit_bail_retire_explique_l_ecart():
    # cas GAZ 2025 : 1 061,9 + 132,6 + 318,0 − 1 039,0 − 601,1 de location = −127,6 ; la société : 473,5
    calc = {"valeur_mdh": -127.6,
            "formule": "+ dettes + tresorerie_passif - tresorerie_actif - credit_bail_x - location_ifrs16_y — …",
            "composantes": {"credit_bail_x": {"valeur_mdh": 513.6}, "location_ifrs16_y": {"valeur_mdh": 87.5}}}
    e = R.expliquer_dette(calc, 473.5)
    assert e["location_retiree"] == 601.1 and e["cause"].startswith("crédit-bail")


def test_ecart_sans_location_reste_non_explique():
    e = R.expliquer_dette({"valeur_mdh": 1628.1, "formule": "+ dettes - tresorerie — …", "composantes": {}}, 1179.0)
    assert e["cause"] == "non expliqué automatiquement" and e["location_retiree"] is None


def test_concordance_a_un_pour_cent():
    assert R.expliquer_dette({"valeur_mdh": 17637.0, "formule": "+ a - b"}, 17610.0)["cause"] == "concordant"


def test_causes_des_cases_vides():
    assert R.cause_vide("sans objet pour une banque") == "sans objet"
    assert R.cause_vide("image sans texte : dépôt d'origine du semestre non lu") == "image ou texte illisible"
    assert R.cause_vide("nombre d'actions non imprimé dans le document") == "document absent ou chiffre non imprimé"
    assert R.cause_vide(None) == "autre"


def test_chaque_titre_de_data_json_a_sa_ligne():
    with open(os.path.join(RACINE, "data.json"), encoding="utf-8") as f:
        cotes = {x["symbol"] for x in json.load(f)["tickers"]}
    lignes = {s["ticker"] for s in R.mesurer()["societes"]}
    assert cotes <= lignes


def test_l_outil_ne_modifie_aucune_donnee(tmp_path):
    avant = subprocess.run(["git", "status", "--porcelain", "datasets", "data.json"], cwd=RACINE,
                           capture_output=True, text=True).stdout
    sortie = tmp_path / "revue.md"
    r = subprocess.run([sys.executable, "tools/revue_fondamentaux.py", "--sortie", str(sortie)],
                       cwd=RACINE, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert sortie.read_text(encoding="utf-8").startswith("# Revue des fondamentaux")
    apres = subprocess.run(["git", "status", "--porcelain", "datasets", "data.json"], cwd=RACINE,
                           capture_output=True, text=True).stdout
    assert avant == apres


def test_arbitrage_lu_aux_deux_endroits():
    ecart = {"resultat": "ecart", "ms_valeur": 1.0}
    assert R.a_un_arbitrage({"controle_ms": {**ecart, "arbitrage": "la pièce prime"}})
    assert R.a_un_arbitrage({"controle_ms": ecart, "arbitrage": "comptes sociaux retenus"})
    assert not R.a_un_arbitrage({"controle_ms": ecart})


def test_pas_encore_de_comptes_publies():
    """Décision du 20/12/2026 : LPH et NRJ, cotés en novembre 2026, restent vides avec ce motif."""
    assert R.pas_encore_de_comptes("2026-11-25", "2026-06-30")
    assert not R.pas_encore_de_comptes("2026-11-25", "2026-12-31")   # l'exercice 2026 relevé ailleurs : redevient « non »
    assert not R.pas_encore_de_comptes(None, "2026-06-30")
    s = {x["ticker"]: x for x in R.mesurer()["societes"]}
    for t in ("LPH", "NRJ"):
        if not s[t]["etats"]:
            assert s[t]["pas_encore_de_comptes"], t
    assert not s["CTM"]["pas_encore_de_comptes"]                        # titre ancien sans dossier : reste « non »
    assert not s["LBG"]["pas_encore_de_comptes"]                        # décision : comptes de Retail Holding à relever

