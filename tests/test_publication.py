"""Deux écrivains sur main : un passage ne publie que ce qu'il a changé (ERRORS.md, famille 67).

Les étapes des workflows sont EXÉCUTÉES telles qu'écrites, dans un petit dépôt git : pendant que
le passage calcule, quelqu'un d'autre pousse une correction.
"""
import json
import subprocess
from pathlib import Path

import pytest
import yaml
from test_pas_d_ecriture_hors_seance import (  # noqa: F401
    _ENV, CANDLE, ETAPE_BVC, WORKFLOWS, _data, _dernier_commit, _ecrire, _etape, _executer, _git,
    _nb_commits, _publier_veille, depot)

VEILLE, JOUR = "2026-11-19", "2026-11-20"
CORRIGE = [dict(CANDLE[0], c=99)]
NEUVE = [*CANDLE, dict(CANDLE[0], d=JOUR)]


def _sur_main(origin: Path, chemin: str):
    return json.loads(_git(origin, "show", f"main:{chemin}"))


def _existe(origin: Path, chemin: str) -> bool:
    return chemin in _git(origin, "ls-tree", "-r", "--name-only", "main").split()


@pytest.fixture
def scene(depot, tmp_path):  # noqa: F811
    """La veille est publiée ; le passage a écrit la séance du jour et touché T00 seulement."""
    travail, origin, publier = depot
    _publier_veille(publier, VEILLE, "2026-11-19T18:00:00")
    publier({"pipeline/candles/T01.json": CANDLE, "pipeline/candles/T02.json": CANDLE,
             "pipeline/historical_data.json": {"T00": 1}, "moteur.py": "ancien"})
    autre = tmp_path / "autre"
    subprocess.run(["git", "clone", "-q", str(origin), str(autre)], check=True, env=_ENV)
    _git(autre, "config", "user.name", "autre")
    _git(autre, "config", "user.email", "autre@example.invalid")

    def corriger(fichiers: dict, retirer: tuple = ()) -> None:
        for c, v in fichiers.items():
            _ecrire(autre, c, v)
        for c in retirer:
            (autre / c).unlink()
        _git(autre, "add", "-A")
        _git(autre, "commit", "-q", "-m", "correction")
        _git(autre, "push", "-q", "origin", "HEAD:main")

    _ecrire(travail, "data.json", _data(JOUR, "2026-11-20T15:45:00", decalage=1.0))
    _ecrire(travail, "pipeline/candles/T00.json", NEUVE)
    _ecrire(travail, "news.json", {"updated": "2026-11-20T15:45:00+00:00", "articles": ["passage"]})

    boite = tmp_path / "bin"
    boite.mkdir()
    (boite / "gh").write_text(f'#!/bin/sh\necho "$@" >> {tmp_path}/gh.log\n')
    (boite / "gh").chmod(0o755)
    _ENV["PATH"] = f"{boite}:{_ENV['PATH']}"
    journal = tmp_path / "gh.log"

    def publier_bvc(**k):
        return _executer(_etape(*ETAPE_BVC), travail, JOUR, **k)

    return travail, origin, corriger, publier_bvc, lambda: (
        journal.read_text().splitlines() if journal.exists() else [])


def test_une_correction_sur_un_titre_non_touche_survit(scene):
    """Le défaut : la vieille copie de T01 repartait par-dessus la correction. Un fichier ajouté
    reste, un fichier supprimé ne revient pas."""
    _, origin, corriger, publier_bvc, relances = scene
    corriger({"pipeline/candles/T01.json": CORRIGE, "pipeline/candles/T03.json": CANDLE},
             retirer=("pipeline/candles/T02.json",))
    r = publier_bvc()
    assert r.returncode == 0, r.stdout + r.stderr
    assert _sur_main(origin, "pipeline/candles/T01.json") == CORRIGE
    assert _existe(origin, "pipeline/candles/T03.json")
    assert not _existe(origin, "pipeline/candles/T02.json")
    assert _sur_main(origin, "pipeline/candles/T00.json") == NEUVE
    assert _dernier_commit(origin)[1] == {"data.json", "news.json", "pipeline/candles/T00.json",
                                          "etat_service.json"}
    assert relances() == []


@pytest.mark.parametrize("chemin,valeur", [
    ("pipeline/candles/T00.json", CORRIGE), ("data.json", {"tickers": [], "correction": 1})])
def test_le_meme_fichier_change_des_deux_cotes_ne_s_ecrase_pas(scene, chemin, valeur):
    _, origin, corriger, publier_bvc, relances = scene
    corriger({chemin: valeur})
    n = _nb_commits(origin)
    r = publier_bvc()
    assert r.returncode == 0 and "Rien n'est publié" in r.stdout and chemin in r.stdout, r.stdout + r.stderr
    assert _nb_commits(origin) == n and _sur_main(origin, chemin) == valeur
    assert len(relances()) == 1
    assert "update_bvc.yml/dispatches" in relances()[0] and "inputs[relance]=true" in relances()[0]


def test_une_seule_relance(scene):
    """Le passage relancé qui bute à son tour échoue, sans en demander un troisième."""
    _, origin, corriger, publier_bvc, relances = scene
    corriger({"pipeline/candles/T00.json": CORRIGE})
    assert publier_bvc(relance="true").returncode != 0
    assert relances() == [] and _sur_main(origin, "pipeline/candles/T00.json") == CORRIGE


