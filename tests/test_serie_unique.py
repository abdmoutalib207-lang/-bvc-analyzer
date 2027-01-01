"""Un titre, une série : TGCC était compté deux fois par son ancien code TGC (ERRORS.md, famille 66)."""
import itertools
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE), str(RACINE / "pipeline")]
CANDLES = RACINE / "pipeline" / "candles"


def copies(series: dict) -> list:
    """Paires dont les séances échangées ont presque toutes la même clôture.

    Deux titres distincts se croisent parfois au centime ; une copie, elle, l'est
    sur toute la période commune. Seuil : 30 séances communes, 90 % d'égales."""
    out = []
    for a, b in itertools.combinations(sorted(series), 2):
        communes = series[a].keys() & series[b].keys()
        if len(communes) >= 30:
            egales = sum(series[a][d] == series[b][d] for d in communes)
            if egales >= .9 * len(communes):
                out.append((a, b, egales))
    return out


def test_aucune_serie_n_est_la_copie_d_une_autre():
    series = {p.stem: {x["d"]: x["c"] for x in json.loads(p.read_text(encoding="utf-8")) if x.get("v")}
              for p in CANDLES.glob("*.json")}
    assert len(series) > 70
    assert copies(series) == []


def test_la_copie_archivee_est_bien_vue():
    """Contre-épreuve : le fichier retiré remis à côté de TGCC est détecté."""
    lire = lambda p: {x["d"]: x["c"] for x in json.loads(p.read_text(encoding="utf-8")) if x.get("v")}  # noqa: E731
    tgc = lire(RACINE / "archive/donnees/TGC_bougies_jusqu_au_2026-05-12.json")
    assert [c[:2] for c in copies({"TGC": tgc, "TGCC": lire(CANDLES / "TGCC.json")})] == [("TGC", "TGCC")]


def test_l_ancien_code_ne_peut_pas_revenir(tmp_path):
    """data/historique/TGC.xlsx existe toujours : le collecteur ne doit plus en faire un titre."""
    import collect_history_bvcscrap as c
    assert (RACINE / "data/historique/TGC.xlsx").exists()
    noms = c.tickers_des_exports()
    assert "TGC" not in noms and len(noms) > 40
    for n in ("TGC", "TGCC", "ATW"):
        (tmp_path / f"{n}.xlsx").touch()
    assert c.tickers_des_exports(tmp_path) == {"TGCC", "ATW"}
    cache = json.loads((RACINE / "pipeline/historical_data.json").read_text(encoding="utf-8"))
    assert "TGC" not in cache and "TGCC" in cache
