"""Vue unique des événements de cote et répétition du jour J — lot 1c (19/12/2026).

La répétition complète (copie du dépôt, moteur hors réseau, suite entière)
dure un quart d'heure : elle n'est PAS lancée ici. On teste ce qui la
compose — la lecture des registres, la remise à la veille, la lecture des
échecs — et la procédure écrite.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "tools"))

import bvc_config as c  # noqa: E402
import repetition_evenement as rep  # noqa: E402


# ── evenements_cote() ───────────────────────────────────────────────────────

def test_chaque_registre_est_lu():
    ev = c.evenements_cote()
    registres = {e["registre"] for e in ev}
    assert registres == {"INTRODUCTIONS", "CONVERSIONS", "VALEURS_RADIEES", "SUSPENSIONS", "SPLITS"}
    assert ev == sorted(ev, key=lambda e: (e["date"], e["ticker"], e["nature"]))


def test_chaque_entree_de_registre_a_son_evenement():
    ev = c.evenements_cote()
    cles = {(e["ticker"], e["date"], e["registre"]) for e in ev}
    for tk, e in c.INTRODUCTIONS.items():
        assert (tk, e["date"], "INTRODUCTIONS") in cles
    for a, e in c.CONVERSIONS.items():
        assert (a, e["date"], "CONVERSIONS") in cles and (e["vers"], e["date"], "CONVERSIONS") in cles
    for tk, lst in c.SPLITS.items():
        for e in lst:
            assert (tk, e["date"], "SPLITS") in cles


def test_le_15_12_est_la_bascule_lbv_lbg():
    ev = c.evenements_cote("2026-12-15", "2026-12-15")
    natures = {(e["ticker"], e["nature"]) for e in ev}
    assert natures == {("LBV", "conversion_radiation"), ("LBG", "conversion_admission"),
                       ("LBG", "introduction")}


def test_toute_conversion_admise_a_son_introduction():
    """La nouvelle valeur d'une conversion a un prix d'admission sur pièce :
    sans lui, la variation de sa première séance n'a pas de référence (R9)."""
    for e in c.CONVERSIONS.values():
        i = c.INTRODUCTIONS.get(e["vers"])
        assert i and i["date"] == e["date"] and i.get("prix"), e["vers"]


def test_bornes_de_dates():
    assert all(e["date"] >= "2026-12-01" for e in c.evenements_cote("2026-12-01"))
    assert all(e["date"] <= "2026-01-01" for e in c.evenements_cote(None, "2026-01-01"))


# ── tools/repetition_evenement.py, ses pièces ───────────────────────────────

def test_la_repetition_lit_la_vue_unique():
    ev = rep.evenements("2026-12-15")
    assert ev["admis"] == {"LBG": 5019.0}
    assert ev["radies"] == ["LBV"]
    assert ev["conversions"] == {"LBV": "LBG"}
    assert rep.evenements("2026-12-21")["admis"] == {}


def _depot_minimal(d: Path):
    (d / "pipeline" / "candles").mkdir(parents=True)
    (d / "pipeline" / "candles" / "AAA.json").write_text(json.dumps(
        [{"d": "2026-12-11"}, {"d": "2026-12-14"}, {"d": "2026-12-15"}, {"d": "2026-12-16"}]))
    (d / "pipeline" / "candles" / "NEW.json").write_text(json.dumps([{"d": "2026-12-15"}]))
    (d / "pipeline" / "historical_data.json").write_text(json.dumps(
        {"AAA": {"candles": [{"d": "2026-12-14"}, {"d": "2026-12-15"}]}, "NEW": {"candles": []}}))
    (d / "pipeline" / "masi_history.json").write_text(json.dumps(
        {"seances": {"2026-12-14": 1.0, "2026-12-15": 2.0}}))
    (d / "pipeline" / "marche_history.json").write_text(json.dumps(
        {"seances": {"2026-12-14": {"volume_mad": 1}, "2026-12-15": {"volume_mad": 2}}}))
    (d / "data.json").write_text(json.dumps({"tickers": [{"symbol": "AAA"}, {"symbol": "NEW"}]}))


def test_ramener_a_la_veille(tmp_path):
    _depot_minimal(tmp_path)
    r = rep.ramener_avant(tmp_path, "2026-12-15", ["NEW"])
    assert r == {"bougies": 2, "titres": ["NEW"]}
    lire = lambda p: json.loads((tmp_path / p).read_text())  # noqa: E731
    assert [b["d"] for b in lire("pipeline/candles/AAA.json")] == ["2026-12-11", "2026-12-14"]
    assert not (tmp_path / "pipeline" / "candles" / "NEW.json").exists()
    assert lire("pipeline/historical_data.json") == {"AAA": {"candles": [{"d": "2026-12-14"}]}}
    assert lire("pipeline/masi_history.json") == {"seances": {"2026-12-14": 1.0}}
    assert lire("pipeline/marche_history.json") == {"seances": {"2026-12-14": {"volume_mad": 1}}}
    assert lire("data.json") == {"tickers": [{"symbol": "AAA"}]}


