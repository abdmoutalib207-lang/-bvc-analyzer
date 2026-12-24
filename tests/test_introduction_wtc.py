"""WATEC (WTC), admise le 24/12/2026 — inscrite la veille (accord permanent R2 du 26/11).

Première introduction inscrite AVANT sa première cotation (procédure :
docs/PROCEDURE_CHANGEMENT_DE_CODE.md, étape 1). Ce qui est vérifié, chaque fois
avec le cas qui doit rester refusé :
1. l'identité vient de la pièce et se recoupe par le calcul ;
2. le titre n'entre dans l'univers que le jour de son admission ;
3. le plafond vaut ±20 % pendant les cinq premières séances, ±10 % ensuite ;
4. la variation du premier jour se calcule sur le prix d'introduction.
"""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

import bvc_config as C  # noqa: E402
from test_introduction_nrj import _cle_isin_valide  # noqa: E402


def test_identite_inscrite_sur_piece():
    assert C.ISIN_MAP["WTC"] == "MA0000012924" and _cle_isin_valide("MA0000012924")
    assert not _cle_isin_valide("MA0000012923"), "contrôle négatif de la clé"
    assert list(C.ISIN_MAP.values()).count("MA0000012924") == 1
    assert [k for k, v in C.IDB_TICKER_MAP.items() if v == "WTC"] == ["WTC"]
    assert C.COMPANY_NAMES["WTC"] == "Watec"
    assert C.COMPANY_SECTORS["WTC"] == C.COMPANY_SECTORS["STR"] == "Industrie"
    e = C.INTRODUCTIONS["WTC"]
    assert (e["date"], e["prix"], e["actions"]) == ("2026-12-24", 255.0, 5_632_040)
    # nouvelles + cédées, au prix d'offre = montant de l'opération (note, p. 17)
    assert (1_132_040 + 1_937_362) * 255 == 782_697_510
    # actions avant + nouvelles = actions après ; flottant 54,50 % (note, p. 43)
    assert 4_500_000 + 1_132_040 == e["actions"]
    assert round(3_069_402 / e["actions"] * 100, 2) == 54.50
    index = json.loads((RACINE / e["piece"]).read_text(encoding="utf-8"))
    assert {p["fichier"] for p in index["pieces"]} == {
        "av-2026-153_fr.pdf", "watec-s.a_ipo_no_036_2026.pdf"}
    assert all(len(p["sha256"]) == 64 and p["est_pdf"] and p["commitable"] is False
               for p in index["pieces"])


def test_entre_dans_l_univers_le_jour_de_l_admission():
    veille, jour = C.univers_au("2026-12-23"), C.univers_au("2026-12-24")
    assert "WTC" not in veille
    assert jour == veille + ["WTC"], "rien d'autre ne change"
    # contrôle négatif : LBG, admise par conversion, n'est pas ajoutée deux fois
    assert jour.count("LBG") == 1 and "LBV" not in jour
    assert "LBG" not in C.univers_au("2026-12-14")
    assert "WTC" not in C._TICKERS_ALL_ECRITS


def test_absence_admise_seulement_avant_la_premiere_cotation(monkeypatch):
    """Le passage de 8h du 24/12 : aucune source ne cote encore Watec."""
    jour = "2026-12-24"
    sans = set(C.univers_au(jour)) - {"WTC"}
    if not (RACINE / "pipeline" / "candles" / "WTC.json").exists():
        assert C.titres_attendus(sans, jour) == sans
        assert "WTC" in C.titres_attendus(sans, "2026-12-29"), "cinq jours, pas un de plus"
    # publiée : attendue. Tout autre titre manquant reste une erreur (R1).
    assert "WTC" in C.titres_attendus(sans | {"WTC"}, jour)
    assert "ADH" in C.titres_attendus(sans - {"ADH"}, jour)
    # NRJ, cotée depuis novembre : son absence n'est jamais admise
    assert "NRJ" in C.titres_attendus(sans - {"NRJ"}, jour)
    # une chandelle existe : l'absence n'est plus admise, même le premier jour
    monkeypatch.setitem(C.INTRODUCTIONS, "ADH", {"date": jour})
    assert "ADH" in C.titres_attendus(sans - {"ADH"}, jour)


def test_plafond_selon_le_rang_de_seance():
    # 24, 25, 28, 29, 30/12 : cinq séances (le 25/12 est ouvré au Maroc)
    attendu = {"2026-12-23": 10.0, "2026-12-24": 20.0, "2026-12-25": 20.0,
               "2026-12-28": 20.0, "2026-12-30": 20.0, "2026-12-31": 10.0}
    assert {d: C.plafond_variation_pct("WTC", d) for d in attendu} == attendu


def test_reference_du_premier_jour():
    import update_data as ud
    assert ud.reference_d_admission("WTC", "2026-12-24") == 255.0
    assert ud.reference_d_admission("WTC", "2026-12-28") is None, "seulement le premier jour"
