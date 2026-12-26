"""Audit du 26/12/2026 : fiabilité sans ratio, liens changés à la main, graphique du MASI, versions figées."""
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
from pipeline.fiabilite_ratios import plafonner_sans_ratio  # noqa: E402


def test_pas_de_5_sur_5_sans_per_ni_pb():
    ts = [{"symbol": "A", "_meta": {"confidence": 5}}, {"symbol": "B", "pe": 12, "_meta": {"confidence": 5}},
          {"symbol": "C", "ratios_devise": {"ratios": {"pb": 1.2}}, "_meta": {"confidence": 5}},
          {"symbol": "D", "_meta": {"confidence": 2}},
          {"symbol": "E", "ratios_devise": {"ratios": {"roe_2025": 9.0, "pb": None}}, "_meta": {"confidence": 5}}]
    assert plafonner_sans_ratio(ts) == ["A", "E"]
    assert [t["_meta"]["confidence"] for t in ts] == [4, 5, 5, 2, 4]
    assert [t["_meta"]["sans_ratio"] for t in ts] == [True, False, False, True, True]


def test_adresse_suivie_et_periode_du_masi_gardee():
    assert 'addEventListener("hashchange",suivre)' in (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    g = (RACINE / "graphique_masi.js").read_text(encoding="utf-8")
    assert re.search(r"applyOptions\(\{ width: w \}\); vueEntiere\(", g)


def test_aucune_version_flottante_dans_les_workflows():
    for f in (RACINE / ".github/workflows").glob("*.yml"):
        t = f.read_text(encoding="utf-8")
        for u in re.findall(r"^\s*(?:- )?uses:\s*(\S+)", t, re.M):
            assert re.search(r"@[0-9a-f]{40}$", u), f"{f.name} : {u}"
        for l in re.findall(r"^[^#\n]*pip install.*$", t, re.M):
            assert "-c requirements_verrou.txt" in l, f"{f.name} : {l.strip()}"
    lignes = [x for x in (RACINE / "requirements_verrou.txt").read_text(encoding="utf-8").splitlines() if x and x[0] != "#"]
    assert len(lignes) > 50 and all(re.fullmatch(r"[\w.\-]+==[\w.\-+]+", x) for x in lignes)
    verrou = dict(x.split("==") for x in lignes)
    for x in (RACINE / "requirements_moteur.txt").read_text(encoding="utf-8").splitlines():
        if x and x[0] != "#":
            assert verrou[x.split("==")[0]] == x.split("==")[1]