def test_lecture_des_echecs():
    sortie = ("tests/test_a.py ....F\n"
              "FAILED tests/test_univers.py::test_x - AssertionError: 82 == 81\n"
              "ERROR tests/test_b.py::test_y\n"
              "FAILED tests/test_univers.py::test_x - AssertionError: 82 == 81\n")
    assert rep.echecs_pytest(sortie) == ["tests/test_b.py::test_y", "tests/test_univers.py::test_x"]


def test_le_pilote_sert_les_admis_et_retire_les_radies():
    p = rep.PILOTE
    assert "BVC_DATE_ANALYSE" not in p, "la date passe par l'environnement du sous-processus"
    assert "if s in RADIES or s in ADMIS" in p and "for tk, prix in ADMIS.items()" in p
    assert "socket.socket.connect = _refus" in p, "la répétition ne touche jamais le réseau"
    assert "push=False" in p


def test_le_pilote_passe_par_le_chemin_reel_de_cdg():
    """Les chandelles ne s'écrivent que depuis CDG ou BMCE (`session_candles.
    preparer`), et l'état du marché vient d'INDICE-SYNTHESE : servir les cours
    par IDBourse seule laissait la répétition sans bougie et sans MASI —
    deux faux refus mesurés le 19/12 sur le 15/12."""
    p = rep.PILOTE
    assert "u.requests.post = _post" in p and "u.CDG_API" in p
    assert '"MARKET-RESUME"' in p and '"INDICE-SYNTHESE"' in p
    # un titre non échangé la veille reste non coté : champs CDG vides
    assert '"Cours": ""' in p


def test_instant_du_soir_suit_le_fuseau_marocain():
    assert rep.instant_du_soir("2026-12-15") == "2026-12-15T18:05:00+00:00"
    assert rep.instant_du_soir("2026-07-15") == "2026-07-15T18:05:00+01:00"


def test_horloge_fixee_dans_tous_les_interpreteurs(tmp_path):
    """Le moteur lit l'horloge réelle (semaine close du Score BVC, bougie du
    jour). Mesuré le 19/12 : rejouée le 19 sans horloge, la répétition du
    15/12 produisait un faux refus (Score BVC de LBG « PARTIEL »)."""
    import os
    import subprocess
    (tmp_path / "sitecustomize.py").write_text(rep.HORLOGE, encoding="utf-8")
    code = ("import subprocess, sys, pandas as pd\n"
            "from datetime import datetime, date, timezone\n"
            "print(date.today(), datetime.now(timezone.utc).strftime('%H:%M'))\n"
            "print(pd.Timestamp(datetime.now()).date())\n"
            "print(subprocess.run([sys.executable, '-c', 'import datetime as d; print(d.date.today())'],"
            " capture_output=True, text=True).stdout.strip())\n")
    env = {**os.environ, "PYTHONPATH": str(tmp_path),
           "BVC_REPETITION_HORLOGE": "2026-12-15T18:05:00+00:00"}
    r = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]
    assert r.stdout.split() == ["2026-12-15", "18:05", "2026-12-15", "2026-12-15"]
    # sans la variable, l'horloge est la vraie
    env.pop("BVC_REPETITION_HORLOGE")
    r = subprocess.run([sys.executable, "-c", "from datetime import date; print(date.today())"],
                       env=env, capture_output=True, text=True, timeout=60)
    assert r.stdout.strip() != "2026-12-15"


def test_la_garde_repetee_est_celle_du_workflow():
    import yaml
    wf = yaml.safe_load((RACINE / ".github" / "workflows" / "update_bvc.yml").read_text(encoding="utf-8"))
    garde = next(e for e in wf["jobs"]["update-bvc-data"]["steps"]
                 if e["name"] == "Contrôles bloquants sur le fichier généré")
    # Depuis le lot 1b-2, le workflow lance la suite par l'orchestrateur de
    # quarantaine : c'est lui qui porte l'exclusion. La répétition rejoue son
    # PREMIER passage — ce qui serait refusé avant toute quarantaine.
    if "python pipeline/quarantaine_titres.py" in garde["run"]:
        from pipeline.quarantaine_titres import GARDE
        assert GARDE[-2:] == ["-m", "not registre_exterieur"]
    else:
        assert '-m "not registre_exterieur"' in garde["run"]
    src = (RACINE / "tools" / "repetition_evenement.py").read_text(encoding="utf-8")
    assert '"-m", "not registre_exterieur"' in src


def test_la_procedure_est_ecrite():
    doc = (RACINE / "docs" / "PROCEDURE_CHANGEMENT_DE_CODE.md").read_text(encoding="utf-8")
    assert "tools/repetition_evenement.py" in doc
    assert "evenements_cote" in doc
    assert "La veille de J" in doc
