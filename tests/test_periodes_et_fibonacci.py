"""Lot 5 des indicateurs techniques (30/12/2026) : périodes et Fibonacci.

Ce qui était faux, mesuré sur 83 titres au 30/12/2026 :
- le point 0 était toujours en haut : en 3M, 53 titres dont le dernier
  mouvement est une baisse le lisaient à l'envers ;
- des niveaux sous zéro : 26 titres en 3A et en TOUT (SMI à −5 965 DH) ;
- un titre de moins de cinq séances n'avait pas de graphique (Watec, à son
  introduction) ;
- un bouton allumé pouvait ne rien tracer sans le dire.

Le code publié est EXÉCUTÉ sous node, sur toutes nos séries.
"""
import json
import re
from calendar import timegm
from time import strptime

import pytest

from bvc_config import TICKERS_ALL
from tests.test_courbes_egales_fiche import (DESSIN, FONCTIONS, PERIODES, RACINE, SRC,
                                             _entre, _node)

FIB = _entre("const FIB_RETRACEMENTS=", "// Même amorce que le moteur")
CHART = _entre("const StockChart=({r})=>{", "// ── TICKER TAPE")
VIDES = _entre("const sec=v=>", "const n=lwData.length;")
R10 = "[...FIB_RETRACEMENTS,...FIB_EXTENSIONS]"


def _series():
    out = {}
    for t in TICKERS_ALL:
        f = RACINE / "pipeline" / "candles" / f"{t}.json"
        b = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        if isinstance(b, list) and b:
            out[t] = b
    return out


def _bougies(*hb):
    """(ouverture, haut, bas, clôture), une par jour."""
    return [{"x": i * 86400000, "y": list(y), "vol": 1} for i, y in enumerate(hb)]


def _mouvement(bougies):
    return _node(FIB + """const c=JSON.parse(require("fs").readFileSync(0,"utf8"));
    const m=fibMouvement(c);console.log(JSON.stringify(m&&{...m,niveaux:calcFib(m.p0,m.p1,%s)}));""" % R10,
                 bougies)


def test_une_hausse_garde_la_lecture_du_04_10():
    """0 en haut, 1 en bas : 0,618 = 61,8 % de la hausse reperdus."""
    m = _mouvement(_bougies((101, 110, 100, 109), (150, 160, 140, 158), (190, 200, 180, 195)))
    assert m["hausse"] and (m["p0"], m["p1"]) == (200, 100)
    assert dict(map(tuple, m["niveaux"]))[0.618] == 138.2


def test_une_baisse_part_du_bas():
    """0 au creux d'arrivée, 1 au sommet de départ : 0,382 = 38,2 % de la baisse repris."""
    m = _mouvement(_bougies((195, 200, 180, 190), (150, 160, 140, 142), (105, 110, 100, 101)))
    assert not m["hausse"] and (m["p0"], m["p1"]) == (100, 200)
    assert (m["d0"], m["d1"]) == (2 * 86400000, 0)
    n = dict(map(tuple, m["niveaux"]))
    assert n[0.382] == 138.2 and n[1.618] == 261.8


def test_le_dernier_extreme_compte_quand_un_prix_est_touche_deux_fois():
    creux = (101, 110, 100, 105)
    m = _mouvement(_bougies(creux, (190, 200, 180, 195), creux))
    assert not m["hausse"] and m["d0"] == 2 * 86400000


@pytest.mark.parametrize("cloture,hausse", [(109, True), (101, False)])
def test_une_seule_seance_suit_sa_bougie(cloture, hausse):
    assert _mouvement(_bougies((105, 110, 100, cloture)))["hausse"] is hausse


def test_sans_mouvement_rien_n_est_trace():
    assert _mouvement(_bougies((100, 100, 100, 100), (100, 100, 100, 100))) is None
    assert _mouvement([]) is None
    assert "aucun mouvement sur cette fenêtre : rien n'est tracé" in CHART


def test_un_ancrage_au_doigt_ne_descend_pas_sous_zero_non_plus():
    n = _node(FIB + "require('fs').readFileSync(0);console.log(JSON.stringify(calcFib(100,10,%s)))" % R10, {})
    assert all(v > 0 for _, v in n) and len(n) == 7
    assert "non tracé" in CHART and "fibCaches" in CHART


