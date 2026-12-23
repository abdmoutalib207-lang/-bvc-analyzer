"""Le calendrier annuel publié par la Bourse (avis AV-2026-151, année 2027).

Une fête « mobile à un jour près » dit quelle séance attendre ; elle ne doit
jamais faire écarter un cours réellement coté."""
import json
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest

import bvc_config as C
import update_data
from pipeline import etat_service as es

RACINE = Path(__file__).resolve().parent.parent
MOIS = {"01": "Janvier", "03": "Mars", "05": "Mai", "06": "Juin", "07": "Juillet",
        "08": "Août", "10": "Octobre", "11": "Novembre"}


def test_chaque_annee_porte_sa_piece():
    for an, c in C.CALENDRIER_BOURSE.items():
        assert c["source"] and c["url"].startswith("https://www.casablanca-bourse.com/")
        assert (RACINE / c["piece"]).exists()
        for j, e in c["jours"].items():
            assert j[:4] == an and date.fromisoformat(j) and e["fete"]


def test_les_feries_fixes_y_figurent_tous():
    """Recoupement : l'avis reprend chacune de nos dates fixes, sans la marquer mobile."""
    for an, c in C.CALENDRIER_BOURSE.items():
        for m, j in C.JOURS_FERIES_FIXES:
            e = c["jours"].get(f"{an}-{m:02d}-{j:02d}")
            assert e and not e.get("mobile"), (an, m, j)


@pytest.mark.skipif(not shutil.which("pdftotext"), reason="pdftotext absent")
def test_2027_est_la_liste_de_l_avis():
    c = C.CALENDRIER_BOURSE["2027"]
    texte = subprocess.run(["pdftotext", "-layout", str(RACINE / c["piece"]), "-"],
                           capture_output=True, text=True, check=True).stdout
    table = texte[texte.index("DESIGNATION DES FETES"):texte.index("Fête mobile à un jour")]
    lus, mois = [], None
    for ligne in table.splitlines()[1:]:
        for num, nom in MOIS.items():
            if re.match(rf"\s*{nom}\b", ligne):
                mois, ligne = num, ligne.replace(nom, "", 1)
        dates = re.match(r"\s*(\d+)(?:er)?(\(\*\))?(?: et (\d+))?\s", ligne)
        if dates:
            lus += [f"2027-{mois}-{int(x):02d}" for x in (dates[1], dates[3]) if x]
            if dates[2]:
                assert c["jours"][lus[-1]].get("mobile")
    assert lus == list(c["jours"])


def test_la_seance_attendue_saute_l_aid():
    assert not es.jour_ouvre("2027-03-10") and not es.jour_ouvre("2027-08-16")
    assert es.jour_ouvre_suivant("2027-03-09").isoformat() == "2027-03-12"
    assert es.jour_ouvre_suivant("2027-05-14").isoformat() == "2027-05-19"


def test_une_annee_sans_calendrier_n_est_pas_devinee():
    assert C.est_ferie_prevu("2026-11-18") and not C.est_ferie_prevu("2026-08-25")
    assert not C.est_ferie_prevu("2025-10-31"), "la Bourse a coté le 31/10/2025"
    assert C.est_ferie_prevu(None) is False and C.est_ferie_prevu("") is False


def test_une_fete_mobile_ne_fait_ecarter_aucun_cours():
    """Si l'Aïd tombe un jour plus tard, le 10 mars cote : l'indice de ce jour
    n'est pas jeté, et la date n'entre dans aucun registre qui retire des bougies."""
    for j, e in C.CALENDRIER_BOURSE["2027"]["jours"].items():
        if e.get("mobile") and date.fromisoformat(j).weekday() < 5:
            assert not update_data._jour_sans_seance(j)
            assert not C.seance_sans_cotation(j) and not C.seance_annulee(j)


@pytest.mark.parametrize("identiques,fantome", [(25, False), (30, True)])
def test_un_jour_mobile_c_est_le_marche_qui_tranche(tmp_path, monkeypatch, identiques, fantome):
    """40 titres, seuil à 70 % un jour férié prévu : 25 clôtures identiques à la
    veille = le marché a coté, cours gardés ; 30 = rediffusion, date ramenée."""
    dossier = tmp_path / "pipeline" / "candles"
    dossier.mkdir(parents=True)
    monkeypatch.setattr(update_data, "__file__", str(tmp_path / "update_data.py"))
    monkeypatch.setattr(update_data, "IDB_ASOF", "2027-03-10")
    lignes = {}
    for i in range(40):
        (dossier / f"T{i}.json").write_text(json.dumps([{"d": "2027-03-09", "c": 100.0}]))
        lignes[f"T{i}"] = {"price": 100.0 if i < identiques else 101.0, "asof": "2027-03-10"}
    r = update_data._recaler_seance_fantome(lignes)
    assert (r == "2027-03-10") is fantome
    assert {x["asof"] for x in lignes.values()} == {"2027-03-09" if fantome else "2027-03-10"}