def test_un_fichier_supprime_de_main_et_change_par_le_passage_ne_revient_pas(scene):
    _, origin, corriger, publier_bvc, relances = scene
    corriger({}, retirer=("pipeline/candles/T00.json",))
    assert publier_bvc().returncode == 0
    assert not _existe(origin, "pipeline/candles/T00.json") and len(relances()) == 1


def test_la_meme_valeur_des_deux_cotes_n_est_pas_un_conflit(scene):
    _, origin, corriger, publier_bvc, relances = scene
    corriger({"pipeline/candles/T00.json": NEUVE})
    assert publier_bvc().returncode == 0
    assert _dernier_commit(origin)[0].startswith("data:") and relances() == []


def test_du_code_change_ne_bloque_pas_la_seance(scene):
    _, origin, corriger, publier_bvc, relances = scene
    corriger({"moteur.py": "nouveau"})
    r = publier_bvc()
    assert r.returncode == 0 and "code de départ" in r.stdout
    assert _git(origin, "show", "main:moteur.py") == "nouveau"
    assert _dernier_commit(origin)[0].startswith("data:") and relances() == []


@pytest.mark.parametrize("heure,gagnant", [("15:50", "autre"), ("15:40", "passage")])
def test_la_collecte_d_actualites_la_plus_recente_gagne(scene, heure, gagnant):
    """update_bvc et fetch_news écrivent tous deux news.json : jamais un motif de refus."""
    _, origin, corriger, publier_bvc, relances = scene
    corriger({"news.json": {"updated": f"2026-11-20T{heure}:00+00:00", "articles": ["autre"]}})
    assert publier_bvc().returncode == 0
    assert _sur_main(origin, "news.json")["articles"] == [gagnant]
    assert _sur_main(origin, "data.json")["updated"].startswith("2026-11-20") and relances() == []


@pytest.mark.parametrize("heure,gagnant", [("15:50", "autre"), ("15:40", "passage")])
def test_la_meme_regle_vaut_pour_fetch_news(scene, heure, gagnant):
    travail, origin, corriger, _, _ = scene
    for f in (".radar_envoyes.json", ".radar_liens_courts.json"):
        _ecrire(travail, f"pipeline/{f}", {"vu": 1})
    corriger({"news.json": {"updated": f"2026-11-20T{heure}:00+00:00", "articles": ["autre"]}})
    r = _executer(_etape("fetch_news.yml", "Commit news.json si modifié"), travail, JOUR)
    assert r.returncode == 0, r.stdout + r.stderr
    assert _sur_main(origin, "news.json")["articles"] == [gagnant]
    assert _existe(origin, "pipeline/.radar_envoyes.json")


def test_un_registre_relu_a_chaque_passage_suit_main(scene):
    travail, origin, corriger, publier_bvc, relances = scene
    _ecrire(travail, "marches_mondiaux.json", {"releve_utc": "passage"})
    corriger({"marches_mondiaux.json": {"releve_utc": "corrigé"}})
    assert publier_bvc().returncode == 0
    assert _sur_main(origin, "marches_mondiaux.json") == {"releve_utc": "corrigé"} and relances() == []


@pytest.mark.parametrize("fichier,publie", [("T01", True), ("T00", False)])
def test_push_refuse_la_correction_arrivee_entre_temps_compte_aussi(scene, tmp_path, fichier, publie):
    """La correction arrive APRÈS le fetch : le premier push est refusé, le second la voit."""
    travail, origin, _, publier_bvc, relances = scene
    autre, chemin = tmp_path / "autre", f"pipeline/candles/{fichier}.json"
    _ecrire(autre, chemin, CORRIGE)
    _git(autre, "commit", "-qam", "correction")
    crochet = travail / ".git/hooks/pre-push"
    crochet.parent.mkdir(exist_ok=True)
    crochet.write_text(f'#!/bin/sh\nrm "$0"\nunset GIT_DIR\ngit -C {autre} push -q origin HEAD:main\n')
    crochet.chmod(0o755)
    r = publier_bvc()
    assert r.returncode == 0 and "Push échoué (tentative 1/3)" in r.stdout, r.stdout + r.stderr
    assert _sur_main(origin, chemin) == CORRIGE
    assert (_sur_main(origin, "data.json")["updated"][:10] == JOUR) is publie
    assert len(relances()) == (0 if publie else 1)


def test_tout_robot_qui_se_recale_sur_main_passe_par_l_outil():
    """Le défaut est une recette recopiée : un sixième robot la recopierait."""
    vus = []
    for w in sorted(WORKFLOWS.glob("*.yml")):
        for job in yaml.safe_load(w.read_text(encoding="utf-8"))["jobs"].values():
            for e in job.get("steps", []):
                s = e.get("run", "")
                if "git reset origin/main" not in s:
                    continue
                vus.append(w.name)
                ordre = [s.index(x) for x in (
                    "publication.py relever", "git reset origin/main", "publication.py rapprocher",
                    "git add", "publication.py conflits", "git commit")]
                assert ordre == sorted(ordre), w.name
    assert vus == ["fetch_news.yml", "update_bvc.yml", "update_candles.yml",
                   "update_financial_data.yml", "update_fondamentaux.yml"]
