#!/usr/bin/env python3
"""Famille 27 d'ERRORS.md — juger le produit sur la « prédiction » (récidive).

Le produit ne prédit pas : il publie des FRÉQUENCES observées. Sa qualité se
juge sur leur exactitude — effectif, période, recalcul possible — et sur leur
pouvoir de distinguer des situations (Vision produit, CLAUDE.md). « Une
probabilité de 50 % sur 300 cas, honnête, est un bon résultat ; un 80 % sur
9 cas n'en est pas un. »

Ces tests font de cette règle une contrainte vérifiée sur la mesure publiée
(`datasets/backtests/score_bvc_mesure_courante.json`) et sur le code qui la
construit (`pipeline/mesure_courante.py`), au lieu d'une note à relire.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from pipeline import mesure_courante as mc  # noqa: E402

PUBLIE = json.loads(mc.SORTIE.read_text(encoding="utf-8"))


# ── 1. Une fréquence publiée porte son effectif, sa période, sa fourchette ──

def test_chaque_tranche_porte_son_effectif_et_sa_fourchette():
    for t in PUBLIE["tranches"]:
        assert isinstance(t["n"], int) and t["n"] > 0, t["plage"]
        assert isinstance(t["dates"], int) and t["dates"] > 0, t["plage"]
        bas, haut = t["ic95_blocs_pct"]
        assert bas <= t["part_battu_masi_pct"] <= haut, t["plage"]
        assert isinstance(t["effectif_suffisant"], bool), t["plage"]


def test_la_periode_est_dite():
    p = PUBLIE["periode"]
    for k in ("premiere_semaine", "derniere_semaine", "du_fr", "au_fr"):
        assert p.get(k), k
    assert p["premiere_semaine"] < p["derniere_semaine"]


def test_les_effectifs_se_recomptent():
    """Recalcul possible : le total publié est la somme des tranches."""
    assert sum(t["n"] for t in PUBLIE["tranches"]) == PUBLIE["observations"]


# ── 2. « 80 % sur 9 cas » ne se distingue de rien ────────────────────────────

def _artefact_avec_petite_tranche(tmp_path: Path) -> Path:
    art = json.loads(mc.dernier_artefact().read_text(encoding="utf-8"))
    art = copy.deepcopy(art)
    tranches = art["resultats"]["principal_echange_a_la_cloture_de_la_semaine"]["sans_rentabilite"]["tranches"]
    nom = next(iter(tranches))
    tranches[nom].update({"n": 9, "dates": 3, "frequence_surperformance": 0.8,
                          "frequence_ic95_blocs": [0.5, 1.0],
                          "p_newey_west": 0.001, "p_bootstrap_blocs": 0.001,
                          "effectif_suffisant": False})
    chemin = tmp_path / "score_bvc_hebdo_2099-01-01.json"
    chemin.write_text(json.dumps(art, ensure_ascii=False), encoding="utf-8")
    return chemin, mc._plage(nom)


def test_une_tranche_a_effectif_insuffisant_n_est_jamais_dite_distincte(tmp_path):
    chemin, plage = _artefact_avec_petite_tranche(tmp_path)
    m = mc.construire(chemin, racine=tmp_path)
    assert plage not in m["conclusion"]["tranche_distincte_a_5pct"]
    assert not m["conclusion"]["texte"].startswith("Au moins une tranche se distingue")


def test_une_tranche_a_effectif_insuffisant_est_nommee_comme_telle(tmp_path):
    chemin, plage = _artefact_avec_petite_tranche(tmp_path)
    m = mc.construire(chemin, racine=tmp_path)
    t = next(t for t in m["tranches"] if t["plage"] == plage)
    assert t["effectif_suffisant"] is False
    assert f"effectif insuffisant pour conclure sur : {plage}" in m["conclusion"]["texte"].lower()


def test_temoin_une_tranche_suffisante_et_significative_reste_distincte(tmp_path):
    """Contre-épreuve : la garde n'efface pas un résultat bien établi."""
    art = json.loads(mc.dernier_artefact().read_text(encoding="utf-8"))
    tranches = art["resultats"]["principal_echange_a_la_cloture_de_la_semaine"]["sans_rentabilite"]["tranches"]
    nom = next(iter(tranches))
    assert tranches[nom]["effectif_suffisant"] is True
    tranches[nom].update({"p_newey_west": 0.001, "p_bootstrap_blocs": 0.001})
    chemin = tmp_path / "score_bvc_hebdo_2099-01-02.json"
    chemin.write_text(json.dumps(art, ensure_ascii=False), encoding="utf-8")
    m = mc.construire(chemin, racine=tmp_path)
    assert mc._plage(nom) in m["conclusion"]["tranche_distincte_a_5pct"]


# ── 3. Aucun texte publié ne parle de prévision, sauf pour la nier ───────────

_NEGATION = re.compile(r"(pas une prévision|ne prédit pas|aucune prévision|n'est pas une prévision)", re.I)
_PREDICTIF = re.compile(r"(prédi\w*|prévision\w*|va (monter|baisser)|anticip\w*)", re.I)


def _textes_publies():
    yield "conclusion", PUBLIE["conclusion"]["texte"]
    yield "hors_echantillon", PUBLIE["hors_echantillon"]["texte"]
    for i, r in enumerate(PUBLIE["reserves"]):
        yield f"reserve {i}", r


def test_aucun_texte_publie_ne_promet_une_prevision():
    for ou, texte in _textes_publies():
        reste = _NEGATION.sub("", texte)
        assert not _PREDICTIF.search(reste), f"{ou} : {texte!r}"


def test_la_reserve_descriptive_est_publiee():
    assert any(_NEGATION.search(r) for r in PUBLIE["reserves"])
