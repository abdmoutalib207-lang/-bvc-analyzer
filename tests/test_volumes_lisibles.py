"""Un volume qui n'est pas un nombre de titres n'est ni dessiné ni additionné.

29/12/2026, lot 3 des indicateurs techniques. Avant l'export de l'opérateur
(25/09 ou 04/10/2023 selon le titre), 30 séries portent des montants en dirhams,
ou le cours recopié. L'OBV les additionnait : IAM « −426 562 349 ».

Le recalcul de l'OBV est ici INDÉPENDANT : il relit les fichiers de chandelles et
n'appelle aucune fonction de pipeline/volumes_lisibles.py.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from bvc_config import SPLITS, SUSPENSIONS, TICKERS_ALL
from pipeline import volumes_lisibles as vl
from pipeline.risque import calendrier_seances

RACINE = Path(__file__).resolve().parent.parent
SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
PUBLIES = {t["symbol"]: t for t in json.loads((RACINE / "data.json").read_text(encoding="utf-8"))["tickers"]}


@pytest.fixture(scope="module")
def series():
    out = {}
    for t in TICKERS_ALL:
        f = RACINE / "pipeline" / "candles" / f"{t}.json"
        b = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        out[t] = b if isinstance(b, list) else []
    return out


@pytest.fixture(scope="module")
def ecartes(series):
    return {t: vl.volumes_ecartes(t, b) for t, b in series.items()}


def _calendrier(t, series, cal):
    """Un titre suspendu s'arrête à sa dernière bougie, comme dans le moteur."""
    suspendu = (PUBLIES.get(t, {}).get("_meta") or {}).get("suspendu")
    fin = series[t][-1]["d"] if suspendu and series[t] else "9999"
    return [d for d in cal if d <= fin]


# ── le critère, sur des séries fabriquées ───────────────────────────────────

def _serie(v_avant, v_apres=100, cours=400.0, n=80):
    b = [{"d": f"2023-{6 + i // 28:02d}-{i % 28 + 1:02d}", "l": cours - 2, "c": cours, "v": v_avant(i)} for i in range(n)]
    return b + [{"d": f"2023-{10 + i // 28:02d}-{i % 28 + 1:02d}", "l": cours - 2, "c": cours, "v": v_apres}
                for i in range(80)]


REPERE = "2023-10-01"


@pytest.mark.parametrize("nom,v_avant,titres", [
    ("montants en dirhams", lambda i: 100 * 400, False),
    ("cours recopié", lambda i: 400, False),
    ("cours recopié tronqué", lambda i: 399, False),
    ("titres, avec un petit volume", lambda i: 3 if i == 9 else 110, True),
    ("titres sans preuve : aucun volume sous le cours", lambda i: 900, False),
    ("dirhams avec une séance en titres", lambda i: 3 if i == 9 else 40_000, False),
])
def test_le_critere(nom, v_avant, titres):
    assert vl.examiner(_serie(v_avant), REPERE)["en_titres"] is titres, nom


def test_sans_export_ni_seance_avant_rien_n_est_ecarte():
    assert vl.examiner(_serie(lambda i: 40_000), None) is None
    assert vl.examiner(_serie(lambda i: 40_000), "2023-06-01") is None
    assert vl.examiner([], REPERE) is None


# ── la cote réelle ──────────────────────────────────────────────────────────

def test_la_liste_des_titres_ecartes(ecartes):
    """Le passé ne change plus : une liste qui bouge est une série qui a bougé."""
    par_date = {}
    for t, x in ecartes.items():
        if x:
            par_date.setdefault(x["avant"], set()).add(t)
    assert par_date["2023-10-04"] == {"ADH", "CSR", "HPS", "MNG"}
    assert set(par_date) == {"2023-09-25", "2023-10-04"} and sum(map(len, par_date.values())) == 29
    assert ecartes["TGCC"] is None and ecartes["NEJ"]


