"""Clôtures contre le bulletin de la cote (audit du 26/12/2026, Mo2)."""
import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from pipeline import bulletin_cote as BC  # noqa: E402
from pipeline import controle_clotures as K  # noqa: E402

PIECES = RACINE / "datasets" / "pieces_reglementaires"


@pytest.fixture(scope="module")
def cote():
    pdfplumber = pytest.importorskip("pdfplumber")
    with pdfplumber.open(PIECES / "BCFR_20261112.pdf") as pdf:
        return BC.lire_cote(pdf)


def test_bulletin_lu_en_entier_et_nos_clotures_concordent(cote):
    assert (cote["seance"], cote["numero"], len(cote["actions"])) == ("2026-11-12", 210, 81)
    res = K.comparer(cote)
    assert res["compares"] == 80 and res["echanges"] > 50
    assert (res["clotures"], res["extremes"], res["illisibles"]) == ([], [], [])
    assert K.verdict(res, "2026-11-12")[0]


def test_valeurs_relevees_a_la_main_sur_la_page_1(cote):
    x = cote["actions"]["MA0000012585"]       # Akdital
    assert (x["ouverture"], x["cloture"], x["haut"], x["bas"], x["statut"]) == (1099.0, 1070.0, 1099.0, 1060.0, "T")
    assert (x["reference"], x["reference_suivante"]) == (1062.0, 1070.0)
    y = cote["actions"]["MA0000010381"]       # Crédit du Maroc, non échangé
    assert (y["statut"], y["ouverture"], y["cloture"]) == ("NT", None, 970.0)


def test_l_annee_du_detachement_n_est_pas_avalee_par_la_reference():
    """« 21/07/26 361,00 » s'était lu 26 361,00."""
    x = BC.lire_ligne_cote("22 078 588 100 IMM C 4,00 2025 21/07/26 361,00 21/07/26 365,00 "
                           "MA0000011819 ALLIANCES 362,00 365,00 366,00 360,00 T 364,00 365,00 571,00 321,20")
    assert x["reference"] == 361.0 and x["cloture"] == 365.0


def _fausser(cote, n):
    c = copy.deepcopy(cote)
    echanges = [i for i, x in c["actions"].items() if x["statut"] == "T" and i in K.ISIN_MAP.values()]
    for i in echanges[:n]:
        c["actions"][i]["cloture"] += 0.5
    return c


def test_la_premiere_cloture_fausse_alerte(cote):
    """Jusqu'au 28/12/2026, trois clôtures fausses donnaient « conforme »."""
    r1 = K.comparer(_fausser(cote, 1))
    assert len(r1["clotures"]) == 1 and not K.verdict(r1)[0]


# ── Rejeu : le cas que le seuil de trois laissait passer ────────────────────

def _cote_d_apres(series: dict, jour: str) -> dict:
    """Le bulletin d'une séance, reconstitué depuis nos bougies vérifiées contre lui le 27/12/2026."""
    actions = {}
    for t in K.univers_au(jour):
        x = series.get(t, {}).get(jour) or {}
        ech = (x.get("v") or 0) > 0
        actions[K.ISIN_MAP[t]] = {"statut": "T" if ech else "NT",
                                  **{n: x[k] if ech else None for k, n in
                                     (("o", "ouverture"), ("h", "haut"), ("l", "bas"), ("c", "cloture"))}}
    return {"seance": jour, "numero": 0, "actions": actions, "illisibles": []}


def test_zellidja_fausse_a_chaque_seance_aurait_alerte_a_chaque_fois():
    """05/06 → 03/08/2026 : Zellidja seule fausse, donc jamais plus de trois écarts.
    Les bougies d'avant correction viennent du registre qui les a remplacées (#497)."""
    registre = json.loads((RACINE / "datasets" / "corrections_acceptees" / "ZLD.json").read_text(encoding="utf-8"))
    avant = {x["d"]: {**x["remplace"], "d": x["d"]} for x in registre["lignes"]
             if x["d"] <= "2026-08-03"
             and (x["remplace"]["c"] != x["corrige"]["c"] if x["corrige"]["v"] else x["remplace"]["v"])}
    assert len(avant) == 19
    series = {t: K.bougies(t) for t in K.ISIN_MAP}
    for jour, fausse in avant.items():
        bulletin = _cote_d_apres(series, jour)
        juste = K.comparer(bulletin, lire=lambda t: series[t])
        assert K.verdict(juste, jour)[0], (jour, juste["clotures"])
        r = K.comparer(bulletin, lire=lambda t: {jour: fausse} if t == "ZLD" else series[t])
        assert [e["titre"] for e in r["clotures"]] == ["ZLD"] and not K.verdict(r, jour)[0], jour


