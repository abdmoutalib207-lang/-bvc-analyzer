"""Blocages du moteur — lot 1, stabilité du run (19/12/2026).

Le classement des passages est rejoué sur les formes RÉELLES relevées dans
l'API GitHub pour les incidents du 25/11 au 18/12 (étapes et conclusions
recopiées des passages cités) ; l'API elle-même n'est jamais appelée ici.
"""

from __future__ import annotations

import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from pipeline import etat_service as es  # noqa: E402
from pipeline import passages_moteur as pm  # noqa: E402

G, C = pm.ETAPE_GARDE, pm.ETAPE_COMMIT
WF = RACINE / ".github" / "workflows" / "update_bvc.yml"


def _etapes(**conclusions):
    """Étapes d'un passage, dans l'ordre du workflow."""
    ordre = ["Checkout", "Mise à jour data.json", G, C, "Contrôle de la séance"]
    noms = {"garde": G, "commit": C, "maj": "Mise à jour data.json"}
    vues = {noms.get(k, k): v for k, v in conclusions.items()}
    return [{"name": n, "conclusion": vues.get(n, "success")} for n in ordre]


# ── classer() sur les cas réels ─────────────────────────────────────────────

def test_refus_de_la_garde_16_12():
    # #5008 : briefing contre volume de l'indice, commit sauté.
    assert pm.classer("failure", _etapes(garde="failure", commit="skipped")) == ("refus_garde", G)


def test_garde_echouee_puis_passage_coupe_25_11():
    # #4735 : conclusion « cancelled », mais la garde avait échoué avant.
    assert pm.classer("cancelled", _etapes(garde="failure", commit="skipped"))[0] == "refus_garde"


def test_coupe_pendant_la_garde():
    assert pm.classer("cancelled", _etapes(garde="cancelled", commit="skipped"))[0] == "coupure"


def test_coupe_apres_avoir_publie_n_est_pas_un_blocage_08_12():
    # Les neuf « annulés » du 08/12 avaient tous publié avant la coupure.
    assert pm.classer("cancelled", _etapes(commit="success", **{"Contrôle de la séance": "cancelled"})) == (None, None)


def test_echec_du_push_18_12():
    # #5063 : « Connection reset by peer » au push.
    assert pm.classer("failure", _etapes(commit="failure"))[0] == "echec_publication"


def test_echec_avant_la_garde():
    assert pm.classer("failure", _etapes(maj="failure", garde="skipped", commit="skipped")) == \
        ("echec_moteur", "Mise à jour data.json")


def test_annule_en_file_sans_etape_n_est_pas_un_blocage():
    # #4688 : annulé au bout de 9 s, aucune étape n'a tourné.
    assert pm.classer("cancelled", []) == (None, None)


def test_controle_negatif_passage_reussi():
    assert pm.classer("success", _etapes()) == (None, None)
    assert pm.classer(None, _etapes()) == (None, None)


def test_controle_du_soir_rouge_apres_publication_n_est_pas_un_blocage():
    # #4590 (13/11) : seul « Contrôle de la séance » échoue, data.json est parti.
    assert pm.classer("failure", _etapes(**{"Contrôle de la séance": "failure"})) == (None, None)


def test_jour_a_l_heure_de_casablanca():
    assert pm.jour_local("2026-12-15T22:09:43Z") == "2026-12-15"


# ── lire_passages() avec une API simulée ────────────────────────────────────

def _faux_gh(runs, jobs):
    appels = []

    def gh(chemin):
        appels.append(chemin)
        if "/jobs" in chemin:
            rid = int(re.search(r"runs/(\d+)/jobs", chemin).group(1))
            return {"jobs": [{"steps": jobs[rid]}]}
        page = int(re.search(r"[&?]page=(\d+)", chemin).group(1))
        return {"workflow_runs": runs[(page - 1) * 100: page * 100]}
    return gh, appels


def _run(i, jour, conclusion="success", status="completed"):
    return {"id": i, "run_number": 5000 + i, "status": status, "conclusion": conclusion,
            "created_at": f"{jour}T10:55:0{i % 10}Z"}


def test_lire_passages_compte_et_classe():
    runs = [_run(1, "2026-12-16", "failure"), _run(2, "2026-12-16"),
            _run(3, "2026-12-16", "cancelled"), _run(4, "2026-12-17"),
            _run(5, "2026-12-17", None, status="in_progress")]
    jobs = {1: _etapes(garde="failure", commit="skipped"),
            3: _etapes(commit="success", **{"Contrôle de la séance": "cancelled"})}
    gh, appels = _faux_gh(runs, jobs)
    jours = pm.lire_passages(date(2026, 12, 16), gh=gh)
    assert jours["2026-12-16"]["passages"] == 3
    assert list(jours["2026-12-16"]["bloques"]) == ["5001"]
    assert jours["2026-12-17"] == {"passages": 1, "bloques": {}}   # en cours : non compté
    # Les étapes ne sont lues que pour les passages non réussis.
    assert sum("/jobs" in a for a in appels) == 2
    assert pm.resume(jours)["passages_bloques"] == 1


