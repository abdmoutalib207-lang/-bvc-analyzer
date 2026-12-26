"""Audit du 26/12/2026, lot 4 : les erreurs injectées par l'audit doivent être vues."""
import copy
import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
from pipeline.recoupements import ecarts_masi, ecarts_ratios, refaire  # noqa: E402


@pytest.fixture(scope="module")
def data():
    return json.loads((RACINE / "data.json").read_text(encoding="utf-8"))


def test_masi_fausse_de_un_pour_cent_est_vu(data):
    m = copy.deepcopy(data["masi"])
    assert ecarts_masi(m) == []
    m["value"] *= 1.01
    assert ecarts_masi(m)


def test_masi_sans_veille_ne_passe_pas_en_silence():
    assert ecarts_masi({"value": 16000}) and ecarts_masi(None)


def test_akdital_virgule_decalee_est_vue(data):
    ts = copy.deepcopy(data["tickers"])
    r = next(t for t in ts if t["symbol"] == "AKD")["ratios_publies"]["dette_nette_ebitda"]
    r["valeur"] = round(r["valeur"] / 10, 2)
    _, ecarts = ecarts_ratios(ts)
    assert len(ecarts) == 1 and ecarts[0].startswith("AKD dette_nette_ebitda")


@pytest.mark.parametrize("formule,attendu", [
    ("554 ÷ 2638.919", 0.2099), ("-752.628 ÷ 3192.0", -0.2358),
    ("781.261 ÷ (388.402 + 248.512 − 254.078)", 2.0407),
    ("5362.624 ÷ (287240.813 + 298800.863) / 2 (MMAD) — coût", 0.0183),
    ("(6968.0 + 2482.0 − 4117.0) ÷ 19409.0 (MMAD)", 0.2748),
    ("17610 (MMAD) — dette nette publiée", None), (None, None), ("1 ÷ 0", None),
])
def test_refaire(formule, attendu):
    v = refaire(formule)
    assert v is None if attendu is None else v == pytest.approx(attendu, abs=1e-4)


def test_actions_et_paquets_verrouilles():
    """Un paquet tiers ne change pas sous nos pieds : version écrite, action à secrets figée au commit."""
    mail = (RACINE / ".github/workflows/bulletin_mail.yml").read_text(encoding="utf-8")
    assert "dawidd6/action-send-mail@v" not in mail and "action-send-mail@4226df7daafa6fc901a43789c49bf7ab309066e7" in mail
    assert "pip install -r requirements_moteur.txt" in (RACINE / ".github/workflows/update_bvc.yml").read_text(encoding="utf-8")
    lignes = [x for x in (RACINE / "requirements_moteur.txt").read_text(encoding="utf-8").splitlines() if x and x[0] != "#"]
    assert {x.split("==")[0] for x in lignes} == {"requests", "numpy", "pandas"} and all("==" in x for x in lignes)
