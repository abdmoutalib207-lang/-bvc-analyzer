"""Champs de bougies corrigés au bulletin de la cote (27/12/2026)."""
import csv
import hashlib
import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from bvc_config import ISIN_MAP  # noqa: E402
from pipeline import corrections_bulletin as CB  # noqa: E402
from pipeline.candle_write_policy import appliquer_corrections_avant_ecriture  # noqa: E402

DOC = json.loads(CB.REGISTRE.read_text(encoding="utf-8"))


def _serie(t):
    return json.loads((RACINE / "pipeline" / "candles" / f"{t}.json").read_text(encoding="utf-8"))


def test_chaque_ligne_se_retrouve_dans_la_piece():
    f = RACINE / DOC["source"]["fichier"]
    assert hashlib.sha256(f.read_bytes()).hexdigest() == DOC["source"]["sha256"]
    lu = {(r["seance"], r["titre"], r["champ"]): r
          for r in csv.DictReader(f.read_text(encoding="utf-8").splitlines(), delimiter=";")}
    assert len(DOC["lignes"]) == 60 and len(lu) == 79     # les 19 ouvertures : lot suivant
    for x in DOC["lignes"]:
        r = lu[(x["d"], x["titre"], x["champ"])]
        assert float(r["bulletin_valeur"]) == x["corrige"] and float(r["publie_avant"]) == x["remplace"]
        assert r["isin"] == ISIN_MAP[x["titre"]] and len(r["sha256_pdf"]) == 64
        assert (x["corrige"] == 0) == (x["statut_bourse"] == "NT")


def test_la_serie_publiee_porte_les_corrections_et_reste_coherente():
    for t in CB.titres():
        s = _serie(t)
        out, r = CB.appliquer(t, s)
        assert out == s and not r["refus"] and not r["seances_absentes"], (t, r)
        jours = {x["d"] for x in CB.lignes(t)}
        for b in s:
            if b["d"] in jours:
                assert b["l"] <= min(b["o"], b["c"]) <= max(b["o"], b["c"]) <= b["h"], (t, b)


def test_un_import_qui_ramene_l_ancienne_valeur_est_recorrige():
    avant, _ = CB.appliquer("PPM", _serie("PPM"), retablir=True)
    assert avant != _serie("PPM")
    out, rapport = appliquer_corrections_avant_ecriture("PPM", avant)
    assert out == _serie("PPM") and rapport["champs_corriges_au_bulletin"] == 5


def test_une_troisieme_valeur_est_refusee():
    s = [{**b, "v": 999} if b["d"] == "2026-09-22" else b for b in _serie("PPM")]
    out, r = CB.appliquer("PPM", s)
    assert len(r["refus"]) == 1 and out == s
    assert appliquer_corrections_avant_ecriture("PPM", s)[1]["refus"]


def test_la_cloture_n_est_jamais_corrigeable_ici(tmp_path):
    f = tmp_path / "r.json"
    f.write_text(json.dumps({"lignes": [{"titre": "PPM", "d": "2026-09-22", "champ": "c",
                                         "remplace": 1, "corrige": 2}]}), encoding="utf-8")
    with pytest.raises(ValueError):
        CB.appliquer("PPM", _serie("PPM"), registre=f)
