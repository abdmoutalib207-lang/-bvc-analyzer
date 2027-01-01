"""Les deux collecteurs d'historique ne partent plus seuls, et un lancement à la main est gardé.

Mesuré sur leurs 17 derniers commits (20/11 → 31/12/2026) : aucune bougie, aucun indicateur
changé, seulement l'horodatage du cache. Le risque restait : un volume en dirhams pris pour
des titres, et des dates fabriquées quand la source n'en donne pas.
"""
import sys
import types
from pathlib import Path

import pandas as pd
import pytest
import yaml

RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE), str(RACINE / "pipeline")]

from garde_lancement_manuel import comparer  # noqa: E402

ROBOTS = {"update_candles.yml": "Commit candles si modifiées",
          "fetch_historical_data.yml": "Commit and push results"}


@pytest.mark.parametrize("fichier,commit", ROBOTS.items())
def test_a_la_main_seulement_et_publication_demandee(fichier, commit):
    d = yaml.safe_load((RACINE / ".github/workflows" / fichier).read_text(encoding="utf-8"))
    on = d.get("on") or d.get(True)
    assert set(on) == {"workflow_dispatch"}
    assert on["workflow_dispatch"]["inputs"]["ecrire"]["default"] is False
    etapes = next(iter(d["jobs"].values()))["steps"]
    noms = [e.get("name") for e in etapes]
    garde, pousse = noms.index("Garde du lancement à la main"), noms.index(commit)
    assert garde < pousse and etapes[garde]["shell"] == "bash"
    assert "inputs.ecrire" in etapes[pousse]["if"]
    assert [e["name"] for e in etapes if "git push" in e.get("run", "")] == [commit]


B = {"d": "2026-12-30", "o": 10, "h": 11, "l": 9, "c": 10, "v": 500}


@pytest.mark.parametrize("apres,n_refus", [
    ([B], 0),
    ([B, dict(B, d="2026-12-31")], 0),                  # séance connue
    ([B, dict(B, d="2027-01-01")], 1),                  # jour férié : date fabriquée
    ([], 1),                                            # séance retirée
    ([dict(B, v=5000)], 1),                             # volume remplacé
    ([dict(B, v=0)], 1),                                # volume effacé
    ([dict(B, h=12)], 0),                               # extrême complété : listé, pas refusé
])
def test_la_garde(apres, n_refus):
    changes, refus = comparer("T00", [B], apres, {"2026-12-30", "2026-12-31"})
    assert len(refus) == n_refus
    assert apres == [B] or changes or refus


def _source(monkeypatch, df):
    monkeypatch.setitem(sys.modules, "BVCscrap", types.SimpleNamespace(loadata=lambda *a, **k: df))
    import collect_history_bvcscrap as c
    return c.fetch_bvcscrap_extension("X", pd.Timestamp("2026-12-01"))


def test_sans_date_aucune_seance(monkeypatch):
    assert _source(monkeypatch, pd.DataFrame({"Value": [10.0, 11.0]}).rename_axis("n")).empty


@pytest.mark.parametrize("colonne,attendu", [
    ("Titres Échangés", 300), ("Volume", 0), ("Volume (MAD)", 0)])
def test_un_montant_n_est_pas_un_nombre_de_titres(monkeypatch, colonne, attendu):
    df = pd.DataFrame({"Value": [10.0], colonne: [300]}, index=pd.Index(["30/12/2026"], name="Date"))
    r = _source(monkeypatch, df)
    assert list(r["volume"]) == [attendu] and str(r["date"][0])[:10] == "2026-12-30"


def test_le_volume_de_medias24_reste_inconnu(monkeypatch):
    import generate_candles as g
    recs = [{"date": f"2026-12-{j}", "value": 10, "volume": 99999} for j in (24, 25, 28, 29, 30)]
    rep = types.SimpleNamespace(status_code=200, text="x" * 50, json=lambda: {"result": recs})
    monkeypatch.setattr(g.requests, "get", lambda *a, **k: rep)
    df = g._med_history("MA0000000000")
    assert len(df) == 5 and set(df["v"]) == {0}