def test_toute_la_cote_sur_les_sept_periodes():
    """Le sens suit l'ordre des dates ; aucun niveau à zéro ou moins ; rien de vide."""
    series = _series()
    res = _node(FIB + _entre("const JOURS_PERIODE=", "async function fetchChart(") + """
    const E=JSON.parse(require("fs").readFileSync(0,"utf8")),out=[];
    for(const [t,b] of Object.entries(E.series)){
      const c=b.map(x=>({x:Date.parse(x.d),y:[x.o??x.c,x.h??x.c,x.l??x.c,x.c]}));
      for(const p of E.periodes){const v=c.slice(debutPeriode(c,p,E.t)),m=fibMouvement(v);
        out.push([t,p,v.length,m,m?calcFib(m.p0,m.p1,%s).map(x=>x[1]):null]);}}
    console.log(JSON.stringify(out));""" % R10,
                {"series": series, "periodes": PERIODES,
                 "t": 1000 * max(timegm(strptime(b[-1]["d"], "%Y-%m-%d")) for b in series.values())})
    assert len(res) == len(series) * 7 and len(series) >= 80
    for t, p, n, m, niveaux in res:
        assert n >= 1, f"{t} {p} : fenêtre vide"
        if m is None:
            continue
        assert m["d0"] >= m["d1"], f"{t} {p} : le point 0 est avant le point 1"
        assert m["hausse"] == (m["p0"] > m["p1"]), f"{t} {p}"
        assert min(niveaux) > 0, f"{t} {p} : niveau à {min(niveaux)}"
    assert {m["hausse"] for *_, m, _ in res if m} == {True, False}, "le contrôle ne voit qu'un sens"


def test_une_seule_seance_suffit_au_graphique():
    """Plus aucun seuil de cinq séances entre un titre et son graphique."""
    lecture = _entre("async function fetchChart(", "// ── MARKET STATUS")
    assert "if(local.length){" in lecture
    assert not re.search(r"liveCandles\.length<\d|vue\.length>=\d", CHART)


def _calques(n, k0=None, vue=20):
    """Les calques annoncés vides, par le code publié, pour n séances."""
    b = [{"d": f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}", "c": 100 + i % 7} for i in range(n)]
    s = [{"reference_neuve": 1.0, "reprise": b[k0]["d"]}] if k0 is not None else []
    return _node(FONCTIONS + """
    const {b,s,vue}=JSON.parse(require("fs").readFileSync(0,"utf8"));
    const toDate=ts=>new Date(ts).toISOString().slice(0,10);let sortie=null;const setVides=v=>{sortie=v;};
    const complet=b.map(x=>({x:Date.parse(x.d),y:[x.c,x.c+1,x.c-1,x.c],vol:1}));
    const r={_meta:{suspensions:s}},serie={tout:complet},candles=complet.slice(-vue),mapS=()=>[];
    """ + DESSIN + VIDES + "console.log(JSON.stringify(sortie));", {"b": b, "s": s, "vue": vue})


def test_un_calque_vide_dit_combien_de_seances_il_lui_faut():
    v = {c["nom"]: c for c in _calques(11)}
    assert set(v) == {"MA20", "MA50", "MA200", "BB", "ICHI (Kijun)", "MACD"}
    assert v["MA20"] == {"nom": "MA20", "faut": 20, "a": 11, "reprise": False}
    assert v["MACD"]["faut"] == 35 and v["ICHI (Kijun)"]["faut"] == 26
    assert _calques(210) == []
    assert "(il en faut ${v.faut})" in CHART and 'data-calques="vides"' in CHART


def test_apres_une_reference_neuve_le_compte_part_de_la_reprise():
    v = {c["nom"]: c for c in _calques(210, k0=180)}
    assert v["MA50"] == {"nom": "MA50", "faut": 50, "a": 30, "reprise": True}
    assert "MA20" not in v and "MACD" not in v


def test_une_famille_de_figures_allumee_et_vide_le_dit():
    """FIG et TEND allumés ensemble : TEND vide se taisait dès que FIG traçait."""
    leg = _entre("const LegendeFigures=", "const StockChart=({r})=>{")
    assert "data-famille-vide={TAG[k]}" in leg
    for famille in ('["figures",show.fig]', '["lignes",show.tend]', '["gaps",show.gap]'):
        assert famille in leg
