"""Audit du 26/12/2026, lot 4 (écran) : versions figées, séance manquante, « peu échangé »."""
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]


def test_scripts_externes_figes_et_verifies():
    for f in ("terminal.src.html", "index.html"):
        html = (RACINE / f).read_text(encoding="utf-8")
        scripts = [x for x in re.findall(r'<script src="https://cdn[^>]*>', html) if "babel" not in x]
        assert len(scripts) == 3
        for x in scripts:
            assert re.search(r"@\d+\.\d+\.\d+/", x), x
            assert 'integrity="sha384-' in x and 'crossorigin="anonymous"' in x, x


def test_seance_manquante_et_peu_echange_a_l_ecran():
    src = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    assert "<SeanceManquante seance={seanceCotee}/>" in src and "!lu.depasse)return null" in src
    assert "echangeDH(r)<SEUIL_LIQUIDE_DH" in src and "peu échangé" in src
