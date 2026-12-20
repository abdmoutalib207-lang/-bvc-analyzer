"""Un MASI daté d'un jour sans séance n'entre ni dans l'arbitrage ni dans les
historiques.

Le 20/12/2026, au passage manuel du dimanche, CDG servait `DateCotation` au
samedi 19/12 (cours 16 186,88, +0,21 %, largeur et montant copiés du 18). La
date a gagné l'arbitrage contre IDBourse (18/12), la ligne s'est inscrite dans
`marche_history` et le faux MASI a été publié (commit 2e99e5a, PR #440).
"""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

import update_data  # noqa: E402


def _ligne(date):
    # Champs du 20/12 tels qu'enregistrés par erreur sous le 19/12.
    return {"Cours": "16186.8796", "VariationP": "0.21", "CoursVeille": "16153.3638",
            "NbrTransaction": "74", "DateCotation": f"{date} 08:03:00"}


def _brancher(monkeypatch, date):
    appels = []
    import pipeline.marche_history as mh
    monkeypatch.setattr(mh, "enregistrer", lambda ligne, asof: appels.append(asof) or True)
    monkeypatch.setattr(update_data, "_ligne_indice_cdg", lambda code: _ligne(date))
    # La redatation par le contenu n'est pas en cause ici : la date venait de CDG.
    monkeypatch.setattr(update_data, "_dater_synthese_par_son_contenu",
                        lambda ligne, asof: asof)
    monkeypatch.setattr(update_data, "ECRITURE_AUTORISEE", True)
    return appels


def test_samedi_19_12_ecarte_avant_toute_ecriture(monkeypatch):
    appels = _brancher(monkeypatch, "19/12/2026")
    assert update_data.fetch_masi_cdg() is None
    assert appels == []


def test_dimanche_et_ferie_fixe_ecartes(monkeypatch):
    for date in ("20/12/2026", "11/01/2027"):  # dimanche ; Manifeste de l'indépendance
        appels = _brancher(monkeypatch, date)
        assert update_data.fetch_masi_cdg() is None, date
        assert appels == [], date


def test_jour_de_seance_conserve(monkeypatch):
    appels = _brancher(monkeypatch, "18/12/2026")
    r = update_data.fetch_masi_cdg()
    assert r and r["asof"] == "2026-12-18" and appels == ["2026-12-18"]


def test_arbitrage_ne_retient_pas_un_samedi_quand_cdg_est_ecartee():
    idb = {"value": 16153.3638, "chg": -0.08, "asof": "2026-12-18", "stale": False}
    assert update_data._arbitrer_masi(None, idb, "2026-12-18") == idb


def test_jour_sans_seance():
    assert update_data._jour_sans_seance("2026-12-19")
    assert update_data._jour_sans_seance("2026-12-20")
    assert not update_data._jour_sans_seance("2026-12-18")
    assert not update_data._jour_sans_seance("")
    assert not update_data._jour_sans_seance(None)


# ── MASI 20 — même défaut, relevé au passage du 20/12 à 21h01 ────────────────

def _brancher_m20(monkeypatch, date, precedent):
    import json as _json
    monkeypatch.setattr(update_data, "_ligne_indice_cdg", lambda code: {
        "Cours": "1196.0094", "VariationP": "-0.14", "DateCotation": f"{date} 08:03:00",
        "Libelle": "MASI 20"})
    monkeypatch.setattr(update_data, "_masi20_precedent", lambda chemin=None: precedent)
    return _json


def test_masi20_samedi_reconduit_le_dernier_publie(monkeypatch):
    prec = {"value": 1197.7136, "change_pct": -0.26, "asof": "2026-12-18", "libelle": "MASI 20"}
    _brancher_m20(monkeypatch, "19/12/2026", prec)
    assert update_data.fetch_masi20() == prec


def test_masi20_jour_de_seance_garde_la_ligne(monkeypatch):
    _brancher_m20(monkeypatch, "18/12/2026", None)
    r = update_data.fetch_masi20()
    assert r["asof"] == "2026-12-18" and r["value"] == 1196.0094


def test_masi20_precedent_refuse_une_date_sans_seance(tmp_path):
    import json as _json
    f = tmp_path / "data.json"
    f.write_text(_json.dumps({"masi20": {"value": 1, "asof": "2026-12-19"}}), encoding="utf-8")
    assert update_data._masi20_precedent(f) is None
    f.write_text(_json.dumps({"masi20": {"value": 1, "asof": "2026-12-18"}}), encoding="utf-8")
    assert update_data._masi20_precedent(f)["asof"] == "2026-12-18"


def test_le_masi20_publie_n_est_pas_date_d_un_jour_sans_seance():
    import json as _json
    m = _json.loads((RACINE / "data.json").read_text(encoding="utf-8")).get("masi20") or {}
    assert not m.get("asof") or not update_data._jour_sans_seance(m["asof"])
