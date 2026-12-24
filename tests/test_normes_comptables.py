"""Une norme comptable par société et par exercice, et aucune évolution à travers un changement.

Demande d'Abd Moutalib du 24/12/2026 : consulter les règles que chaque société
applique (IFRS, normes marocaines…) au lieu d'un calcul unifié.
"""
import glob
import json
import os
import re

import pytest

from pipeline import etats_publies as ep

REG = json.load(open("pipeline/normes_comptables.json", encoding="utf-8"))
DOSSIERS = sorted(glob.glob("datasets/etats_financiers/*.json"))
BASE = ("chiffre_affaires", "resultat_net_part_groupe", "resultat_net_ensemble",
        "capitaux_propres_part_groupe", "resultat_exploitation")


def _famille(ref):
    r = str(ref)
    if ref is None or "gestion" in r:
        return None
    if "IFRS" in r:
        return "IFRS"
    return "TUNISIE" if "tunisien" in r else "MAROC"


@pytest.mark.parametrize("chemin", DOSSIERS, ids=lambda c: os.path.basename(c)[:-5])
def test_chaque_periode_chiffree_a_sa_norme(chemin):
    d = json.load(open(chemin, encoding="utf-8"))
    t = d["ticker"]
    normes = REG["titres"].get(t, {}).get("periodes", {})
    for p, x in (d.get("periodes") or {}).items():
        for k in BASE:
            c = x["donnees"].get(k) or {}
            if c.get("valeur_mdh") is None:
                continue
            n = normes.get(p)
            assert n in REG["libelles"], f"{t} {p} : norme absente du registre"
            fam = "IFRS" if n.startswith("IFRS") else "TUNISIE" if n == "SCE_TUNISIE" else "MAROC"
            lue = _famille(c.get("referentiel"))
            assert lue in (None, fam), f"{t} {p} {k} : dossier {c['referentiel']!r}, registre {n}"
            if c.get("perimetre") is None:          # somme calculée : le périmètre est sur ses composantes
                continue
            if c.get("autre_perimetre"):            # Atlanta : total imprimé au social seulement, dit dans la note
                assert c.get("note"), f"{t} {p} {k} : autre périmètre sans note"
                continue
            social = c["perimetre"] == "social"
            assert social == n.endswith("_SOCIAL"), f"{t} {p} {k} : périmètre {c.get('perimetre')}, registre {n}"


def test_chaque_societe_cite_la_piece_ou_dit_son_absence():
    for t, e in REG["titres"].items():
        assert e.get("piece", {}).get("page") or e.get("piece_absente"), t
        assert e["masi_screener"], t


def test_aucune_evolution_a_travers_un_changement():
    vus = 0
    for f in glob.glob("datasets/etats_publies/*.json"):
        e = json.load(open(f, encoding="utf-8"))
        for v in (e.get("vues") or {}).values():
            an = {int(p["cle"][-4:]): i for i, p in enumerate(v["periodes"])}
            for a, i in an.items():
                if a - 1 not in an or v["periodes"][i].get("norme") == v["periodes"][an[a - 1]].get("norme"):
                    continue
                vus += 1
                for cle, cs in v["cellules"].items():
                    if cle not in ep.HORS_NORME:
                        assert "g" not in cs[i], f"{e['ticker']} {v['periodes'][i]['cle']} {cle}"
    assert vus >= 17


def test_le_nom_du_site_compare_ne_sort_pas_du_registre():
    for f in glob.glob("datasets/etats_publies/*.json"):
        assert not re.search(r"masi.?screener|ms-screener", open(f, encoding="utf-8").read(), re.I), f
