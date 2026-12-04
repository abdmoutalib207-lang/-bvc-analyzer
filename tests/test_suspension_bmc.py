#!/usr/bin/env python3
"""BMCI (BMC) — suspendue le 04/12/2026, « suite au dépôt d'un projet d'offre
publique », à la demande de l'AMMC (avis AV-2026-150).

Inscrite le jour même. Le 04/12 à 13h56, data.json publiait encore BMC
« suspendu : false » (cours du 03/12, 620 DH) : sans le registre, le moteur ne
peut pas savoir qu'un titre ne cote plus (cas MNG du 02/11).

Contrôle négatif : le 03/12, dernière séance cotée, rien ne joue.
Contrôle positif : à partir du 04/12, la suspension joue.
Aucun test ne touche le réseau ; les PDF ne sont pas commités
(datasets/pieces/BMC/index.json porte URL et sha256).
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

from bvc_config import OFFRES_PUBLIQUES, SUSPENSIONS, est_suspendu  # noqa: E402

VEILLE, EFFET = "2026-12-03", "2026-12-04"


@pytest.fixture(scope="module")
def moteur():
    spec = importlib.util.spec_from_file_location("ud_bmc", RACINE / "update_data.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules["ud_bmc"] = m
    spec.loader.exec_module(m)
    return m


def _bmc():
    assert "BMC" in SUSPENSIONS, "la suspension du 04/12/2026 (AV-2026-150) n'est pas inscrite"
    assert len(SUSPENSIONS["BMC"]) == 1
    return SUSPENSIONS["BMC"][0]


def _index():
    return {x["url"]: x for x in json.loads((RACINE / _bmc()["piece"]).read_text(encoding="utf-8"))["pieces"]}


# ── le registre ──────────────────────────────────────────────────────────

def test_la_date_et_le_motif_sont_ceux_de_l_avis():
    p = _bmc()
    assert p["depuis"] == EFFET and p.get("reprise") is None
    assert "projet d'offre publique" in p["motif"]
    assert "AV-2026-150" in p["source"] and p["url"].endswith("/avis/2026-12/av-2026-150_fr.pdf")
    assert [c["page"] for c in p["citations"]] == [1]
    assert "suspendue à partir du 04/12/2026" in p["citations"][0]["texte"]


def test_pas_de_reference_remise_a_neuf_ni_d_offre_inventee():
    """Ni l'avis ni le communiqué ne fixent un prix d'offre : 672,10 DH est le
    prix de la cession de blocs du 30/11, pas celui de l'offre (R11)."""
    p = _bmc()
    assert "reference_impliquee" not in p and "cours_de_reprise" not in p
    assert "BMC" not in OFFRES_PUBLIQUES, "aucune offre n'a de visa ni de période établis"


def test_les_pieces_sont_indexees_avec_leur_empreinte():
    p, ix = _bmc(), _index()
    for url, sha in ((p["url"], p["sha256"]), (p["communique_url"], p["communique_sha256"]),
                     (p["dernier_cours_url"], p["dernier_cours_sha256"])):
        assert re.fullmatch(r"[0-9a-f]{64}", sha)
        assert ix[url]["sha256"] == sha and ix[url]["commitable"] is False
        assert not (RACINE / p["piece"]).with_name(ix[url]["fichier"]).exists(), "PDF commité"


def test_le_dernier_cours_cote_est_celui_de_nos_chandelles():
    """Recoupé au bulletin de la cote n° 224 : p. 1 (o 605, c 620, h 620,
    l 605), p. 7 (55 titres)."""
    d = _bmc()["dernier_cours_cote"]
    assert d == {"date": VEILLE, "valeur": 620.0, "volume": 55}
    serie = json.loads((RACINE / "pipeline" / "candles" / "BMC.json").read_text(encoding="utf-8"))
    b = [x for x in serie if x["d"] == VEILLE]
    assert len(b) == 1 and (b[0]["o"], b[0]["h"], b[0]["l"], b[0]["c"], b[0]["v"]) == (605.0, 620.0, 605.0, 620.0, 55)
    assert "BMCI 605,00 620,00 620,00 605,00" in _bmc()["dernier_cours_citations"][0]["texte"]


# ── contrôle NÉGATIF : le 03/12, BMC cote ────────────────────────────────

def test_la_veille_rien_ne_joue(moteur, monkeypatch):
    assert est_suspendu("BMC", VEILLE) is None
    monkeypatch.setenv("BVC_DATE_ANALYSE", VEILLE)
    assert not moteur._suspendu_maintenant("BMC")
    serie = pd.DataFrame({"d": ["2026-12-01", "2026-12-02"], "c": [620.0, 620.0]})
    assert moteur.recalculer_variation("BMC", 605.0, 0.0, serie, VEILLE, VEILLE) == round((605 - 620) / 620 * 100, 2)


def test_la_veille_aucune_chandelle_n_est_purgee(tmp_path):
    from pipeline.seance import purger_suspensions
    serie = [{"d": d, "o": 620.0, "h": 620.0, "l": 620.0, "c": 620.0, "v": 10} for d in ("2026-12-02", VEILLE)]
    (tmp_path / "BMC.json").write_text(json.dumps(serie), encoding="utf-8")
    assert purger_suspensions(candles_dir=tmp_path, historique=tmp_path / "absent.json") == (0, 0)


# ── contrôle POSITIF : à partir du 04/12, BMC est suspendue ─────────────

def test_a_la_date_le_titre_est_suspendu(moteur, monkeypatch):
    assert est_suspendu("BMC", EFFET) is _bmc()
    assert est_suspendu("BMC", "2026-12-15") is _bmc(), "sans reprise inscrite, la suspension dure"
    monkeypatch.setenv("BVC_DATE_ANALYSE", EFFET)
    assert moteur._suspendu_maintenant("BMC")
    serie = pd.DataFrame({"d": ["2026-12-02", VEILLE], "c": [620.0, 620.0]})
    assert moteur.recalculer_variation("BMC", 620.0, 1.2, serie, EFFET, EFFET) == 0.0


def test_a_la_date_une_chandelle_fantome_est_purgee(tmp_path):
    from pipeline.seance import purger_suspensions
    serie = [{"d": d, "o": 620.0, "h": 620.0, "l": 620.0, "c": 620.0, "v": v} for d, v in ((VEILLE, 55), (EFFET, 0))]
    (tmp_path / "BMC.json").write_text(json.dumps(serie), encoding="utf-8")
    assert purger_suspensions(candles_dir=tmp_path, historique=tmp_path / "absent.json") == (1, 1)


def test_a_la_date_la_fiche_et_le_graphique_le_disent():
    from pipeline.fiche_comptes import a_savoir
    from pipeline.seance import suspensions_publiees
    f = [x for x in a_savoir("BMC", {}, EFFET) if x["nature"] == "suspension"]
    assert len(f) == 1 and f[0]["titre"] == "Cotation suspendue" and f[0]["sha256"] == _bmc()["sha256"]
    p = suspensions_publiees(SUSPENSIONS["BMC"], [VEILLE, EFFET], premiere="2013-01-02", jusqu_au=EFFET)
    assert len(p) == 1 and p[0]["seances"] == [EFFET]
    assert suspensions_publiees(SUSPENSIONS["BMC"], [VEILLE], jusqu_au=VEILLE) == []
