"""Contrôles et saisies (audit du 31/12/2026 : INJ-01, SEC-01, P02, TECH-01 ; dates de 1970).

Chaque cas échoue sur la version d'avant.
"""
import copy
import json
import re
import shutil
import subprocess
import sys
import types
from pathlib import Path

import pandas as pd
import pytest
import yaml

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "pipeline"))

from pipeline.coherence import controler  # noqa: E402

WORKFLOWS = sorted((RACINE / ".github/workflows").glob("*.yml"))


# ── INJ-01 : une quantité échangée n'est jamais négative ───────────────────

def _codes(t):
    return {a["code"]: a["gravite"] for a in controler(t)}


@pytest.mark.parametrize("champ", ["vol", "echange_dh"])
def test_un_volume_negatif_est_une_erreur(champ):
    t = copy.deepcopy(next(x for x in json.loads((RACINE / "data.json").read_text(encoding="utf-8"))["tickers"]
                           if x["symbol"] == "ATW"))
    assert "volume_negatif" not in _codes(t)
    t[champ] = -1317
    assert _codes(t)["volume_negatif"] == "erreur"
    for permis in (0, None):
        t[champ] = permis
        assert "volume_negatif" not in _codes(t)


def test_aucune_bougie_au_volume_negatif():
    for f in (RACINE / "pipeline/candles").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        mauvais = [x["d"] for x in (d["candles"] if isinstance(d, dict) else d) if (x.get("v") or 0) < 0]
        assert not mauvais, f"{f.stem} : {mauvais[:3]}"


# ── P02 : une saisie manuelle n'entre jamais dans le texte d'un script ─────

def _saisies_libres(d):
    """Les saisies d'un lancement à la main qui acceptent un texte quelconque."""
    decl = (d.get("on") or d.get(True) or {})
    ent = ((decl.get("workflow_dispatch") or {}) if isinstance(decl, dict) else {}).get("inputs") or {}
    return {n for n, x in ent.items() if (x or {}).get("type", "string") not in ("boolean", "choice", "number")}


def _etapes(d):
    return [e for j in d["jobs"].values() for e in j.get("steps", []) if e.get("run")]


@pytest.mark.parametrize("f", WORKFLOWS, ids=lambda f: f.name)
def test_aucune_saisie_libre_dans_un_script(f):
    d = yaml.safe_load(f.read_text(encoding="utf-8"))
    libres = _saisies_libres(d)
    for e in _etapes(d):
        for expr in re.findall(r"\$\{\{(.*?)\}\}", e["run"], re.S):
            trouves = {n for n in libres if re.search(rf"inputs\.{re.escape(n)}\b", expr)}
            assert not trouves, f"{f.name}, « {e.get('name')} » : {trouves} écrit dans le script, à passer par `env`"