def test_une_division_ne_fait_pas_sonner_la_veille(cote):
    """Bank of Africa, détachement du 22/10/2026 : 180,00 au bulletin du 21, 175,91 dans notre série ajustée."""
    assert K.clotures_admises("BOA", "2026-10-21", 180.0) == [180.0, 175.91]
    assert K.clotures_admises("BOA", "2026-10-22", 176.0) == [176.0]
    assert K.clotures_admises("MNG", "2026-07-24", 12500.0) == [12500.0, 1250.0]
    assert K.clotures_admises("IAM", "2026-10-21", None) == []


# ── Le MASI ─────────────────────────────────────────────────────────────────

def test_masi_lu_au_bulletin_et_conforme_a_notre_historique():
    pdfplumber = pytest.importorskip("pdfplumber")
    historique = json.loads(K.MASI.read_text(encoding="utf-8"))["seances"]
    for jour, valeur, var in (("2026-11-11", 17429.8, -1.01), ("2026-11-12", 17428.9, -0.01)):
        with pdfplumber.open(PIECES / f"BCFR_{jour.replace('-', '')}.pdf") as pdf:
            lu = BC.lire_masi(pdf)
        assert lu == {"valeur": valeur, "variation_pct": var}
        m = K.comparer_masi(lu, jour, historique)
        assert m["lu"] and m["ecarts"] == []


@pytest.mark.parametrize("jour, notre, bourse", [
    ("2026-09-22", 18045.3528, 18076.72), ("2026-09-23", 18119.9503, 18040.73),
    ("2026-09-24", 18125.2807, 17869.06)])
def test_un_masi_fige_en_pleine_seance_alerte(jour, notre, bourse):
    """Trois soirs de suite, l'historique a gardé la valeur du premier passage du jour."""
    m = K.comparer_masi({"valeur": bourse}, jour, {jour: notre})
    assert m["lu"] and len(m["ecarts"]) == 1


def test_masi_absent_publie_faux_ou_illisible():
    lu, h = {"valeur": 16197.29}, {"2026-12-28": 16197.2861}
    assert K.comparer_masi(lu, "2026-12-28", h, {"value": 16197.2861, "asof": "2026-12-28"})["ecarts"] == []
    assert K.comparer_masi(lu, "2026-12-28", {})["ecarts"]
    assert K.comparer_masi(lu, "2026-12-28", h, {"value": 16150.0, "asof": "2026-12-28"})["ecarts"]
    # data.json porte une autre séance : il ne dit rien de celle-ci.
    assert K.comparer_masi(lu, "2026-12-28", h, {"value": 16150.0, "asof": "2026-12-29"})["ecarts"] == []
    # Illisible n'est ni un accord ni un écart : la séance compte comme non lue.
    assert K.comparer_masi(None, "2026-12-28", h) == {"lu": False, "bourse": None, "nous": None, "ecarts": []}


# ── Montant ÷ quantité : un prix moyen reste dans la séance ─────────────────

def _titre(s, vol, dh, jour="2026-12-16"):
    return {"symbol": s, "vol": vol, "echange_dh": dh, "_meta": {"prix_asof": jour}}


def test_un_montant_impossible_alerte_et_un_titre_volatil_se_tait():
    """16/12/2026, tels que publiés ce soir-là : les trois seuls cas sur 4 426 titres-soirs."""
    x = lambda bas, haut: {"statut": "T", "bas": bas, "haut": haut}  # noqa: E731
    cote = {"seance": "2026-12-16", "actions": {
        K.ISIN_MAP["CFGB"]: x(188.0, 190.0), K.ISIN_MAP["SGTM"]: x(535.2, 547.7),
        K.ISIN_MAP["IAM"]: x(80.0, 92.0)}}
    lignes = [_titre("CFGB", 1235, 243451.45), _titre("SGTM", 2167, 1189939.3),
              _titre("IAM", 100, 8100.0)]        # clôture à 92 : 14 % d'écart avec volume × clôture
    n, faux = K.montants_impossibles(cote, lignes)
    assert n == 3 and [e["titre"] for e in faux] == ["CFGB", "SGTM"]


def test_une_autre_seance_ou_un_montant_absent_n_est_pas_juge():
    cote = {"seance": "2026-12-16", "actions": {K.ISIN_MAP["CFGB"]: {"statut": "T", "bas": 188.0, "haut": 190.0}}}
    for ligne in (_titre("CFGB", 10, 9999.0, "2026-12-15"), _titre("CFGB", 10, None), _titre("CFGB", 0, 9999.0)):
        assert K.montants_impossibles(cote, [ligne]) == (0, [])


def test_seance_manquante_et_volume_recopie_sont_des_ecarts(cote):
    vide = K.comparer(cote, lire=lambda t: {})
    assert len(vide["clotures"]) == vide["echanges"] and not K.verdict(vide)[0]
    recopie = {"d": "2026-11-12", "o": 970.0, "h": 970.0, "l": 970.0, "c": 970.0}
    for v, attendu in ((0, 0), (5, 1)):
        r = K.comparer(cote, lire=lambda t: {"2026-11-12": {**recopie, "v": v}}, univers=["CDM"])
        assert len(r["clotures"]) == attendu


