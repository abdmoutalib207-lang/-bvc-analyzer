"""Indicateurs du métier : seulement des chiffres imprimés par les sociétés (24/12/2026)."""
import json
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
JEU = json.loads((RACINE / "datasets" / "indicateurs_metier.json").read_text(encoding="utf-8"))["titres"]
SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")


def _nombres(s):
    return re.sub(r"[^\d]", "", s or "")


def test_chaque_chiffre_a_sa_piece():
    n = 0
    for t, lignes in JEU.items():
        for e in lignes:
            n += 1
            assert e["url"].startswith("https://www.ammc.ma/") and e["url"].endswith(".pdf"), (t, e["cle"])
            assert isinstance(e["page"], int) and e["page"] > 0 and e["valeur_source"] and e["libelle_emetteur"]
            assert e["periode"] in ("2025", "S1 2026"), (t, e["periode"])
    assert n >= 130


def test_le_texte_affiche_est_le_chiffre_imprime():
    """Mise en forme seulement : les chiffres affichés sont ceux du document (arrondis au dixième de million)."""
    for t, lignes in JEU.items():
        for e in lignes:
            if e["unite"] not in ("%", "pb", "unites", "onces", "lits", "etablissements", "magasins", "tonnes", "EVP"):
                continue
            assert _nombres(e["texte"]).rstrip("0") == _nombres(e["valeur_source"]).rstrip("0"), (t, e["texte"], e["valeur_source"])


def test_un_seul_chiffre_par_libelle_et_par_periode():
    for t, lignes in JEU.items():
        cles = [(e["libelle"], e["periode"]) for e in lignes]
        assert len(cles) == len(set(cles)), t


def test_les_chiffres_ecartes_ne_reviennent_pas():
    """Zellidja : EBITDA de sa filiale. Dar Saada S1 2026 : préventes d'une entité non consolidée.
    Touissit : deux productions d'argent différentes dans le même rapport."""
    assert "ZLD" not in JEU and "SNP" not in JEU
    assert not [e for e in JEU["RDS"] if e["periode"] == "S1 2026" and e["cle"] != "gearing_ltv"]
    assert not [e for e in JEU["CMT"] if "argent" in e["libelle_emetteur"]]


def test_la_carte_est_dans_la_fiche_et_n_entre_pas_dans_le_score():
    assert "<IndicateursMetier " in SRC and "indicateurs_metier" not in (RACINE / "pipeline" / "score_bvc.py").read_text(encoding="utf-8")
    assert "indicateurs_metier" not in (RACINE / "update_data.py").read_text(encoding="utf-8")
