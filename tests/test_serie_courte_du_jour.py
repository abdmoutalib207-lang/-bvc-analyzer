"""Une série de moins de 20 bougies reste « trop courte », bougie du jour ou pas.

29/12/2026. Watec, introduite le 24/12, était publiée « lisible » avec une
confiance de 4 par chaque passage qui lui ajoutait une bougie, et « historique
trop court », confiance 2, par le suivant : la série du jour entrait dans le cache
du moteur sans le contrôle de longueur. LBG (10 séances) faisait de même.
"""
import json
import re
from pathlib import Path

import pytest

import update_data as U
from pipeline.technique_fiable import motif_serie_courte, technique_non_fiable

RACINE = Path(__file__).resolve().parent.parent


def _serie(n):
    return [{"d": f"2026-12-{i + 1:02d}", "o": 270.0, "h": 275.0, "l": 268.0, "c": 271.0, "v": 90_000}
            for i in range(n)]


def _motif(longues, courtes, sym="WTC"):
    """L'expression du moteur, écrite au même endroit pour les deux cas."""
    return ((motif_serie_courte(courtes.get(sym)) if longues.get(sym) is None else None)
            or technique_non_fiable(longues.get(sym)))


@pytest.mark.parametrize("fichier,du_jour", [(3, 4), (4, 4), (18, 19)])
def test_la_bougie_du_jour_ne_rend_pas_lisible_une_serie_courte(fichier, du_jour):
    longues, courtes = {}, {}
    U._ranger_serie("WTC", _serie(fichier), longues, courtes)
    U._ranger_serie("WTC", _serie(du_jour), longues, courtes)       # la série du jour remplace
    assert longues == {} and len(courtes["WTC"]) == du_jour
    motif = _motif(longues, courtes)
    assert motif["motif"].startswith(f"historique trop court : {du_jour} séances")
    # Le passage suivant relit le fichier, sans bougie nouvelle : même réponse.
    l2, c2 = {}, {}
    U._ranger_serie("WTC", _serie(du_jour), l2, c2)
    assert _motif(l2, c2) == motif


def test_la_vingtieme_bougie_fait_passer_la_serie_du_bon_cote():
    longues, courtes = {}, {}
    U._ranger_serie("WTC", _serie(19), longues, courtes)
    U._ranger_serie("WTC", _serie(20), longues, courtes)
    assert len(longues["WTC"]) == 20 and courtes == {}               # jamais des deux côtés
    assert _motif(longues, courtes) is None


def test_le_score_lit_la_bougie_du_jour_meme_sur_une_serie_courte():
    """Rejeu du 29/12/2026 : le score descriptif relisait le fichier de la veille, son
    motif devenait « cours en désaccord », et la garde bloquait toute publication."""
    from pipeline import score_descriptif as sd
    longues, courtes = {}, {}
    jour = _serie(3) + [{"d": "2026-12-04", "o": 271.0, "h": 279.0, "l": 270.0, "c": 278.0, "v": 90_000}]
    U._ranger_serie("WTC", _serie(3), longues, courtes)              # le fichier, sans la séance du jour
    U._ranger_serie("WTC", jour, longues, courtes)
    lues = U._serie_entiere("WTC", longues, courtes)
    assert lues == jour
    titre = {"symbol": "WTC", "price": 278.0, "_meta": {"prix_asof": "2026-12-04", "stale": False}}
    assert "désaccord" not in sd.score_titre(titre, lues)["motif"]
    assert "désaccord" in sd.score_titre(titre, _serie(3))["motif"]   # contrôle négatif
    U._ranger_serie("WTC", _serie(20), longues, courtes)
    assert len(U._serie_entiere("WTC", longues, courtes)) == 20
    assert U._serie_entiere("XXX", longues, courtes) == []


def test_controle_negatif_l_ancien_rangement_donnait_un_titre_lisible():
    import pandas as pd
    assert _motif({"WTC": pd.DataFrame(_serie(4))}, {}) is None


def test_toutes_les_entrees_du_cache_passent_par_la_fonction():
    src = (RACINE / "update_data.py").read_text(encoding="utf-8")
    assert not re.search(r"(_candles_cache|_series_courtes)\[[^\]]+\] *=", src)
    assert src.count("_ranger_serie(_sym,") == 2


def test_les_titres_courts_publies_le_disent():
    """Sur data.json : une série courte n'est jamais publiée comme lisible."""
    vus = 0
    for t in json.loads((RACINE / "data.json").read_text(encoding="utf-8"))["tickers"]:
        f = RACINE / "pipeline" / "candles" / f"{t['symbol']}.json"
        b = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        if 0 < len(b) < U.SEANCES_MIN_SERIE and not t["_meta"].get("suspendu"):
            assert (t.get("technique_neutralise") or {}).get("motif", "").startswith("historique trop court"), t["symbol"]
            vus += 1
    if not vus:
        pytest.skip("aucune série courte aujourd'hui")
