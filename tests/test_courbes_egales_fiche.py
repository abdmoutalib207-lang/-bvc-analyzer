"""Le dernier point de chaque courbe du graphique est la valeur de la fiche.

29/12/2026, lot 1 des indicateurs techniques. Le graphique recalculait tout de
son côté, sur la seule période affichée : moyennes en retard d'une séance sur
79 titres, MA200 allumée sans trait de 5J à 6M, MACD vide en 5J et 1M et
contraire à la fiche sur trois titres en 3M, bandes de Bollinger d'une autre
formule. Aucun test ne comparait les deux.

On EXÉCUTE ici le code publié (terminal.src.html), sur toutes nos séries et sur
les sept périodes, et on le compare au calculateur du moteur.

Tolérances : moyennes et bandes 0,011 DH, arrondi des deux côtés à 0,01 ;
MACD et signal 0,00011, arrondi à 0,0001. L'amorce du MACD est la même que
celle du moteur (première clôture) : aucun écart d'amorce n'est toléré.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE), str(RACINE / "pipeline")]

import recalculer_cache as rc  # noqa: E402
from bvc_config import SUSPENSIONS, TICKERS_ALL  # noqa: E402
from pipeline import score_bvc as sb  # noqa: E402
from pipeline.seance import suspensions_publiees  # noqa: E402

SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
MOTEUR = "BVC Data Update"        # nom du workflow update_bvc.yml
PERIODES = ["5d", "1mo", "3mo", "6mo", "1y", "3y", "max"]


def _entre(debut, fin):
    i = SRC.index(debut)
    return SRC[i:SRC.index(fin, i)]


FONCTIONS = (_entre("function calcMA(", "/* ⚠️ CONVENTION TRADINGVIEW")
             + _entre("// Même amorce que le moteur", "/* Note : docs/NOTES_TERMINAL.md § 1")
             + _entre("const JOURS_PERIODE=", "async function fetchChart("))
DESSIN = (_entre("const neuve=((r._meta", "\n") + "\n"
          + _entre("const tout=serie.tout.filter", "const lwData="))


def _node(script, entree):
    node = shutil.which("node")
    if not node:                                    # pragma: no cover
        pytest.skip("node absent de cette machine")
    p = subprocess.run([node, "-e", script], input=json.dumps(entree),
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr[-2000:]
    return json.loads(p.stdout)


def _courbes(series, maintenant):
    """{titre: {période: {courbe: dernier point, n, ...}}} par le code publié."""
    return _node(FONCTIONS + """
    const E=JSON.parse(require("fs").readFileSync(0,"utf8")),out={};
    const toDate=ts=>new Date(ts).toISOString().slice(0,10);
    for(const [t,x] of Object.entries(E.series)){
      out[t]={};
      const complet=x.b.map(c=>({x:Date.parse(c.d),y:[c.o,c.h,c.l,c.c],vol:c.v||0,live:!!c.live}));
      const r={_meta:{suspensions:x.s}};
      for(const p of E.periodes){
        const vue=complet.length?complet.slice(debutPeriode(complet,p,E.maintenant)):[];
        const serie={tout:complet,vue},candles=vue;
        const res=(()=>{""" + DESSIN + """
          return{ma20:maSeries[20],ma50:maSeries[50],ma200:maSeries[200],macd:macdData.macd,macd_signal:macdData.signal,
                 bb_upper:bbData.upper,bb_lower:bbData.lower,tenkan:ichiData.tenkan,kijun:ichiData.kijun};})();
        const der={};
        for(const [k,v] of Object.entries(res)){
          if(v.length!==vue.length)throw new Error(t+" "+p+" "+k+" : "+v.length+" points pour "+vue.length+" séances");
          // une bougie `live` ne porte aucun point : la courbe finit la veille
          const i=v.length-1-(vue[vue.length-1].live?1:0);
          if(i!==v.length-1&&v[v.length-1]!=null)throw new Error(t+" "+p+" "+k+" : point sur la bougie live");
          der[k]=i>=0?v[i]:null;}
        out[t][p]={n:vue.length,der};
      }
    }
    process.stdout.write(JSON.stringify(out));""",
                 {"series": series, "periodes": PERIODES, "maintenant": maintenant})


@pytest.fixture(scope="module")
def cote():
    series, fiche = {}, {}
    m = rc._collecteur()
    for t in TICKERS_ALL:
        f = RACINE / "pipeline" / "candles" / f"{t}.json"
        b = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        if len(b) < 5:
            continue
        series[t] = {"b": b, "s": suspensions_publiees(SUSPENSIONS.get(t, []), [])}
        x = m.compute_indicators(rc._df(b))
        lue = x["ma20"]
        x["ma20"], x["ma50"], x["ma200"] = sb.moyennes_apres_reprise(t, b, x["ma20"], x["ma50"], x["ma200"])
        if x["ma20"] is None and lue is not None:      # comme le moteur : bandes et MA20 vont ensemble
            x["bb_upper"] = x["bb_lower"] = None
        fiche[t] = x
    fin = max(s["b"][-1]["d"] for s in series.values())
    import datetime as dt
    now = dt.datetime.fromisoformat(fin + "T16:00:00+00:00").timestamp() * 1000
    return series, fiche, now, _courbes(series, now)


def test_toute_la_cote_est_controlee(cote):
    series, fiche, _, courbes = cote
    assert set(courbes) == set(series)
    # Hors contrôle : les seuls titres à moins de cinq séances (3 le 29/12/2026 :
    # Watec, Delattre Levivier, Diac Salaf), où le graphique ne trace rien.
    assert len(TICKERS_ALL) - len(series) <= 10
    assert sum(x["ma20"] is not None for x in fiche.values()) >= 65, "contrôle trop vide pour prouver quoi que ce soit"
    assert sum(x["ma200"] is not None for x in fiche.values()) >= 60


def test_la_fiche_publiee_est_bien_celle_que_la_courbe_rejoint(cote):
    """data.json lui-même, et non notre recalcul : moyennes, MACD et signal.

    Bloquant sur chaque PR, passé dans le passage du moteur : une vieille bougie
    corrigée sans recalcul du cache doit arrêter la correction, pas les cours
    du jour des 82 autres titres."""
    if os.environ.get("GITHUB_WORKFLOW", "").startswith(MOTEUR):
        pytest.skip("contrôle des PR : ne retient pas la publication des cours")
    series, fiche, _, _ = cote
    publie = {x["symbol"]: x for x in json.loads((RACINE / "data.json").read_text(encoding="utf-8"))["tickers"]}
    ecarts = []
    for t, x in fiche.items():
        p = publie.get(t)
        if p is None or (p.get("_meta") or {}).get("prix_asof") != series[t]["b"][-1]["d"]:
            continue                                   # fichier et chandelles de deux passages différents
        for c, tol in (("ma20", 0.011), ("ma50", 0.011), ("ma200", 0.011), ("macd", 0.00011), ("macd_signal", 0.00011)):
            a, b = p.get(c), x[c]
            if (a is None) != (b is None) or (a is not None and abs(a - b) > tol):
                ecarts.append((t, c, a, b))
    assert not ecarts, ecarts[:8]


@pytest.mark.parametrize("champs,tol", [(("ma20", "ma50", "ma200"), 0.011), (("bb_upper", "bb_lower"), 0.011),
                                        (("macd", "macd_signal"), 0.00011)])
def test_le_dernier_point_de_chaque_courbe_est_la_valeur_de_la_fiche(cote, champs, tol):
    """Y compris l'absence : une moyenne publiée a sa courbe sur les sept
    périodes, et une courbe ne finit jamais sur une valeur que la fiche tait."""
    _, fiche, _, courbes = cote
    ecarts = []
    for t, x in fiche.items():
        for p in PERIODES:
            for c in champs:
                a, b = courbes[t][p]["der"][c], x[c]
                if (a is None) != (b is None) or (a is not None and abs(a - b) > tol):
                    ecarts.append((t, p, c, a, b))
    assert not ecarts, f"{len(ecarts)} écarts : {ecarts[:8]}"


def test_une_bougie_live_ne_deplace_aucune_courbe(cote):
    """Cours publié sans chandelle enregistrée (M2M, WAF les 11 et 23/12/2026) :
    la bougie s'affiche, la fiche ne la compte pas, la courbe non plus."""
    series, fiche, now, courbes = cote
    avec = {}
    for t, x in series.items():
        d = x["b"][-1]
        c = round(d["c"] * 1.08, 2)
        avec[t] = {"b": x["b"] + [{"d": "2099-01-01", "o": c, "h": c, "l": c, "c": c, "v": 0, "live": True}], "s": x["s"]}
    apres = _courbes(avec, now)
    for t in series:
        for p in ("3mo", "1y", "max"):
            assert apres[t][p]["der"] == courbes[t][p]["der"], (t, p)


