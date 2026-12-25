"""La bougie que le terminal ajoute porte la séance du cours publié.

25/12/2026 (relevé sur ADI à 1h41, marché fermé) : le graphique ajoutait
chaque jour de semaine une bougie à la date du JOUR, copie du dernier cours,
étiquetée « en séance » — une séance qui n'a pas eu lieu. Le code du terminal
est exécuté tel quel, avec Node.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

SRC = (Path(__file__).resolve().parent.parent / "terminal.src.html").read_text(encoding="utf-8")
NODE = shutil.which("node")


def _bougies(asof, derniere="2026-12-24", cours=325):
    bloc = SRC.split("const cur=r.price||r.prix||0,asof=meta(r).asof;")[1].split("setLiveCandles(c);setIsLive(true);")[0]
    script = f"""
const toDate=ts=>new Date(ts).toISOString().slice(0,10);
const r={{price:{cours},open:328.75,vol:6644}},asof={json.dumps(asof)},cur=r.price;
const c=[{{x:Date.parse({json.dumps(derniere)}),y:[329,329,320,329],vol:10}}];
{bloc}
console.log(JSON.stringify(c.map(b=>[toDate(b.x),b.y[3],!!b.live])));"""
    s = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
    assert s.returncode == 0, s.stderr
    return json.loads(s.stdout)


@pytest.mark.skipif(NODE is None, reason="Node absent")
@pytest.mark.parametrize("asof", ["2026-12-24", "2026-12-23", None])
def test_aucune_bougie_sans_seance_plus_recente(asof):
    assert _bougies(asof) == [["2026-12-24", 329, False]]


@pytest.mark.skipif(NODE is None, reason="Node absent")
def test_la_bougie_ajoutee_porte_la_date_du_cours():
    assert _bougies("2026-12-25")[1:] == [["2026-12-25", 325, True]]


def test_en_seance_exige_un_marche_ouvert_ce_jour():
    i = SRC.index('" · en séance"')
    condition = SRC[i - 140:i]
    assert "getMarketStatus().isOpen" in condition and "maroc()" in condition
