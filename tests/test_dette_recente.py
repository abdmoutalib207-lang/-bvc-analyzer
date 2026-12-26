"""Audit du 26/12/2026, lot 3 : une alerte de dette dit la date de ses comptes."""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
from pipeline.dette_recente import annexer_dette_recente, derniere_dette_publiee  # noqa: E402

T3 = {"fin_periode": "2026-09-30", "soldes": [{"cle": "endettement_net", "unite": "MDH", "valeur": 3831.4}]}


def _titre(**kw):
    return {"symbol": "XXX", "alertes": {"evaluable": True, "liste": [], "non_evalues": []},
            "ratios_publies": {"dette_nette_ebitda": {"valeur": 0.21, "date": "2025-12-31"}}, **kw}


def test_la_dette_publiee_depuis_est_annexee_sans_toucher_au_ratio(tmp_path):
    t = _titre(trimestre=T3)
    assert annexer_dette_recente([t], tmp_path) == 1
    assert t["alertes"]["dette_comptes_au"] == "2025-12-31"
    assert t["alertes"]["dette_recente"] == {"date": "2026-09-30", "valeur_mdh": 3831.4}
    assert t["ratios_publies"]["dette_nette_ebitda"]["valeur"] == 0.21


def test_rien_de_plus_recent_rien_a_dire(tmp_path):
    t = _titre()
    annexer_dette_recente([t], tmp_path)
    assert t["alertes"]["dette_recente"] is None


def test_ratio_non_evalue_pas_de_date(tmp_path):
    t = _titre(trimestre=T3)
    t["alertes"]["non_evalues"] = ["dette nette / EBITDA"]
    assert annexer_dette_recente([t], tmp_path) == 0 and "dette_comptes_au" not in t["alertes"]


def test_unite_etrangere_ecartee():
    assert derniere_dette_publiee(None, {"fin_periode": "2026-09-30", "soldes": [
        {"cle": "endettement_net", "unite": "MTND", "valeur": 5}]}) is None


def test_annexe_datee_sur_un_titre_fige(tmp_path):
    """TGCC tel que publié le 25/12/2026 : ratio au 30/06, dette au 30/09."""
    t = {"symbol": "TGCC", "alertes": {"evaluable": True}, "ratios_publies": {"dette_nette_ebitda": {
        "valeur": 0.8, "date": "2026-06-30"}},
        "trimestre": {"fin_periode": "2026-09-30", "soldes": [
            {"cle": "endettement_net", "unite": "MDH", "valeur": 3831}]}}
    assert annexer_dette_recente([t], tmp_path) == 1
    assert t["alertes"]["dette_comptes_au"] == "2026-06-30"
    assert t["alertes"]["dette_recente"] == {"date": "2026-09-30", "valeur_mdh": 3831}


def test_l_ecran_ne_dit_plus_aucune_sans_la_date():
    src = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    assert "aucune sur les comptes au ${dateFr(a.dette_comptes_au)}" in src
    assert src.count("<DetteDepuis a=") == 2


def test_risma_filiale_acquise_comptee_douze_mois_pas_dix_huit():
    """Contre-lecture du 26/12/2026 : exercice 2025 avec CMG sur 12 mois, donc S1 2025 pro forma (296), pas publié (246)."""
    f = json.loads((RACINE / "fondamentaux.json").read_text(encoding="utf-8"))
    r = (f.get("titres") or f)["RIS"]["ratios_publies"]["dette_nette_ebitda"]
    assert r["date"] != "2026-06-30" or r["valeur"] == 1.48