def test_lire_passages_pagine():
    runs = [_run(i, "2026-12-10") for i in range(1, 151)]
    gh, appels = _faux_gh(runs, {})
    assert pm.lire_passages(date(2026, 12, 10), gh=gh)["2026-12-10"]["passages"] == 150
    assert sum("&page=" in a for a in appels) == 2


def test_api_muette_leve_et_ne_fabrique_rien():
    def gh(_):
        raise pm.ErreurPassages("HTTP 500")
    try:
        pm.lire_passages(date(2026, 12, 10), gh=gh)
    except pm.ErreurPassages:
        pass
    else:
        raise AssertionError("une API muette doit lever, pas rendre zéro blocage")


# ── etat_service : report d'un passage à l'autre ────────────────────────────

def test_fusion_l_api_fait_foi_sur_les_jours_relus():
    anciens = {"2026-12-15": {"passages": 19, "bloques": {"4985": {"motif": "refus_garde"}}},
               "2026-12-16": {"passages": 10, "bloques": {}}}
    lus = {"2026-12-16": {"passages": 28, "bloques": {"5008": {"motif": "refus_garde"}}}}
    f = es.fusionner_blocages(anciens, lus, date(2026, 12, 16), "2026-11-01")
    assert f["2026-12-15"] == anciens["2026-12-15"]            # gardé
    assert f["2026-12-16"]["passages"] == 28                   # remplacé


def test_fusion_sans_lecture_garde_l_existant():
    anciens = {"2026-12-15": {"passages": 19, "bloques": {}}}
    assert es.fusionner_blocages(anciens, None, None, "2026-11-01") == anciens


def test_fusion_bornee_au_debut_du_journal():
    anciens = {"2026-08-01": {"passages": 3, "bloques": {}}}
    assert es.fusionner_blocages(anciens, None, None, "2026-09-01") == {}


def test_depuis_pour_blocages():
    assert es.depuis_pour_blocages({}, date(2026, 12, 19)) == date(2026, 11, 4)
    assert es.depuis_pour_blocages({"2026-12-18": {}}, date(2026, 12, 19)) == date(2026, 12, 16)
    # Un historique très ancien ne fait pas relire plus de 45 jours.
    assert es.depuis_pour_blocages({"2026-06-01": {}}, date(2026, 12, 19)) == date(2026, 11, 4)


def test_resume_dit_si_la_mesure_est_partielle():
    vs = [{"seance": "2026-12-14"}, {"seance": "2026-12-15"}]
    jours = {"2026-12-15": {"passages": 19, "bloques": {"1": {"motif": "refus_garde"}}}}
    r = es.resume_blocages(jours, vs)
    assert r["mesure"] == "partielle" and r["passages_bloques"] == 1
    jours["2026-12-14"] = {"passages": 20, "bloques": {}}
    assert es.resume_blocages(jours, vs)["mesure"] == "complete"


def test_construire_porte_les_blocages_par_seance(tmp_path):
    data = {"updated_at": "2026-12-16T15:56:17+00:00", "_meta_run": {}, "tickers": {}}
    precedent = {"schema": es.SCHEMA, "journal_depuis": "2026-12-15",
                 "journal": {"2026-12-15": {"publiee_a": "2026-12-15T22:09:43+0000", "titres": 66}}}
    lus = {"2026-12-15": {"passages": 19, "bloques": {str(n): {"motif": "refus_garde"}
                                                       for n in range(15)}}}
    e = es.construire(data, precedent, datetime(2026, 12, 16, 9, 0, tzinfo=timezone.utc),
                      racine=tmp_path, comptes={}, passages=lus, passages_depuis=date(2026, 12, 15))
    s15 = next(v for v in e["seances"] if v["seance"] == "2026-12-15")
    assert s15["passages_bloques"] == 15
    assert e["blocages"]["sur_30_seances"]["passages_bloques"] == 15


# ── Workflow ────────────────────────────────────────────────────────────────

def _etapes_wf():
    return yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["update-bvc-data"]["steps"]


def test_le_fichier_refuse_est_conserve_sans_rien_publier():
    etapes = _etapes_wf()
    noms = [e["name"] for e in etapes]
    garde = noms.index(G)
    assert etapes[garde].get("id") == "garde"
    i = noms.index("Conserver le fichier refusé par la garde")
    e = etapes[i]
    assert garde < i < noms.index(C)
    assert e["if"] == "failure() && steps.gate.outputs.run == 'true' && steps.garde.outcome == 'failure'"
    assert e["uses"].startswith("actions/upload-artifact@")
    assert "data.json" in e["with"]["path"].split()
    assert "run" not in e, "l'étape ne fait que joindre des fichiers"


def test_les_blocages_sont_lus_dans_l_etape_qui_commite():
    commit = next(e for e in _etapes_wf() if e["name"] == C)
    assert 'GH_TOKEN="$GITHUB_TOKEN" python3 pipeline/etat_service.py --passages-api' in commit["run"]


def test_module_bibliotheque_standard_seulement():
    src = (RACINE / "pipeline" / "passages_moteur.py").read_text(encoding="utf-8")
    imports = set(re.findall(r"^\s*(?:from|import) ([a-zA-Z_]+)", src, re.M))
    assert imports <= {"__future__", "json", "subprocess", "sys", "collections",
                       "datetime", "pathlib", "bvc_config"}, imports
