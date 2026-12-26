"""Audit UI du 20/12/2026 : format français et liens directs vers une fiche.

Constats mesurés sur la copie locale : nombres écrits « 3125.00 », « 0.46% » ;
un lien « #sym=ATW » ouvrait l'accueil ; l'adresse portait DAR quand la fiche
affichait DRI. Ces tests figent les trois corrections.
"""
import json, subprocess
from pathlib import Path

SRC = (Path(__file__).resolve().parent.parent / "terminal.src.html").read_text(encoding="utf-8")


def _ligne(debut):
    i = SRC.index(debut)
    return SRC[i:SRC.index("\n", i)]


def _node(code):
    return json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout)


def test_fmt_et_px_en_francais():
    code = _ligne("const fmt=(n,d=2)") + "\n" + _ligne("const px=n=>") + \
        "\nconsole.log(JSON.stringify([fmt(3125),fmt(0.46),fmt(null),px(665),px(21.83),px(3125)]))"
    nb = "\u202f"
    assert _node(code) == ["3" + nb + "125,00", "0,46", "—", "665", "21,83", "3" + nb + "125"]


def test_lien_court_ouvre_la_fiche():
    assert 'if(/sym=[A-Za-z0-9]+/.test(location.hash||""))return "detail";' in SRC


def test_adresse_porte_le_code_affiche():
    assert 'encodeURIComponent(tk(rows.find(x=>x.symbol===sel))||sel)' in SRC
    # 26/12/2026 : le code officiel d'abord (SNA = Stokvis) — aller-retour testé dans test_lot1_audit_2612.py.
    assert "const x=rows.find(y=>tk(y)===c)||rows.find(y=>y.symbol===c);setSel(x?x.symbol:c);" in SRC