@pytest.mark.parametrize("nom,etape,saisies,attendu", [
    ("fetch_historical_data.yml", "Collect historical data", {"SAISIE_TICKERS": "{p}"}, ["--tickers={p}"]),
    ("fetch_historical_data.yml", "Collect historical data", {"SAISIE_TICKERS": ""}, []),
    ("update_financial_data.yml", "Run pipeline v9", {"SAISIE_A_BLANC": "true", "SAISIE_TICKERS": "{p}"},
     ["--dry-run", "--tickers={p}"]),
    ("update_fondamentaux.yml", "Analyser ticker", {"SAISIE_TICKER": "MNG", "SAISIE_PDF": "{p}"},
     ["--ticker=MNG", "--pdf-url={p}"]),
])
def test_une_saisie_piegee_reste_un_argument(tmp_path, nom, etape, saisies, attendu):
    temoin = tmp_path / "execute"
    piege = f'MNG"; touch {temoin}; echo "$(touch {temoin})'
    e = next(x for x in _etapes(yaml.safe_load((RACINE / ".github/workflows" / nom).read_text(encoding="utf-8")))
             if x["name"].startswith(etape))
    faux = tmp_path / "python"
    faux.write_text('#!/bin/sh\nshift\nfor a in "$@"; do printf "%s\\n" "$a"; done\n')
    faux.chmod(0o755)
    env = {"PATH": f"{tmp_path}:/usr/bin:/bin", **{k: v.replace("{p}", piege) for k, v in saisies.items()}}
    r = subprocess.run(["bash", "-e", "-c", e["run"]], env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == [a.replace("{p}", piege) for a in attendu]
    assert not temoin.exists(), "la saisie a été exécutée"


# ── SEC-01 : la légende du graphique n'exécute aucun texte ─────────────────

SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")


def test_la_legende_neutralise_les_textes():
    i = SRC.index("const legende=i=>{")
    b = SRC[i:SRC.index("legende(iDerAxe);", i)]
    for brut in ("${tk(r)}", '+r.name:""', "+x.motif", "${x.source", "${lc.texte}"):
        assert brut not in b, f"{brut} est écrit sans passer par sansBalise"


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_sans_balise():
    code = re.search(r"^const sansBalise=.*$", SRC, re.M).group(0)
    code += """\nconsole.log(sansBalise('<img src=x onerror="a()">'));console.log(sansBalise("L'Oasis & Cie"));
    console.log("["+sansBalise(null)+sansBalise(undefined)+"]");"""
    out = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout.splitlines()
    assert "<" not in out[0] and '"' not in out[0]
    assert out[1] == "L&#39;Oasis &#38; Cie" and out[2] == "[]"


# ── Dates de 1970 : un numéro de ligne n'est pas une date ──────────────────

def _extension(monkeypatch, df):
    import collect_history_bvcscrap as c
    monkeypatch.setitem(sys.modules, "BVCscrap", types.SimpleNamespace(loadata=lambda *a, **k: df))
    return c.fetch_bvcscrap_extension("TITRE", pd.Timestamp("2026-12-01"))


def test_un_numero_de_ligne_n_est_pas_une_date(monkeypatch):
    assert _extension(monkeypatch, pd.DataFrame({"Value": [100.0, 101.0]})).empty


def test_les_vraies_dates_passent_en_colonne_ou_en_index(monkeypatch):
    jours = ["2026-12-30", "2026-12-31"]
    en_index = _extension(monkeypatch, pd.DataFrame({"Value": [100.0, 101.0]}, index=pd.to_datetime(jours)))
    en_colonne = _extension(monkeypatch, pd.DataFrame({"Date": pd.to_datetime(jours), "Value": [100.0, 101.0]}))
    for r in (en_index, en_colonne):
        assert [d.strftime("%Y-%m-%d") for d in r["date"]] == jours


# ── TECH-01 : l'ADX part du premier DX valable ─────────────────────────────

def _adx_de_reference(h, l, c, p=14):
    """Wilder, depuis la définition, en moyennes et sans la fonction du moteur."""
    tr, pdm, mdm = [], [], []
    for i in range(1, len(c)):
        up, dn = h[i] - h[i - 1], l[i - 1] - l[i]
        tr.append(max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
        pdm.append(up if up > dn and up > 0 else 0.0)
        mdm.append(dn if dn > up and dn > 0 else 0.0)
    a, b, m = (sum(x[:p]) / p for x in (tr, pdm, mdm))
    dx = []
    for i in range(p - 1, len(tr)):
        if i >= p:
            a, b, m = ((v * (p - 1) + x[i]) / p for v, x in ((a, tr), (b, pdm), (m, mdm)))
        dx.append(100 * abs(b - m) / (b + m) if b + m else 0.0)
    adx = sum(dx[:p]) / p
    for x in dx[p:]:
        adx = (adx * (p - 1) + x) / p
    return adx


@pytest.mark.parametrize("n", [29, 33, 60, 250])
def test_l_adx_est_celui_de_la_definition(n):
    import random

    import update_data as u
    g = random.Random(n)
    c = [100.0]
    for _ in range(n - 1):
        c.append(c[-1] * (1 + g.uniform(-.03, .032)))
    h = [x * (1 + g.uniform(0, .02)) for x in c]
    bas = [x * (1 - g.uniform(0, .02)) for x in c]
    adx = u.calc_adx(pd.Series(h), pd.Series(bas), pd.Series(c))[0]
    assert adx == pytest.approx(_adx_de_reference(h, bas, c), abs=0.051)