def test_tenkan_et_kijun_finissent_sur_la_derniere_seance(cote):
    series, _, _, courbes = cote
    for t, x in series.items():
        b = x["b"]
        for n, k in ((9, "tenkan"), (26, "kijun")):
            attendu = (max(y["h"] for y in b[-n:]) + min(y["l"] for y in b[-n:])) / 2 if len(b) >= n else None
            for p in PERIODES:
                vu = courbes[t][p]["der"][k]
                assert (vu is None) == (attendu is None) and (vu is None or abs(vu - attendu) < 0.011), (t, p, k, vu, attendu)


def test_5j_montre_cinq_seances_a_toute_heure(cote):
    """Le matin avant le premier passage, et après un férié, sept jours ne
    contiennent que quatre séances : 79 graphiques sur 80 en montraient vingt."""
    series, _, now, _ = cote
    jour = 86400000
    n = _node(FONCTIONS + """
    const E=JSON.parse(require("fs").readFileSync(0,"utf8"));
    process.stdout.write(JSON.stringify(E.now.map(q=>[...new Set(E.s.map(d=>{
      const t=d.map(x=>({x:Date.parse(x)}));return t.length-debutPeriode(t,"5d",q);}))])));""",
              {"s": [[b["d"] for b in x["b"]] for x in series.values()],
               "now": [now + a * jour for a in (0, 0.7, 3, 7, 40)]})
    assert n == [[5]] * 5


