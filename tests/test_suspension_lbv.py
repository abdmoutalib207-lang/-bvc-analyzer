#!/usr/bin/env python3
"""Label'Vie (LBV) — suspension de cotation annoncée pour le 04/12/2026.

CE QUI EST ANNONCÉ
──────────────────
Avis de la Bourse AV-2026-147 du 27/11/2026 (prospectus VI/EM/035/2026) :
fusion-absorption de Label'Vie par Retail Holding, introduite sous le libellé
« LABEL VIE GROUPE » (ticker LBG). La cotation de Label'Vie est suspendue le
04/12/2026 ; elle est radiée de la cote le 15/12/2026, jour de la première
cotation de LBG. Pas de reprise.

⚠️ L'ENTRÉE EST INSCRITE AVANT SA DATE D'EFFET (01/12). Le registre ne doit
rien changer avant le 04/12 : LBV cote normalement les 01, 02 et 03/12, et la
séance du 03/12 est celle qui fixe le cours d'admission de LBG (clôture × 11/8).
Chaque contrôle est donc posé DEUX fois : la veille (rien ne joue) et le jour
même (la suspension joue).

Aucun test ne touche le réseau ; les PDF ne sont pas commités
(datasets/pieces/LBV/index.json porte URL et sha256).
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from bvc_config import SUSPENSIONS, est_suspendu  # noqa: E402

VEILLES = ("2026-12-01", "2026-12-02", "2026-12-03")
EFFET = "2026-12-04"


@pytest.fixture(scope="module")
def moteur():
    spec = importlib.util.spec_from_file_location("ud_lbv", RACINE / "update_data.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules["ud_lbv"] = m
    spec.loader.exec_module(m)
    return m


def _lbv():
    assert "LBV" in SUSPENSIONS, "la suspension du 04/12/2026 (AV-2026-147) n'est pas inscrite"
    assert len(SUSPENSIONS["LBV"]) == 1
    return SUSPENSIONS["LBV"][0]


# ── le registre ──────────────────────────────────────────────────────────

def test_la_date_est_celle_de_l_avis_et_il_n_y_a_pas_de_reprise():
    p = _lbv()
    assert p["depuis"] == EFFET
    assert p.get("reprise") is None, "Label'Vie est radiée le 15/12 : elle ne reprend pas"
    assert "AV-2026-147" in p["source"] and "VI/EM/035/2026" in p["source"]
    assert p["url"].endswith("/avis/2026-11/av-2026-147_fr.pdf")
    assert "reference_impliquee" not in p and "cours_de_reprise" not in p


def test_la_piece_est_indexee_avec_son_empreinte():
    p = _lbv()
    assert re.fullmatch(r"[0-9a-f]{64}", p["sha256"])
    index = json.loads((RACINE / p["piece"]).read_text(encoding="utf-8"))
    par_url = {x["url"]: x for x in index["pieces"]}
    assert p["url"] in par_url, "l'avis cité n'est pas dans l'index des pièces"
    assert par_url[p["url"]]["sha256"] == p["sha256"]
    assert par_url[p["prospectus_url"]]["sha256"] == p["prospectus_sha256"]
    # Les PDF de l'opération ne sont pas commités (modèle LPH) : l'index le dit.
    for u in (p["url"], p["prospectus_url"]):
        x = par_url[u]
        assert x["commitable"] is False
        assert not (RACINE / p["piece"]).with_name(x["fichier"]).exists(), f"PDF commité : {x['fichier']}"


def test_les_citations_sont_paginees():
    p = _lbv()
    assert [c["page"] for c in p["citations"]] == [2, 2]
    assert any("Suspension de la cotation des titres de Label'Vie" in c["texte"] for c in p["citations"])
    assert {c["page"] for c in p["prospectus_citations"]} == {1, 14}


# ── contrôle NÉGATIF : rien ne joue avant le 04/12 ───────────────────────

@pytest.mark.parametrize("jour", VEILLES)
def test_avant_la_date_le_titre_n_est_pas_suspendu(jour):
    assert est_suspendu("LBV", jour) is None, f"LBV cote le {jour}"


@pytest.mark.parametrize("jour", VEILLES)
def test_avant_la_date_le_moteur_ne_le_voit_pas(moteur, monkeypatch, jour):
    monkeypatch.setenv("BVC_DATE_ANALYSE", jour)
    assert not moteur._suspendu_maintenant("LBV")


def test_le_03_12_la_variation_se_calcule_normalement(moteur, monkeypatch):
    """La séance du 03/12 fixe le cours d'admission de LBG : sa variation ne
    doit pas être forcée à 0 par le garde-fou des titres suspendus."""
    monkeypatch.setenv("BVC_DATE_ANALYSE", "2026-12-03")
    serie = pd.DataFrame({"d": ["2026-12-01", "2026-12-02"], "c": [3700.0, 3650.0]})
    v = moteur.recalculer_variation("LBV", 3700.0, 0.0, serie, "2026-12-03", "2026-12-03")
    assert v == round((3700 - 3650) / 3650 * 100, 2)


def test_avant_la_date_aucune_periode_n_est_publiee_au_graphique():
    from pipeline.seance import suspensions_publiees
    cal = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"]
    assert suspensions_publiees(SUSPENSIONS["LBV"], cal, premiere="2013-01-02",
                                jusqu_au="2026-12-03") == []


def test_avant_la_date_les_chandelles_ne_sont_pas_purgees(tmp_path):
    """La purge des séances de suspension ne retire que ce qui tombe dans
    [depuis, reprise) : la bougie du 03/12 est la dernière séance réelle."""
    from pipeline.seance import purger_suspensions
    serie = [{"d": d, "o": 3700.0, "h": 3700.0, "l": 3700.0, "c": 3700.0, "v": 10}
             for d in ("2026-12-02", "2026-12-03")]
    (tmp_path / "LBV.json").write_text(json.dumps(serie), encoding="utf-8")
    assert purger_suspensions(candles_dir=tmp_path, historique=tmp_path / "absent.json") == (0, 0)
    assert len(json.loads((tmp_path / "LBV.json").read_text(encoding="utf-8"))) == 2


def test_avant_la_date_la_fiche_dit_annoncee():
    from pipeline.fiche_comptes import a_savoir
    f = [x for x in a_savoir("LBV", {}, "2026-12-03") if x["nature"] == "suspension"]
    assert len(f) == 1 and f[0]["date"] == EFFET
    assert f[0]["titre"] == "Suspension de cotation annoncée"
    assert f[0]["sha256"] == _lbv()["sha256"]


# ── contrôle POSITIF : la suspension joue le 04/12 ───────────────────────

@pytest.mark.parametrize("jour", (EFFET, "2026-12-11", "2026-12-14"))
def test_a_la_date_le_titre_est_suspendu(jour):
    assert est_suspendu("LBV", jour) is _lbv()


def test_a_la_date_le_moteur_le_voit(moteur, monkeypatch):
    monkeypatch.setenv("BVC_DATE_ANALYSE", EFFET)
    assert moteur._suspendu_maintenant("LBV")


def test_a_la_date_la_variation_est_nulle(moteur, monkeypatch):
    """La source rediffuse la clôture du 03/12 estampillée du 04 : pas de
    variation inventée sur un titre qui ne cote pas."""
    monkeypatch.setenv("BVC_DATE_ANALYSE", EFFET)
    serie = pd.DataFrame({"d": ["2026-12-02", "2026-12-03"], "c": [3650.0, 3700.0]})
    assert moteur.recalculer_variation("LBV", 3700.0, 1.37, serie, EFFET, EFFET) == 0.0


def test_a_la_date_la_seance_est_publiee_au_graphique():
    from pipeline.seance import suspensions_publiees
    cal = ["2026-12-03", "2026-12-04"]
    p = suspensions_publiees(SUSPENSIONS["LBV"], cal, premiere="2013-01-02", jusqu_au=EFFET)
    assert len(p) == 1 and p[0]["seances"] == [EFFET] and p[0]["reprise"] is None


def test_a_la_date_une_chandelle_fantome_est_purgee(tmp_path):
    from pipeline.seance import purger_suspensions
    serie = [{"d": d, "o": 3700.0, "h": 3700.0, "l": 3700.0, "c": 3700.0, "v": v}
             for d, v in (("2026-12-03", 10), (EFFET, 0))]
    (tmp_path / "LBV.json").write_text(json.dumps(serie), encoding="utf-8")
    assert purger_suspensions(candles_dir=tmp_path, historique=tmp_path / "absent.json") == (1, 1)
    assert [b["d"] for b in json.loads((tmp_path / "LBV.json").read_text(encoding="utf-8"))] == ["2026-12-03"]


def test_a_la_date_la_fiche_dit_suspendue():
    from pipeline.fiche_comptes import a_savoir
    f = [x for x in a_savoir("LBV", {}, EFFET) if x["nature"] == "suspension"]
    assert len(f) == 1 and f[0]["titre"] == "Cotation suspendue"
    # Les suspensions déjà en vigueur gardent leur intitulé.
    m = [x for x in a_savoir("MNG", {}, "2026-11-02") if x["nature"] == "suspension"]
    assert m and m[0]["titre"] == "Cotation suspendue"


# ── la dernière séance cotée (inscrite le 04/12/2026) ────────────────────

def test_le_dernier_cours_cote_est_la_veille_de_la_suspension():
    d = _lbv()["dernier_cours_cote"]
    assert d == {"date": "2026-12-03", "valeur": 3650.0, "volume": 1317}
    assert d["date"] < _lbv()["depuis"]
    assert est_suspendu("LBV", d["date"]) is None, "la dernière séance cotée n'est pas suspendue"


def test_le_dernier_cours_cote_est_celui_de_nos_chandelles():
    """Recoupé au bulletin de la cote n° 224 (p. 1 : o 3 631, c 3 650,
    h 3 690, l 3 630 ; p. 11 : 1 317 titres). Si nos chandelles changeaient,
    l'une des deux sources aurait tort : le test le dit."""
    serie = json.loads((RACINE / "pipeline" / "candles" / "LBV.json").read_text(encoding="utf-8"))
    b = [x for x in serie if x["d"] == "2026-12-03"]
    assert len(b) == 1
    assert (b[0]["o"], b[0]["h"], b[0]["l"], b[0]["c"], b[0]["v"]) == (3631.0, 3690.0, 3630.0, 3650.0, 1317)
    assert not [x["d"] for x in serie if x["d"] >= EFFET], "aucune bougie à partir de la suspension"


def test_le_bulletin_de_la_cote_est_indexe():
    p = _lbv()
    index = json.loads((RACINE / p["piece"]).read_text(encoding="utf-8"))
    par_url = {x["url"]: x for x in index["pieces"]}
    x = par_url[p["dernier_cours_url"]]
    assert x["sha256"] == p["dernier_cours_sha256"] and x["commitable"] is False
    assert [c["page"] for c in p["dernier_cours_citations"]] == [1]
    assert "LABEL VIE 3 631,00 3 650,00 3 690,00 3 630,00" in p["dernier_cours_citations"][0]["texte"]
