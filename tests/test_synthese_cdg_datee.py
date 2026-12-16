#!/usr/bin/env python3
"""La ligne de synthèse de l'indice CDG se date sur son CONTENU.

⚠️ L'INCIDENT DU 16/12/2026
──────────────────────────
En séance, `INDICE-SYNTHESE` servait `DateCotation` « 15/12/2026 08:03:01 »
avec les chiffres du 16 : son `CoursVeille`, 16 224,9939, était la clôture du
15/12 gravée dans masi_history, au dix-millième. L'état du marché du 16 ne
s'enregistrait pas ; le volume du 15 (246,3 M DH) était publié à côté d'un
indice du 16, et la garde a refusé quatre passages (09h55 → 12h55).

Charges utiles : celle du 16/12 à 13h18, relevée (valeurs réelles).
Aucun accès réseau.
"""
from __future__ import annotations

SEANCES = {"2026-12-14": 16371.5798, "2026-12-15": 16224.9939}

LIGNE_DU_16 = {"DateCotation": "15/12/2026 08:03:01", "Cours": 16198.0005,
               "CoursVeille": 16224.9939, "NbrTransaction": 1342,
               "Volume": 44936305.38}


def test_une_ligne_du_jour_datee_de_la_veille_est_redatee(ud):
    assert ud._dater_synthese_par_son_contenu(
        LIGNE_DU_16, "2026-12-15", seances=SEANCES, aujourd_hui="2026-12-16") == "2026-12-16"


def test_une_ligne_bien_datee_est_inchangee(ud):
    """Contre-épreuve : la synthèse du 15, dont la veille est la clôture du 14."""
    ligne = {**LIGNE_DU_16, "Cours": 16224.9939, "CoursVeille": 16371.5798}
    for jour in ("2026-12-15", "2026-12-16"):
        assert ud._dater_synthese_par_son_contenu(
            ligne, "2026-12-15", seances=SEANCES, aujourd_hui=jour) == "2026-12-15"


def test_un_passage_de_nuit_ne_date_pas_du_lendemain(ud):
    """Le 17 à 04h, la même ligne ne peut pas être celle du 17 : date inconnue."""
    assert ud._dater_synthese_par_son_contenu(
        LIGNE_DU_16, "2026-12-15", seances=SEANCES, aujourd_hui="2026-12-17") is None


def test_sans_transaction_la_date_reste_inconnue(ud):
    ligne = {**LIGNE_DU_16, "NbrTransaction": 0}
    assert ud._dater_synthese_par_son_contenu(
        ligne, "2026-12-15", seances=SEANCES, aujourd_hui="2026-12-16") is None


def test_le_lundi_suit_le_vendredi(ud):
    seances = {"2026-12-11": 16185.9506}
    ligne = {**LIGNE_DU_16, "CoursVeille": 16185.9506}
    assert ud._dater_synthese_par_son_contenu(
        ligne, "2026-12-11", seances=seances, aujourd_hui="2026-12-14") == "2026-12-14"


def test_une_date_inconnue_de_l_historique_est_inchangee(ud):
    assert ud._dater_synthese_par_son_contenu(
        LIGNE_DU_16, "2026-12-16", seances=SEANCES, aujourd_hui="2026-12-16") == "2026-12-16"


def test_l_etat_du_16_s_enregistre_sous_le_16(ud, tmp_path):
    """Bout en bout sur l'historique du marché : la ligne redatée crée la
    séance du 16 au lieu d'être refusée sous le 15."""
    from pipeline import marche_history as mh
    chemin = tmp_path / "marche.json"
    mh.enregistrer({**LIGNE_DU_16, "Volume": 246335926.79, "Cours": 16224.9939,
                    "CoursVeille": 16371.5798}, "2026-12-15", chemin=chemin,
                   aujourd_hui="2026-12-15")
    asof = ud._dater_synthese_par_son_contenu(
        LIGNE_DU_16, "2026-12-15", seances=SEANCES, aujourd_hui="2026-12-16")
    assert mh.enregistrer(LIGNE_DU_16, asof, chemin=chemin, aujourd_hui="2026-12-16")
    d = mh.dernier(chemin)
    assert d["date"] == "2026-12-16" and d["volume_mad"] == 44936305.38
