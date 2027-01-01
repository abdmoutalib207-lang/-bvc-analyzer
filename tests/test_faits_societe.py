"""Stokvis, 28/12/2026 : sa fiche écrivait « À savoir · rien de particulier » alors
que ses fonds propres sont négatifs. Le fait se lit désormais en tête de fiche."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

import bvc_config as C
from pipeline import fiche_comptes as F

RACINE = Path(__file__).resolve().parent.parent
JS = (RACINE / "fiche_essentiel.js").read_text(encoding="utf-8")
DOSSIERS = RACINE / "datasets" / "etats_financiers"


def _derniers_fonds_propres(ticker):
    d = json.loads((DOSSIERS / f"{ticker}.json").read_text(encoding="utf-8"))
    lus = [(p.get("cloture") or k, c["valeur_mdh"]) for k, p in d["periodes"].items()
           for c in [(p.get("donnees") or {}).get("capitaux_propres_part_groupe") or {}]
           if c.get("valeur_mdh") is not None]
    return max(lus) if lus else None


def test_stokvis_ne_dit_plus_rien_de_particulier():
    titres = [f["titre"] for f in F.a_savoir("STK", {}, "2026-12-28") if f.get("en_tete")]
    assert titres[0] == "Fonds propres négatifs : −135,3 MDH au 30/06/2026"
    assert len(titres) == 3


def test_cartier_saada_dit_que_les_commissaires_n_ont_pas_conclu():
    titres = [f["titre"] for f in F.a_savoir("CAR", {}, "2026-12-31") if f.get("en_tete")]
    assert titres[0] == "Comptes au 30/09/2026 : les commissaires aux comptes n'ont pas pu conclure"
    assert len(titres) == 3 and "88,6 MDH" in titres[1]


def test_chaque_fait_est_date_source_et_a_jour():
    for t, faits in C.FAITS_SOCIETE.items():
        for f in faits:
            assert f["date"] and f["url"].startswith("https://www.ammc.ma/") and f["pages"] and len(f["sha256"]) == 64
            assert f["citations"], (t, f["titre"])
            if "fonds_propres_mdh" in f:      # un dépôt plus récent oblige à relire le fait
                au, valeur = _derniers_fonds_propres(t)
                assert (au, round(valeur, 3)) == (f["date"], f["fonds_propres_mdh"]), t


def test_des_fonds_propres_negatifs_sont_toujours_dits():
    """Le cas général : aucun titre à fonds propres négatifs sans le dire sur sa fiche."""
    s1 = F.charger()["s1"]
    negatifs = []
    for p in sorted(DOSSIERS.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(d.get("periodes"), dict):
            continue
        dernier = _derniers_fonds_propres(d["ticker"])
        if not dernier or dernier[1] >= 0:
            continue
        negatifs.append(d["ticker"])
        dits = [f["titre"] for f in F.a_savoir(d["ticker"], {})] + [
            r["texte"] for r in F.comptes_s1(d["ticker"], s1["titres"].get(d["ticker"]))["reserves"]]
        assert any("propres négatifs" in x for x in dits), d["ticker"]
    assert "STK" in negatifs


@pytest.mark.skipif(shutil.which("node") is None, reason="Node absent")
def test_le_fait_est_en_tete_de_fiche():
    r = {"a_savoir": F.a_savoir("STK", {}, "2026-12-28"), "_meta": {}}
    debut, fin = JS.index("function feAvis(r)"), JS.index("/* La place dans le secteur")
    prog = f"const feDate=x=>x;{JS[debut:fin]}console.log(JSON.stringify(feAvis({json.dumps(r)})))"
    avis = json.loads(subprocess.run(["node", "-e", prog], capture_output=True, text=True, check=True).stdout)
    assert [a["cle"] for a in avis] == ["situation"] * 3
    assert "−135,3 MDH" in avis[0]["t"] and avis[0]["page"] == 3
