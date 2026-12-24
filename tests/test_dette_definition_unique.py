"""Dette nette : une seule définition dans la fiche (décision du 20/12/2026).

« Une seule dette nette partout, celle des ratios (crédit-bail et location
compris, moins trésorerie et titres de placement), avec le chiffre de la
société affiché à côté. » — Abd Moutalib.
"""
import copy
import glob
import json
import os
import re
import sys
from pathlib import Path

import pytest

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "tools"))

import dette_definition_unique as D  # noqa: E402

DOSSIERS = sorted(glob.glob(os.path.join(RACINE, "datasets/etats_financiers/*.json")))


def _dettes():
    for f in DOSSIERS:
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        for p, P in d["periodes"].items():
            dn = (P.get("donnees") or {}).get("dette_nette") or {}
            if dn.get("valeur_mdh") is not None and dn.get("formule"):
                yield d["ticker"], p, dn


def test_toute_dette_calculee_dit_ou_elle_en_est_de_la_definition_unique():
    """Une nouvelle période (prochaine publication) n'entre pas sans passer par l'outil."""
    sans = [f"{t} {p}" for t, p, dn in _dettes() if not dn.get("definition_unique")]
    assert not sans, f"lancer python3 tools/dette_definition_unique.py --ecrire : {sans[:5]}"


def test_definition_appliquee_ne_retire_plus_la_location():
    n = 0
    for t, p, dn in _dettes():
        if dn["definition_unique"]["etat"] != "appliquee":
            continue
        n += 1
        retires = [k for s, k in D._termes(dn["formule"]) if s == "-" and D.LOCATION.search(k)]
        assert not retires, f"{t} {p} retire encore {retires}"
        assert dn["valeur_mdh"] == pytest.approx(dn["valeur_avant_definition_unique"]
                                                 + dn["definition_unique"]["reintegre_mdh"], abs=1e-6)
        total = sum(c["valeur_mdh"] for c in dn["composantes_reintegrees"].values())
        assert total == pytest.approx(dn["definition_unique"]["reintegre_mdh"], abs=1e-6)
        assert not any(D.LOCATION_TEXTE.search(str(e)) for e in dn.get("composantes_exclues") or []), f"{t} {p}"
    assert n > 0


def test_definition_non_verifiee_le_dit_par_une_reserve():
    for t, p, dn in _dettes():
        if dn["definition_unique"]["etat"] == "non_verifiee":
            assert "définition unique" in (dn.get("reserve") or ""), f"{t} {p}"


@pytest.mark.parametrize("ticker,periode,societe", [
    ("GAZ", "FY2025", 473.513),   # AFG_RFA_2025.pdf p.133 « TRESORERIE NETTE 473 513 »
    ("GAZ", "FY2024", 215.519),   # AFG_RFA_2024.pdf p.132
    ("ARD", "FY2025", 2805.0),    # Aradei_Capital_RFA_2025.pdf p.5
])
def test_la_definition_unique_rejoint_le_chiffre_de_la_societe(ticker, periode, societe):
    with open(os.path.join(RACINE, f"datasets/etats_financiers/{ticker}.json"), encoding="utf-8") as fh:
        dn = json.load(fh)["periodes"][periode]["donnees"]["dette_nette"]
    assert dn["valeur_mdh"] == pytest.approx(societe, abs=max(2.0, abs(societe) * 0.01))


def test_l_outil_est_idempotent():
    dn = {"valeur_mdh": -127.6, "formule": "+ dettes - tresorerie_actif - credit_bail_x — INCLUS : …",
          "composantes": {"dettes": {"valeur_mdh": 500.0}, "tresorerie_actif": {"valeur_mdh": 1228.6},
                          "credit_bail_x": {"valeur_mdh": 601.0}},
          "composantes_exclues": ["dette crédit bail : retirée", "autres passifs"],
          "controle_ms": {"resultat": "ecart", "ms_valeur": 473.4, "arbitrage": "ancienne définition"}}
    assert D.traiter(dn) == "reintegree"
    assert dn["valeur_mdh"] == pytest.approx(473.4)
    assert dn["composantes_exclues"] == ["autres passifs"]
    assert dn["controle_ms"]["resultat"] == "concordant"
    assert dn["controle_ms"]["avant_definition_unique"]["resultat"] == "ecart"
    deja = copy.deepcopy(dn)
    assert D.traiter(dn) is None and dn == deja


def test_un_ecart_ms_qui_subsiste_n_est_pas_declare_concordant():
    dn = {"valeur_mdh": 10.0, "formule": "+ dettes - credit_bail_x",
          "composantes": {"dettes": {"valeur_mdh": 30.0}, "credit_bail_x": {"valeur_mdh": 20.0}},
          "controle_ms": {"resultat": "concordant", "ms_valeur": 10.0}}
    D.traiter(dn)
    assert dn["valeur_mdh"] == pytest.approx(30.0)
    assert dn["controle_ms"]["resultat"] == "non_verifie"
    assert re.search(r"comparaison à refaire", dn["controle_ms"]["note"])


# ── lot 14 (24/12/2026) : les titres de placement imprimés au bilan sont retranchés PARTOUT ─────────
_PLACEMENT = re.compile(r"titres? (?:et valeurs )?de placement|valeurs mobili[èe]res de placement", re.I)


def placements_non_retranches(doc: dict) -> list[str]:
    """Périodes « appliquee » ou « conforme » qui laissent un placement chiffré hors du calcul."""
    out = []
    for per, p in doc["periodes"].items():
        c = (p.get("donnees") or {}).get("dette_nette") or {}
        if (c.get("definition_unique") or {}).get("etat") not in ("appliquee", "conforme"):
            continue
        for x in c.get("composantes_exclues") or []:
            if _PLACEMENT.search(str(x)) and re.search(r"[1-9]", re.sub(r"\(.*?\)", "", str(x))):
                out.append(f"{per} : {x}")
    return out


@pytest.mark.parametrize("chemin", [Path(c) for c in DOSSIERS], ids=lambda c: c.stem)
def test_aucun_placement_chiffre_laisse_hors_de_la_dette_nette(chemin):
    assert placements_non_retranches(json.loads(chemin.read_text(encoding="utf-8"))) == []


def test_le_controle_des_placements_voit_une_exclusion():
    d = {"periodes": {"FY2025": {"donnees": {"dette_nette": {"definition_unique": {"etat": "conforme"},
         "composantes_exclues": ["Titres et valeurs de placement 125 104 584,03"]}}}}}
    assert placements_non_retranches(d)


def test_toutes_les_dettes_calculees_sont_verifiees():
    """Plus aucune dette nette publiée avec la mention « pas encore vérifiée »."""
    reste = [(c.stem, per) for c in map(Path, DOSSIERS)
             for per, p in json.loads(c.read_text(encoding="utf-8"))["periodes"].items()
             if (((p.get("donnees") or {}).get("dette_nette") or {}).get("definition_unique") or {}).get("etat") == "non_verifiee"]
    assert reste == []