def test_un_titre_rarement_cote_garde_vingt_seances_hors_5j():
    """Choix du 26/12/2026 conservé : moins de cinq séances dans la période."""
    b = [{"d": f"2026-{m:02d}-{j:02d}", "o": 10, "h": 10, "l": 10, "c": 10, "v": 1}
         for m in range(1, 10) for j in (3, 13, 23)]
    import datetime as dt
    now = dt.datetime(2026, 9, 24, tzinfo=dt.timezone.utc).timestamp() * 1000
    n = {p: x["n"] for p, x in _courbes({"X": {"b": b, "s": []}}, now)["X"].items()}
    assert n == {"5d": 5, "1mo": 20, "3mo": 9, "6mo": 18, "1y": 27, "3y": 27, "max": 27}


def test_une_moyenne_reprend_a_la_seance_exacte_apres_une_reference_neuve():
    """Minière Touissit : la MA20 reparaît à la 20e séance depuis la reprise,
    reprise incluse, ni avant ni après. Le moteur applique la même règle."""
    avant = [{"d": f"2026-0{m}-{j:02d}", "o": 4500, "h": 4500, "l": 4500, "c": 4500, "v": 1}
             for m in (5, 6) for j in range(1, 29)]
    import datetime as dt
    d0 = dt.date(2026, 9, 16)
    for n, attendu in ((19, None), (20, 2438), (21, 2438)):
        apres = [{"d": str(d0 + dt.timedelta(days=i)), "o": 2438, "h": 2438, "l": 2438, "c": 2438, "v": 1} for i in range(n)]
        b = avant + apres
        s = suspensions_publiees(SUSPENSIONS["CMT"], [])
        now = dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc).timestamp() * 1000
        d = _courbes({"CMT": {"b": b, "s": s}}, now)["CMT"]
        assert {d[p]["der"]["ma20"] for p in PERIODES} == {attendu}, n
        assert sb.moyennes_apres_reprise("CMT", b, 2438, None, None)[0] == attendu


