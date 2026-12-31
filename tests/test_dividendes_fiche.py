"""Dividendes versés, sur la fiche (31/12/2026).

Aradei affichait 5,4 % de rendement sans dire que 17,29 DH sur 23 sont
exceptionnels. Ces tests gardent : le fichier publié suit ses deux relevés, la
part exceptionnelle est celle de la pièce, et l'écran ne dit rien de plus.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from pipeline import dividendes_publies as dp

RACINE = Path(__file__).resolve().parent.parent
JS = (RACINE / "fiche_essentiel.js").read_text(encoding="utf-8")
PUB = json.loads(dp.SORTIE.read_text(encoding="utf-8"))
BPA = json.loads((RACINE / "bpa.json").read_text(encoding="utf-8"))
TITRES = {t["symbol"]: t for t in json.loads((RACINE / "data.json").read_text(encoding="utf-8"))["tickers"]}
NODE = shutil.which("node")


def _versements(titre, jour="2026-12-31"):
    fonction = re.search(r"function feVersements\(V, jour\) \{.*?\n\}", JS, re.S).group(0)
    v = {**PUB["titres"][titre], "annees": PUB["annees"]} if isinstance(titre, str) else titre
    r = subprocess.run([NODE, "-e", f"{fonction}\nconsole.log(JSON.stringify(feVersements({json.dumps(v)},{json.dumps(jour)})))"],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_le_fichier_publie_suit_ses_releves():
    assert dp.SORTIE.read_text(encoding="utf-8") == dp.texte(dp.construire()), \
        "à régénérer : python3 pipeline/dividendes_publies.py"


def test_le_rendement_affiche_porte_sur_les_versements_du_tableau():
    vus = 0
    for t, v in PUB["titres"].items():
        dh = TITRES[t].get("div_dh")
        if dh is None:
            assert "note" in v, t           # Ennakl : la raison est écrite
            continue
        annee = str(BPA[t]["dividende_piece"]["exercice"] + 1)
        somme = sum(x["m"] for x in v["l"] if x["d"][:4] == annee)
        assert abs(somme - dh) < 0.006, (t, somme, dh)
        vus += 1
    assert vus >= 70


def test_toute_part_exceptionnelle_de_la_piece_est_dite():
    for t in TITRES:
        e = ((BPA.get(t) or {}).get("dividende_piece") or {}).get("exceptionnel") or 0
        if e:
            v = PUB["titres"][t]
            assert v["dernier"]["e"] == e and v["dernier"]["url"].startswith("https://www.ammc.ma/") if "dernier" in v \
                else v["note"]["court"], t
    d = PUB["titres"]["ARD"]["dernier"]
    assert (d["o"], d["e"]) == (5.71, 17.29)


def test_un_desaccord_entre_calendrier_et_piece_arrete_la_generation(tmp_path):
    for f in ("datasets/dividendes_bvc.json", "bpa.json", "data.json"):
        (tmp_path / f).parent.mkdir(exist_ok=True)
        (tmp_path / f).write_text((RACINE / f).read_text(encoding="utf-8"), encoding="utf-8")
    b = json.loads((tmp_path / "bpa.json").read_text(encoding="utf-8"))
    b["ARD"]["dividende_piece"]["exceptionnel"] = 0
    (tmp_path / "bpa.json").write_text(json.dumps(b), encoding="utf-8")
    with pytest.raises(ValueError, match="ARD"):
        dp.construire(tmp_path)


def test_une_societe_sans_versement_etabli_n_est_pas_dite_sans_versement():
    # Entrées en bourse récentes, titres sans comptes : aucun constat possible.
    for t in ("LBG", "WTC", "NRJ", "LPH", "T2S", "IBM", "DLM", "DIS"):
        assert t not in PUB["titres"], t


@pytest.mark.skipif(not NODE, reason="node absent")
def test_le_tableau_total_annee_vide_et_versement_a_venir():
    ard = _versements("ARD")
    assert [x["total"] for x in ard if "total" in x] == [23.0, 22.0, 20.47]
    assert ard[0]["d"][:4] == "2026"
    adh = _versements("ADH")
    assert [(x["an"], x.get("vide", False)) for x in adh] == [("2026", True), ("2025", False), ("2024", True)]
    assert [x["annonce"] for x in _versements("IMI", "2026-12-20") if "d" in x][:2] == [True, False]


def test_la_fiche_dit_la_part_exceptionnelle_et_ses_limites():
    assert "fePart(exc.e)" in JS and "Sans l'exceptionnel" in JS
    assert "Un dividende annoncé depuis n'y figure pas." in JS
    assert "rien au calendrier de la Bourse" in JS


@pytest.mark.skipif(not NODE, reason="node absent")
def test_le_singulier_sous_deux_dirhams():
    # Cosumar : 1 DH exceptionnel ; la fiche écrivait « dont 1 exceptionnels ».
    part = re.search(r"const fePart = .*;", JS).group(0)
    dh = re.search(r"const feDH = .*;", JS).group(0)
    dernier = {t: PUB["titres"][t]["dernier"]["e"] for t in ("CSR", "SBS", "ARD")}
    r = subprocess.run([NODE, "-e", f"const fmt=n=>n.toFixed(2);{part}{dh}"
                        f"console.log(JSON.stringify({json.dumps(list(dernier.values()))}.map(fePart)))"],
                       capture_output=True, text=True, timeout=30)
    assert json.loads(r.stdout) == ["dont 1 exceptionnel", "dont 20 exceptionnels", "dont 17,29 exceptionnels"], r.stderr