def test_aucun_volume_suspect_ne_reste_lisible(series, ecartes):
    """Contrôle par un autre chemin : la médiane des 60 premières séances lisibles
    ne peut pas valoir le cours médian fois la médiane des 120 suivantes."""
    from statistics import median
    for t, b in series.items():
        debut = (ecartes[t] or {}).get("avant", "")
        lus = [x for x in b if x["d"] >= debut and (x.get("v") or 0) > 0 and x["d"] < "2024-06-01"]
        if len(lus) < 120:
            continue
        tete, suite = median(x["v"] for x in lus[:60]), median(x["v"] for x in lus[60:180])
        # Un montant vaudrait le cours fois plus ; on alerte à la moitié du cours.
        assert tete / suite < max(10, median(x["c"] for x in lus[:60]) / 2), (t, tete, suite)


def _obv_independant(t, b, seances):
    """Boucle simple, écrite sans le module : volumes ramenés au nominal d'aujourd'hui."""
    total, vus = 0.0, set(seances)
    for avant, jour in zip(b, b[1:]):
        if jour["d"] not in vus:
            continue
        v = float(jour.get("v") or 0)
        for op in SPLITS.get(t, []):
            if jour["d"] < op["date"]:
                v *= op["ratio"]
        if jour["c"] > avant["c"]:
            total += v
        elif jour["c"] < avant["c"]:
            total -= v
    return total


def test_l_obv_egale_un_recalcul_independant_sur_toute_la_cote(series, ecartes):
    cal = calendrier_seances(series)
    calcules = 0
    for t, b in series.items():
        c = _calendrier(t, series, cal)
        o = vl.obv_recent(t, b, c, ecartes[t])
        if o is None:
            assert not b or b[0]["d"] >= sorted(c)[-20], t      # trop court, et rien d'autre
            continue
        assert o["seances"] == 20 and (o["du"], o["au"]) == (sorted(c)[-20], sorted(c)[-1])
        assert abs(o["titres"] - _obv_independant(t, b, sorted(c)[-20:])) <= 0.5, t
        calcules += 1
    assert calcules >= 75


def test_l_obv_publie_est_celui_des_chandelles(series, ecartes):
    if not any("obv_20" in t for t in PUBLIES.values()):
        pytest.skip("le moteur n'a pas encore tourné depuis le lot 3")
    cal = calendrier_seances(series)
    for t, x in PUBLIES.items():
        assert x["volumes_ecartes"] == ecartes[t], t
        assert x["obv_20"] == vl.obv_recent(t, series[t], _calendrier(t, series, cal), ecartes[t]), t


def test_un_volume_d_avant_division_est_converti(series, ecartes):
    """Managem, division par 10 le 27/07/2026 : fenêtre à cheval sur la date."""
    cal = [d for d in sorted(calendrier_seances(series)) if d <= "2026-08-10"]
    o = vl.obv_recent("MNG", series["MNG"], cal, ecartes["MNG"])
    assert o["du"] < "2026-07-27" < o["au"]
    assert abs(o["titres"] - _obv_independant("MNG", series["MNG"], cal[-20:])) <= 0.5


def test_contre_epreuve_un_volume_faux_ajoute_est_vu(series, ecartes):
    """Un montant en dirhams glissé dans la fenêtre change l'OBV et se voit ; le
    même glissé dans le bloc écarté n'entre nulle part."""
    cal = sorted(calendrier_seances(series))
    b = [dict(x) for x in series["ATW"]]
    juste = vl.obv_recent("ATW", b, cal, ecartes["ATW"])["titres"]
    i = next(i for i in range(len(b) - 1, 0, -1) if b[i]["c"] != b[i - 1]["c"])
    b[i]["v"] = b[i]["v"] * b[i]["c"]
    assert vl.obv_recent("ATW", b, cal, ecartes["ATW"])["titres"] != juste
    assert abs(_obv_independant("ATW", series["ATW"], cal[-20:]) - juste) <= 0.5
    vieux = [dict(x, v=10**12) if x["d"] < "2023-09-25" else dict(x) for x in series["ATW"]]
    assert vl.volumes_ecartes("ATW", vieux) == ecartes["ATW"]
    assert vl.obv_recent("ATW", vieux, cal, ecartes["ATW"])["titres"] == juste
    # Une fenêtre qui toucherait le bloc écarté ne donne rien, plutôt qu'un faux chiffre.
    assert vl.obv_recent("ATW", series["ATW"], [d for d in cal if d <= "2023-10-10"], ecartes["ATW"]) is None


