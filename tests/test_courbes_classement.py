"""Petites courbes du classement (25/12/2026) : les clôtures, rien d'autre.

« Les petites courbes, je préfère que tu les places ici » : entre le nom et le
cours. La courbe doit être celle des chandelles publiées, sans point inventé.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from pipeline import courbes  # noqa: E402

SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
JS = (RACINE / "courbes_classement.js").read_text(encoding="utf-8")
NODE = shutil.which("node")


def _serie(n, fin=date(2026, 12, 24)):
    return [{"d": (fin - timedelta(days=n - 1 - i)).isoformat(), "c": 100.0 + i} for i in range(n)]


def test_les_clotures_telles_quelles_sur_quatre_vingt_dix_jours(tmp_path):
    (tmp_path / "AAA.json").write_text(json.dumps(_serie(200)))
    doc = courbes.construire(tmp_path)
    t = doc["titres"]["AAA"]
    assert doc["au"] == t["au"] == "2026-12-24" and doc["du"] == t["du"] == "2026-09-25"
    assert t["c"] == [100.0 + i for i in range(109, 200)]


def test_trop_peu_de_clotures_pas_de_courbe(tmp_path):
    (tmp_path / "AAA.json").write_text(json.dumps(_serie(30)))
    (tmp_path / "NEUF.json").write_text(json.dumps(_serie(courbes.MINIMUM - 1)))
    (tmp_path / "MORT.json").write_text(json.dumps(_serie(50, date(2025, 1, 10))))
    (tmp_path / "VIDE.json").write_text("[]")
    assert list(courbes.construire(tmp_path)["titres"]) == ["AAA"]


def test_dossier_vide_refuse(tmp_path):
    with pytest.raises(ValueError):
        courbes.construire(tmp_path)


def test_le_fichier_publie_couvre_le_classement():
    doc = json.loads((RACINE / "courbes.json").read_text(encoding="utf-8"))
    assert len(doc["titres"]) >= 70
    for sym, t in doc["titres"].items():
        assert len(t["c"]) >= courbes.MINIMUM and all(c > 0 for c in t["c"]), sym
        assert doc["du"] <= t["du"] <= t["au"] <= doc["au"], sym


def test_placee_entre_le_nom_et_le_cours_sans_colonne_de_plus():
    i = SRC.index("<CourbeTitre sym={sym}/>")
    assert SRC.rindex('className="c-titre"', 0, i) < SRC.rindex('className="nom-societe"', 0, i) < i
    assert "</td>" not in SRC[SRC.rindex('className="c-titre"', 0, i):i]
    assert SRC.index('<script src="courbes_classement.js"></script>') < SRC.index('<script type="text/babel">')


def test_une_seule_couleur_neutre():
    assert '"#4db8ff"' in JS and "#00e5a0" not in JS and "#ff4f5a" not in JS


@pytest.mark.skipif(NODE is None, reason="Node absent")
def test_trace_du_premier_au_dernier_point():
    script = JS + "\nconsole.log(JSON.stringify([pointsCourbe([10,20,15]),pointsCourbe([7,7,7])]))"
    r = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    monte, plat = json.loads(r.stdout)
    assert monte == "0.0,26.0 50.0,2.0 100.0,14.0"      # le plus haut en haut, le plus bas en bas
    assert plat == "0.0,14.0 50.0,14.0 100.0,14.0"      # cours inchangé : ligne plate
