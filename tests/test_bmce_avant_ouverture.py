#!/usr/bin/env python3
"""BMCE ne date pas sa page : une heure qui n'est pas encore arrivée est d'hier.

⚠️ L'INCIDENT DU 11/12/2026
──────────────────────────
À 09h04, avant l'ouverture de 09h30, le tableau de BMCE Capital Bourse servait
la séance du 10/12, avec ses heures de dernier échange de la veille (15h2x). La
page ne porte pas de date : le moteur la datait du jour du relevé, le 11. CDG
et IDBourse disaient le 10 ; BMCE a porté la séance de référence au 11, et 27
bougies « du 11 » ont été écrites avant l'ouverture — extrêmes et quantités de
la veille. Le détecteur de copie ne les voyait pas : le cours BMCE (dernier
échange) n'est pas notre clôture. Quatre passages de l'après-midi ont ensuite
été refusés par la garde de publication.

Ces tests n'appellent pas le réseau et fixent l'instant du relevé.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

UTC0 = timezone(timedelta(0))


def _ligne(nom, heure, cours):
    cellules = (nom, heure, cours, cours, "+0,00%", "100", "10 000,00", cours, cours)
    return "<tr>" + "".join(f"<td>{c}</td>" for c in cellules) + "</tr>"


LIBELLES = {"DOUJAPROMADDOHA": "ADH", "BANQUECENTRALEPOPULAIRE": "BCP",
            "ATTIJARIWAFABANK": "ATW"}

# Le relevé de 09h04 : toutes les heures sont celles de la veille.
PAGE_AVANT_OUVERTURE = "<table>" + _ligne("Addoha", "15:28:03", "34,40") \
    + _ligne("BCP", "15:29:41", "245,80") + "</table>"

# Un relevé en séance : ADH a échangé à 10h12, BCP pas encore (heure d'hier).
PAGE_EN_SEANCE = "<table>" + _ligne("Addoha", "10:12:30", "34,60") \
    + _ligne("BCP", "15:29:41", "245,80") + "</table>"


def _sources_au_10():
    """IDBourse et CDG d'accord sur la séance du 10, comme le 11/12 à 09h04.
    CDG ne cote ici qu'ATW : ADH et BCP restent à combler par BMCE."""
    lp = {s: {"price": p, "asof": "2026-12-10", "src": "idbourse", "cap": 1000}
          for s, p in (("ADH", 34.40), ("BCP", 245.0), ("ATW", 700.0))}
    cdg = {"ATW": {"price": 700.0, "asof": "2026-12-10"}}
    return lp, cdg


def test_avant_l_ouverture_aucune_ligne_n_est_datee_du_jour(ud):
    lu = ud._bmce_parser(PAGE_AVANT_OUVERTURE, LIBELLES,
                         maintenant=datetime(2026, 12, 11, 9, 4, tzinfo=UTC0))
    assert lu == {}, f"lignes de la veille datées du 11/12 : {lu}"


def test_en_seance_seul_le_titre_qui_a_echange_est_du_jour(ud):
    lu = ud._bmce_parser(PAGE_EN_SEANCE, LIBELLES,
                         maintenant=datetime(2026, 12, 11, 10, 30, tzinfo=UTC0))
    assert set(lu) == {"ADH"}
    assert lu["ADH"]["asof"] == "2026-12-11" and lu["ADH"]["price"] == 34.60


def test_apres_la_cloture_la_page_entiere_est_du_jour(ud):
    lu = ud._bmce_parser(PAGE_AVANT_OUVERTURE, LIBELLES,
                         maintenant=datetime(2026, 12, 11, 16, 0, tzinfo=UTC0))
    assert set(lu) == {"ADH", "BCP"}
    assert {v["asof"] for v in lu.values()} == {"2026-12-11"}


def test_la_seance_de_reference_ne_peut_plus_avancer_avant_l_ouverture(ud):
    """Le chemin complet de l'incident : CDG et IDBourse au 10, BMCE lue à 09h04.
    La séance de référence doit rester au 10 — elle passait au 11."""
    bmce = ud._bmce_parser(PAGE_AVANT_OUVERTURE, LIBELLES,
                           maintenant=datetime(2026, 12, 11, 9, 4, tzinfo=UTC0))
    lp, cdg = _sources_au_10()
    ref = ud.fusionner_cotations(lp, "2026-12-10", cdg=cdg, bmce=bmce,
                                 lignes_cdg=[])
    assert ref == "2026-12-10"
    assert {v["asof"] for v in lp.values()} == {"2026-12-10"}


def test_controle_negatif_sans_la_garde_la_seance_avancait(ud):
    """⚠️ Contre-épreuve : la même page datée sans tenir compte des heures
    porte la séance au 11 — c'est le défaut que ce fichier couvre."""
    bmce = ud._bmce_parser(PAGE_AVANT_OUVERTURE, LIBELLES,
                           maintenant=datetime(2026, 12, 11, 16, 0, tzinfo=UTC0))
    lp, cdg = _sources_au_10()
    assert ud.fusionner_cotations(lp, "2026-12-10", cdg=cdg, bmce=bmce,
                                  lignes_cdg=[]) == "2026-12-11"