def test_un_masque_par_bougie_dans_l_ordre(series, ecartes):
    for t in ("ATW", "TGCC", "ADH"):
        m = vl.en_titres(t, series[t])
        assert len(m) == len(series[t]) and m.count(False) == (ecartes[t] or {"n": 0})["n"]
        assert m == sorted(m)                       # écartés d'abord, lisibles ensuite


# ── ce que l'écran dessine et dit ───────────────────────────────────────────

def _node(script, entree):
    node = shutil.which("node")
    if not node:                                    # pragma: no cover
        pytest.skip("node absent de cette machine")
    p = subprocess.run([node, "-e", script], input=json.dumps(entree), capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr[-1500:]
    return json.loads(p.stdout)


def _barres(entree, source=SRC):
    """Les barres que `vol.setData` reçoit, par le code du terminal."""
    regle = re.search(r"const volumesDepuis=.*", source)[0]
    trace = re.search(r"vol\.setData\((candles\.map\(.*\))\);", source)[1]
    return _node(regle + """
      const toDate=ts=>new Date(ts).toISOString().slice(0,10),out={};
      for(const [t,x] of Object.entries(JSON.parse(require("fs").readFileSync(0,"utf8")))){
        const volDepuis=volumesDepuis(x.r),candles=x.b.map(c=>({x:Date.parse(c.d),y:[c.o,c.h,c.l,c.c],vol:c.v}));
        out[t]=""" + trace + """.filter(p=>p.value!==undefined).map(p=>[p.time,p.value]);}
      process.stdout.write(JSON.stringify(out));""", entree)


def _attendues(b, x):
    return [[c["d"], c.get("v") or 0] for c in b if not x or c["d"] >= x["avant"]]


def test_aucun_volume_ecarte_n_est_dessine_et_aucun_autre_ne_manque(series, ecartes):
    pleines = {t: b for t, b in series.items() if b}
    vues = _barres({t: {"b": b, "r": {"volumes_ecartes": ecartes[t]}} for t, b in pleines.items()})
    for t, b in pleines.items():
        assert vues[t] == _attendues(b, ecartes[t]), t


def test_controle_negatif_sans_la_regle_les_barres_fausses_reviennent(series, ecartes):
    casse = re.sub(r"const volumesDepuis=.*", 'const volumesDepuis=r=>"";', SRC)
    vues = _barres({"ATW": {"b": series["ATW"], "r": {"volumes_ecartes": ecartes["ATW"]}}}, casse)
    assert vues["ATW"] != _attendues(series["ATW"], ecartes["ATW"])


def test_tant_que_le_moteur_n_a_pas_tourne_rien_de_faux_n_est_dessine(series):
    vues = _barres({t: {"b": series[t], "r": {}} for t in ("ATW", "ADH")})
    assert all(p[0] >= "2023-10-04" for v in vues.values() for p in v)
    dernier = max(x["avant"] for x in (vl.volumes_ecartes(t, b) for t, b in series.items()) if x)
    assert dernier == "2023-10-04"                 # la date de repli du terminal


def test_l_ecran_le_dit_sous_le_graphique_et_au_survol():
    assert 'data-volumes="ecartes"' in SRC and "Volumes non affichés avant le {dateFR(volDepuis)}" in SRC
    assert re.search(r"d\.time<volDepuis\?`<span[^`]*non affiché", SRC)
    assert "volumes_ecartes:t.volumes_ecartes" in SRC and "obv_20:t.obv_20" in SRC


def test_aucune_suspension_oubliee():
    """Un titre suspendu garde un OBV daté de sa dernière séance, pas d'aujourd'hui."""
    for t in SUSPENSIONS:
        x = PUBLIES.get(t) or {}
        if (x.get("_meta") or {}).get("suspendu") and x.get("obv_20"):
            assert x["obv_20"]["au"] <= x["_meta"]["prix_asof"], t
