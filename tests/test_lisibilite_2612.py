"""Audit du 26/12/2026 : textes lisibles, indices repliés hors accueil, période réelle de la MA20, réserve d'IAM."""
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
from pipeline.periode_moyennes import annexer_periode_ma20  # noqa: E402


def test_aucun_texte_sous_11_px():
    s = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    assert not re.findall(r"fontSize:(?:[0-9]|10)(?:\.\d+)?(?![\d.])", s)
    assert 'tab==="accueil"?"":" compacte"' in s


def test_periode_ma20(tmp_path):
    jours = [f"2026-{m:02d}-{j:02d}" for m in (9, 10, 11) for j in range(1, 29)]
    ecrire = lambda s, ds: (tmp_path / f"{s}.json").write_text(json.dumps([{"d": d, "c": 1} for d in ds]))  # noqa: E731
    ecrire("A", jours)
    ecrire("B", jours[::3])
    ts = [{"symbol": "A", "ma20": 1}, {"symbol": "B", "ma20": 1}, {"symbol": "C", "ma20": None}]
    assert annexer_periode_ma20(ts, tmp_path) == 1
    assert [t["ma20_du"] for t in ts] == [None, jours[::3][-20], None]


def test_reserve_iam_sourcee():
    r = json.loads((RACINE / "bpa.json").read_text(encoding="utf-8"))["IAM"]["reserve_bpa"]
    assert "Wana" in r and "communiqué" in r