def test_aucun_trait_ne_traverse_la_suspension():
    """Toutes les courbes passent par `trait`, qui efface le segment partant de
    la dernière séance d'avant la reprise (Minière Touissit, 16/09/2026)."""
    bloc = _entre("const tout=serie.tout.filter", "MACD_HISTO}:null")
    assert 'd.time===fin?{...d,color:"transparent"}:d' in bloc
    assert "setData(mapS(" not in bloc


def test_une_seule_formule_de_bollinger_dans_le_depot():
    """Écart-type sur 20, comme le graphique. Exécuté, pas relu."""
    import importlib
    import pandas as pd
    c = pd.Series([100 + (i * 37 % 11) for i in range(60)], dtype=float)
    d = list(c[-20:])
    m = sum(d) / 20
    e = (sum((x - m) ** 2 for x in d) / 20) ** .5
    attendu = (round(m + 2 * e, 2), round(m, 2), round(m - 2 * e, 2))
    ti = importlib.import_module("pipeline.technical.indicators")
    assert rc._collecteur().calc_bollinger(c) == attendu
    assert ti._bollinger(c) == attendu
    moteur = (RACINE / "update_data.py").read_text(encoding="utf-8")
    corps = moteur[moteur.index("def calc_bollinger("):moteur.index("def calc_stoch(")]
    esp = {"pd": pd}
    exec(corps, esp)  # noqa: S102 — la fonction publiée, sans charger tout le moteur
    assert esp["calc_bollinger"](c) == attendu
    for f in ("update_data.py", "pipeline/technical/indicators.py", "pipeline/collect_history_bvcscrap.py"):
        assert not re.search(r"tail\.std\((?!ddof=0)", (RACINE / f).read_text(encoding="utf-8")), f


def _vieilles_bandes(entree):
    import statistics
    c = [b["c"] for b in entree["candles"][-20:]]
    m, e = sum(c) / 20, statistics.stdev(c)
    return {**entree, "bb_upper": round(m + 2 * e, 2), "bb_lower": round(m - 2 * e, 2)}


def test_les_bandes_du_cache_passent_a_la_nouvelle_formule_sans_se_figer(cote):
    """Le cache garde ce qu'il ne sait pas recalculer : à l'ancienne formule,
    les bandes seraient restées figées pour toujours. Vérifié sur la cote."""
    series, fiche, _, _ = cote
    vus = 0
    for t, x in fiche.items():
        if x["bb_upper"] is None:
            continue
        neuf = rc.bandes_a_jour(_vieilles_bandes(x))
        assert abs(neuf["bb_upper"] - x["bb_upper"]) < 0.011 and abs(neuf["bb_lower"] - x["bb_lower"]) < 0.011, t
        vus += 1
    assert vus >= 65

    b, m = series["ATW"]["b"], rc._collecteur()
    entree = _vieilles_bandes(m.compute_indicators(rc._df(b[:-1])))
    apres, _ = rc._synchroniser_un_ajout("ATW", entree, b, m)
    assert (apres["bb_upper"], apres["bb_lower"]) == (fiche["ATW"]["bb_upper"], fiche["ATW"]["bb_lower"])
    # contrôle négatif : une vraie correction, elle, reste protégée
    entree["bb_upper"] += 5
    apres, rapport = rc._synchroniser_un_ajout("ATW", entree, b, m)
    assert apres["bb_upper"] == entree["bb_upper"] and "bb_upper" in rapport["champs_preserves"]
