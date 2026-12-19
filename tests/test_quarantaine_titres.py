"""Quarantaine par titre — lot 1b-2 (19/12/2026).

On teste la décision (quels titres, quand bloquer), la lecture du rapport de
la garde, le journal, l'entrée du moteur et le branchement dans update_bvc.
L'expérience de bout en bout (moteur hors réseau, garde entière deux fois)
dure une dizaine de minutes : elle est décrite dans la PR, pas lancée ici.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "pipeline"))

import quarantaine_titres as q  # noqa: E402

UNIVERS = {"ADH", "STK", "CMT", "LPH", "IAM", "ATW", "CIH", "SNA", "S2M", "CASH"}


def _e(id_, texte):
    return {"id": id_, "texte": texte}


# ── titres nommés ───────────────────────────────────────────────────────────

def test_titres_nommes_en_mots_entiers():
    t = "AssertionError: ADH : écart 15 % ; STKX n'est pas un titre ; IAM, CIH] et 'S2M'"
    assert q.titres_nommes(t, UNIVERS) == {"ADH", "IAM", "CIH", "S2M"}


def test_un_mot_en_minuscules_ou_colle_n_est_pas_un_titre():
    assert q.titres_nommes("adh cash_flow CASHPLUS xADH", UNIVERS) == set()


# ── décision ────────────────────────────────────────────────────────────────

def test_un_titre_nomme_est_mis_en_quarantaine():
    d = q.decider([_e("tests/test_a.py::test_x", "ADH : bougie fausse")], UNIVERS)
    assert d == {"titres": {"ADH": ["tests/test_a.py::test_x"]}}


def test_les_tests_sont_regroupes_par_titre():
    d = q.decider([_e("tests/a.py::t1", "ADH"), _e("tests/b.py::t2", "ADH et CMT")], UNIVERS)
    assert d == {"titres": {"ADH": ["tests/a.py::t1", "tests/b.py::t2"], "CMT": ["tests/b.py::t2"]}}


def test_un_echec_qui_ne_nomme_aucun_titre_bloque():
    d = q.decider([_e("tests/a.py::t1", "ADH"), _e("tests/b.py::t2", "volume 246 335 927 DH")], UNIVERS)
    assert "bloque" in d and "ne nomme aucun titre" in d["bloque"]


@pytest.mark.parametrize("id_", list(q.TESTS_DE_MARCHE))
def test_un_controle_de_marche_bloque_toujours(id_):
    d = q.decider([_e(id_ + ("" if "::" in id_ else "::test_x"), "ADH")], UNIVERS)
    assert "bloque" in d and "marché" in d["bloque"]


def test_le_plafond_mesure_sur_les_incidents():
    """1-2 titres pour les contrôles « titre » observés, 6 et plus pour les
    pannes de source (06/11 : 64, 16/11 : 37, 09/12 : 6, 11/12 : 27)."""
    assert q.PLAFOND == 3
    trois = [_e("tests/a.py::t", "ADH STK CMT")]
    assert "titres" in q.decider(trois, UNIVERS)
    quatre = [_e("tests/a.py::t", "ADH STK CMT LPH")]
    assert "plafond 3" in q.decider(quatre, UNIVERS)["bloque"]
    six_masi1 = [_e("tests/a.py::t", "ADH CMT IAM ATW CIH SNA")]
    assert "bloque" in q.decider(six_masi1, UNIVERS)


def test_rapport_vide_bloque():
    assert "bloque" in q.decider([], UNIVERS)


# ── lecture du rapport JUnit ────────────────────────────────────────────────

def test_lecture_du_rapport_junit(tmp_path):
    x = tmp_path / "r.xml"
    x.write_text(
        '<?xml version="1.0"?><testsuites><testsuite>'
        '<testcase classname="tests.test_a" name="test_ok" file="tests/test_a.py"/>'
        '<testcase classname="tests.test_a" name="test_x[ADH]" file="tests/test_a.py">'
        '<failure message="AssertionError: ADH bougie">trace ADH</failure></testcase>'
        '<testcase classname="tests.test_b" name="test_y">'
        '<error message="boom">trace</error></testcase>'
        '</testsuite></testsuites>', encoding="utf-8")
    e = q.lire_junit(x)
    assert [x["id"] for x in e] == ["tests/test_a.py::test_x[ADH]", "tests/test_b.py::test_y"]
    assert "ADH bougie" in e[0]["texte"] and "trace ADH" in e[0]["texte"]


# ── journal ─────────────────────────────────────────────────────────────────

def test_journal_une_ligne_par_passage(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_RUN_NUMBER", "5100")
    j = tmp_path / "quarantaines.json"
    t = datetime(2026, 12, 21, 18, 5, tzinfo=timezone.utc)
    q.journaliser("2026-12-21", {"ADH": ["tests/a.py::t"]}, j, t)
    q.journaliser("2026-12-21", {"CMT": ["tests/b.py::u"]}, j, t)
    p = json.loads(j.read_text(encoding="utf-8"))["passages"]
    assert [x["titres"] for x in p] == [{"ADH": ["tests/a.py::t"]}, {"CMT": ["tests/b.py::u"]}]
    assert p[0] == {"seance": "2026-12-21", "horodatage": "2026-12-21T18:05:00+00:00",
                    "run": "5100", "titres": {"ADH": ["tests/a.py::t"]}}


def test_le_journal_publie_est_lisible():
    if not q.JOURNAL.exists():
        pytest.skip("aucune quarantaine posée à ce jour")
    j = json.loads(q.JOURNAL.read_text(encoding="utf-8"))
    for p in j["passages"]:
        assert 1 <= len(p["titres"]) <= q.PLAFOND
        assert all(p["titres"].values())


# ── entrée du moteur ────────────────────────────────────────────────────────

def test_le_moteur_lit_la_quarantaine():
    import update_data as u
    assert u.titres_en_quarantaine({}) == {}
    v = {"ADH": {"motif": "garde", "tests": ["tests/a.py::t"], "seance_refusee": "2026-12-21"}}
    assert u.titres_en_quarantaine({"BVC_QUARANTAINE": json.dumps(v)}) == v
    with pytest.raises((ValueError, json.JSONDecodeError)):
        u.titres_en_quarantaine({"BVC_QUARANTAINE": "ADH,CMT"})


def test_le_moteur_ecarte_la_cotation_et_marque_la_fiche():
    src = (RACINE / "update_data.py").read_text(encoding="utf-8")
    assert "_quarantaine = titres_en_quarantaine()" in src
    assert "live_prices.pop(_s, None)" in src
    assert '["quarantaine"] = _quarantaine[_t["symbol"]]' in src
    # l'écart des cotations vient APRÈS les cliquets, avant toute écriture
    assert (src.index("_cliquet_volume(live_prices)\n")
            < src.index("_quarantaine = titres_en_quarantaine()")
            < src.index("# 6. Écriture data.json"))


def test_les_titres_publies_en_quarantaine_sont_perimes_et_dates():
    """Garde-fou « visible » : un titre en quarantaine porte `stale` et la date
    réelle de son cours — le terminal affiche alors « ⚠ JJ/MM ». Seule
    exception : un passage antérieur du MÊME jour l'avait déjà publié (cours
    de la séance accepté par la garde) ; il n'est alors pas périmé, et
    `_meta.quarantaine` le dit (relecture du 19/12)."""
    d = json.loads((RACINE / "data.json").read_text(encoding="utf-8"))
    for t in d["tickers"]:
        m = t.get("_meta") or {}
        if m.get("quarantaine"):
            assert m.get("prix_asof"), t["symbol"]
            assert m.get("stale") is True or m["prix_asof"] == m["quarantaine"]["seance_refusee"], t["symbol"]


# ── branchement dans update_bvc ─────────────────────────────────────────────

def test_la_garde_du_workflow_passe_par_la_quarantaine():
    import yaml
    wf = yaml.safe_load((RACINE / ".github" / "workflows" / "update_bvc.yml").read_text(encoding="utf-8"))
    pas = {e["name"]: e for e in wf["jobs"]["update-bvc-data"]["steps"]}
    garde = pas["Contrôles bloquants sur le fichier généré"]["run"]
    assert "python pipeline/quarantaine_titres.py" in garde
    assert "python -m pytest --tb=short -q -m \"not registre_exterieur\"\n" not in garde
    assert '"-m", "not registre_exterieur"' in (RACINE / "pipeline" / "quarantaine_titres.py").read_text()
    commit = pas["Commit data.json si modifié"]["run"]
    assert "pipeline/quarantaines.json" in commit
    alerte = pas["Alerte quarantaine"]
    assert "steps.garde.outputs.quarantaine" in alerte["if"] and "exit 1" in alerte["run"]


# ── état du service : la quarantaine ne reste jamais cachée ─────────────────

def test_etat_service_compte_les_quarantaines(tmp_path):
    import etat_service as es
    (tmp_path / "pipeline").mkdir()
    (tmp_path / "pipeline" / "quarantaines.json").write_text(json.dumps({"passages": [
        {"seance": "2026-12-21", "titres": {"ADH": ["t"]}},
        {"seance": "2026-12-21", "titres": {"ADH": ["t"], "CMT": ["u"]}},
        {"seance": "2026-11-02", "titres": {"STK": ["v"]}},          # hors fenêtre
    ]}), encoding="utf-8")
    r = es.quarantaines(tmp_path, [{"seance": "2026-12-18"}, {"seance": "2026-12-21"}])
    assert r["par_seance"] == {"2026-12-21": ["ADH", "CMT"]}
    assert r["resume"] == {"passages": 2, "seances": 1, "titres": {"ADH": 2, "CMT": 1}}
    assert es.quarantaines(tmp_path / "absent", [{"seance": "2026-12-21"}])["resume"]["passages"] == 0


def test_etat_service_publie_le_bloc():
    src = (RACINE / "pipeline" / "etat_service.py").read_text(encoding="utf-8")
    assert '"quarantaines": {' in src and "DEFINITION_QUARANTAINES" in src
    assert 'v["titres_en_quarantaine"]' in src


# ── relecture du 19/12 ──────────────────────────────────────────────────────

def test_identifiant_d_un_test_de_classe(tmp_path):
    """pytest n'écrit pas `file` : l'identifiant se déduit de `classname`."""
    x = tmp_path / "r.xml"
    x.write_text('<testsuites><testsuite>'
                 '<testcase classname="tests.test_seance_fantome.TestA" name="test_b">'
                 '<failure message="ADH">t</failure></testcase></testsuite></testsuites>',
                 encoding="utf-8")
    e = q.lire_junit(x)
    assert e[0]["id"] == "tests/test_seance_fantome.py::TestA::test_b"
    assert "marché" in q.decider(e, UNIVERS)["bloque"]


@pytest.mark.parametrize("texte", ["ADH, STK et 30 autres", "Left contains 12 more items: ADH"])
def test_une_liste_tronquee_compte_pour_le_plafond(texte):
    assert "bloque" in q.decider([_e("tests/a.py::t", texte)], UNIVERS)


def test_le_moteur_relance_part_de_l_etat_publie():
    """Relancé sur le data.json refusé, le moteur reprenait le prix contesté
    par son repli `data_json_precedent`. Tout ce qu'il écrit est remis."""
    for f in ("data.json", "pipeline/candles", "pipeline/historical_data.json",
              "pipeline/marche_history.json", "snapshot_cloture.json"):
        assert f in q.ECRITS_PAR_LE_MOTEUR
    assert "news.json" not in q.ECRITS_PAR_LE_MOTEUR, "écrit AVANT le moteur"
    src = (RACINE / "pipeline" / "quarantaine_titres.py").read_text(encoding="utf-8")
    assert src.index("sans_etat_publie(list(titres))") < src.index("remis = remettre_a_l_etat_publie()") \
        < src.index("if _moteur(quarantaine) != 0")


def test_un_titre_sans_etat_publie_ne_peut_pas_etre_mis_en_quarantaine():
    assert q.sans_etat_publie(["ADH", "ZZZZ"]) == ["ZZZZ"]
