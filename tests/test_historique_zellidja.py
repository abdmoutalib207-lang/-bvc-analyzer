"""Historique de Zellidja (ZLD), corrigé sur le relevé de l'opérateur du 26/12/2026.

Attendus recopiés du relevé transmis, pas relus dans le document qu'ils contrôlent.
"""
import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from pipeline import seances_ajoutees as sa  # noqa: E402
from pipeline.candle_write_policy import appliquer_corrections_avant_ecriture  # noqa: E402

SERIE = json.loads((RACINE / "pipeline" / "candles" / "ZLD.json").read_text(encoding="utf-8"))
PAR_DATE = {b["d"]: b for b in SERIE}
CLOTURES = {
    "2026-06-24": (214, 0), "2026-06-25": (214, 0), "2026-06-26": (214, 0), "2026-06-29": (201.20, 1),
    "2026-06-30": (201.20, 30), "2026-07-01": (201.20, 11), "2026-07-02": (201.20, 0), "2026-07-03": (189.15, 41),
    "2026-07-06": (191, 4), "2026-07-10": (179.55, 2), "2026-07-17": (180, 5), "2026-07-21": (180, 9),
    "2026-07-23": (185, 41), "2026-07-24": (203.45, 58), "2026-07-27": (216, 517), "2026-07-28": (229.70, 392),
    "2026-07-29": (243, 180), "2026-07-31": (267.25, 367), "2026-08-03": (293.95, 523), "2026-08-04": (323, 442),
    "2026-08-05": (338, 956), "2026-08-06": (360, 1056)}
SANS_TRANSACTION = [f"2026-06-{j:02d}" for j in (5, 8, 10, 11, 12, 18, 23, 24, 25, 26)] + \
    [f"2026-07-{j:02d}" for j in (2, 7, 8, 9, 13, 14, 15, 16, 20, 22)] + ["2026-09-28"]


def test_clotures_et_titres_echanges_du_releve():
    assert {d: (PAR_DATE[d]["c"], PAR_DATE[d]["v"]) for d in CLOTURES} == CLOTURES


@pytest.mark.parametrize("d", SANS_TRANSACTION)
def test_sans_transaction_le_dernier_cours_traite_et_un_volume_nul(d):
    b = PAR_DATE[d]
    veille = SERIE[SERIE.index(b) - 1]
    assert b["v"] == 0 and {b[k] for k in "ohlc"} == {veille["c"]}


def test_aucune_seance_ne_depasse_dix_pour_cent():
    vus = [x for x in SERIE if x["d"] <= "2026-09-30"]
    for a, b in zip(vus, vus[1:]):
        assert all(abs(b[k] / a["c"] - 1) <= 0.1001 for k in "ohlc"), (a, b)


def test_plus_bas_de_l_ete():
    assert min(b["l"] for b in SERIE if b["d"] <= "2026-12-22") == 164.0


def _avant():
    from pipeline.corrections_acceptees import charger
    anciens = {x["d"]: x["remplace"] for x in charger("ZLD")["lignes"]}
    return [{**b, **anciens.get(b["d"], {})} for b in sa.sans_ajouts("ZLD", SERIE)]


def test_une_serie_revenue_a_l_ancien_etat_est_recorrigee_et_recompletee():
    avant = _avant()
    assert len(avant) == len(SERIE) - 3
    out, r = appliquer_corrections_avant_ecriture("ZLD", avant)
    assert out == SERIE and r["refus"] == []
    assert r["seances_ajoutees"] == ["2026-06-30", "2026-07-01", "2026-07-02"]
    encore, r2 = appliquer_corrections_avant_ecriture("ZLD", out)
    assert encore == SERIE and r2["seances_ajoutees"] == [] and r2["corrections"] == 0


def _dossier(tmp_path, d="2026-01-06", ticker="ZZZ"):
    (tmp_path / "ZZZ.json").write_text(json.dumps({"ticker": ticker, "lignes": [
        {"d": d, "ajoutee": {"o": 1.0, "h": 1.0, "l": 1.0, "c": 1.0, "v": 3}}]}), encoding="utf-8")
    return tmp_path


def _b(d, c=1.0, v=1):
    return {"d": d, "o": c, "h": c, "l": c, "c": c, "v": v}


def test_ajout_refuse_ou_ignore(tmp_path):
    bords = [_b("2026-01-05"), _b("2026-01-07")]
    dos = _dossier(tmp_path)
    assert [b["d"] for b in sa.appliquer("ZZZ", bords, dos)[0]] == ["2026-01-05", "2026-01-06", "2026-01-07"]
    # Séance déjà là avec d'autres valeurs : refus, rien n'est écrasé.
    serie = [bords[0], _b("2026-01-06", 2.0), bords[1]]
    out, r = sa.appliquer("ZZZ", serie, dos)
    assert out == serie and r["refus"][0]["seance"] == "2026-01-06"
    # Séance annulée, ou hors de l'intérieur de la série : jamais insérée.
    assert sa.appliquer("ZZZ", bords, dos, exclues={"2026-01-06"})[0] == bords
    assert sa.appliquer("ZZZ", bords, _dossier(tmp_path, "2026-01-08"))[0] == bords
    with pytest.raises(ValueError):
        sa.appliquer("ZZZ", bords, _dossier(tmp_path, ticker="YYY"))


def test_un_ajout_refuse_interdit_l_ecriture():
    faux = [dict(b, c=1.0) if b["d"] == "2026-06-30" else b for b in SERIE]
    _, r = appliquer_corrections_avant_ecriture("ZLD", faux)
    assert [x["seance"] for x in r["refus"]] == ["2026-06-30"]