def test_un_bulletin_mal_lu_ou_d_un_autre_jour_n_est_jamais_un_accord(cote):
    res = K.comparer(cote)
    assert not K.verdict(res, "2026-11-13")[0]
    assert not K.verdict({**res, "illisibles": ["x"]})[0]
    assert not K.verdict({**res, "compares": 12})[0]


# ── Une pièce qui manque : dite le premier soir, en alerte à la séance suivante ─

@pytest.mark.parametrize("lus, deja, dits, alerte", [
    (["J", "J-1"], [], [], []),
    (["J-1"], [], ["J"], []),                  # pas encore en ligne ce soir
    (["J"], [], [], ["J-1"]),                  # deux soirs, bulletin introuvable
    ([], ["J-1"], ["J", "J-1"], []),           # site injoignable ce soir seulement
    ([], [], ["J"], ["J-1"]),                  # deuxième soir de panne
])
def test_un_soir_se_tait_deux_soirs_alertent(lus, deja, dits, alerte):
    assert K.non_lus(["J", "J-1"], lus, deja) == (dits, alerte)


def test_week_end_et_jour_ferie_ne_comptent_pas(tmp_path):
    """Les séances viennent de nos bougies : du vendredi au lundi, une seule a passé."""
    import shutil
    for t in ("IAM", "ATW"):
        shutil.copy(K.CANDLES / f"{t}.json", tmp_path / f"{t}.json")
    serie = json.loads((tmp_path / "IAM.json").read_text(encoding="utf-8"))
    for t in ("IAM", "ATW"):
        (tmp_path / f"{t}.json").write_text(json.dumps(
            [b for b in serie if b["d"] <= "2026-11-09"]), encoding="utf-8")
    # 06/11/2026, Marche verte : férié. Séances du lundi 9 et du jeudi 5.
    assert K.dernieres_seances(2, tmp_path) == ["2026-11-09", "2026-11-05"]


def test_bulletin_absent_deux_soirs_alerte_et_deja_lu_se_tait(tmp_path, capsys):
    derniere, precedente = K.dernieres_seances()
    assert K.main(["--dossier", str(tmp_path)]) == 1
    sortie = capsys.readouterr().out
    assert f"::warning::Séance du {derniere}" in sortie
    assert f"::error title=Contrôle du soir::Séance du {precedente}" in sortie
    lus = tmp_path / "lus.txt"
    assert K.main(["--dossier", str(tmp_path), "--deja-lus", f" {precedente}", "--lus", str(lus)]) == 0
    assert "::error" not in capsys.readouterr().out and lus.read_text(encoding="utf-8") == ""


def _etape(nom):
    yaml = pytest.importorskip("yaml")
    y = yaml.safe_load((RACINE / ".github" / "workflows" / "verifier_seance.yml").read_text(encoding="utf-8"))
    return y, next(e for e in y["jobs"]["controler"]["steps"] if e.get("name") == nom)


def test_le_controle_du_soir_peut_echouer():
    """La comparaison ne doit pas être `continue-on-error` : l'échec EST l'alerte."""
    y, etape = _etape("Clôtures contre le bulletin de la cote")
    assert "controle_clotures.py --dossier" in etape["run"] and "continue-on-error" not in etape
    assert etape["if"] == "always()"               # même si Playwright ou le site ont failli
    # Lire les témoins, et rien de plus : le contrôle ne commite jamais.
    assert y["permissions"] == {"contents": "read", "actions": "read"}
    _, temoin = _etape("Témoin de la séance lue")
    assert temoin["with"]["name"] == "cloture-lue-${{ steps.clotures.outputs.derniere }}"


@pytest.mark.parametrize("temoins, code", [("0", 1), ("1", 0), ("panne", 1)])
def test_l_etape_du_workflow_transmet_les_temoins_et_l_echec(tmp_path, temoins, code):
    """Le script de l'étape, joué tel quel, sans bulletin : `gh` et `pip` sont des doublures."""
    outils = tmp_path / "bin"
    outils.mkdir()
    gh = "exit 1" if temoins == "panne" else f'case "$2" in *name=cloture-lue-2*) echo {temoins};; *) exit 2;; esac'
    for nom, corps in (("gh", gh), ("pip", "exit 0"), ("python", f'exec "{sys.executable}" "$@"')):
        (outils / nom).write_text(f"#!/bin/sh\n{corps}\n", encoding="utf-8")
        (outils / nom).chmod(0o755)
    env = {**os.environ, "PATH": f"{outils}:{os.environ['PATH']}", "RUNNER_TEMP": str(tmp_path),
           "GITHUB_OUTPUT": str(tmp_path / "sorties"), "GITHUB_REPOSITORY": "o/r"}
    env.pop("GITHUB_STEP_SUMMARY", None)
    r = subprocess.run(["bash", "-e", "-c", _etape("Clôtures contre le bulletin de la cote")[1]["run"]],
                       cwd=RACINE, env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == code, r.stdout + r.stderr
    assert not (tmp_path / "sorties").exists()     # rien de lu, donc aucun témoin déposé
