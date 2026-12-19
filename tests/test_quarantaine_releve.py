"""Quarantaine de la synthèse de séance — lot 1b-1 (19/12/2026).

Non-régression sur DEUX INCIDENTS RÉELS, rejoués sur les fichiers publiés ces
jours-là (tests/fixtures/incidents/, extraits de git, champs réduits) :

  16/11 — JET ENERGY (NRJ), cotée hors de notre registre. Avant #357, son
          montant n'était pas compté : on retire `volume_hors_registre_dh` et
          l'écart retrouve AU DIRHAM celui du journal du passage #4618
          (« écart de 17,154,277 »).
  16/12 — CDG sert la synthèse du 15/12 avec la date de la veille. On remet
          dans la synthèse le volume du 15/12 que le journal du passage #5011
          cite (« l'indice en publie 246,335,927 »).

Pour chacun : sans quarantaine, le contrôle échoue (contre-épreuve) ; avec,
l'écart est déclaré, la concentration retirée, le constat écrit — et la
déclaration n'est acceptée que si ses chiffres sont ceux mesurés.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from pipeline import briefing as bf  # noqa: E402
from pipeline import quarantaine_releve as qr  # noqa: E402

FX = RACINE / "tests" / "fixtures" / "incidents"


def _charger(jour):
    fx = json.loads((FX / f"synthese_{jour}.json").read_text(encoding="utf-8"))
    return fx["data"], fx["briefing"]


def _incident_16_11():
    d, b = _charger("2026-11-16")
    d["masi"]["volume_hors_registre_dh"] = 0
    d["masi"]["hors_registre"] = []
    b["veille"]["jour"]["volume_hors_registre_dh"] = 0
    return d, b


def _incident_16_12():
    d, b = _charger("2026-12-16")
    d["masi"]["volume_mad"] = 246_335_927.0
    b["veille"]["jour"]["volume_mad"] = 246_335_927.0
    return d, b


INCIDENTS = {"16/11 NRJ hors registre": _incident_16_11,
             "16/12 synthèse de la veille": _incident_16_12}


# ── Les fichiers du jour, tels que publiés après correctif, recoupent ───────

@pytest.mark.parametrize("jour", ["2026-11-16", "2026-12-16"])
def test_les_fichiers_publies_recoupent(jour):
    d, b = _charger(jour)
    assert qr.evaluer(d, b) == []


# ── Contre-épreuve : l'incident rejoué échoue sans quarantaine ──────────────

def test_16_11_rejoue_l_ecart_exact_du_journal():
    d, b = _incident_16_11()
    a = next(x for x in qr.evaluer(d, b) if x["controle"] == "total_briefing")
    assert a["ecart_dh"] == 17_154_277          # passage #4618, au dirham
    assert a["total_titres_dh"] == 118_475_460  # « le briefing totalise 118,475,460 DH »


def test_16_12_rejoue_la_synthese_de_la_veille():
    d, b = _incident_16_12()
    echecs = {x["controle"]: x for x in qr.evaluer(d, b)}
    assert echecs["total_briefing"]["volume_operateur_dh"] == 246_335_927
    assert "titres_du_releve" in echecs


# ── Avec quarantaine : déclaré, retiré, écrit ───────────────────────────────

@pytest.mark.parametrize("nom", INCIDENTS)
def test_la_quarantaine_declare_et_retire(nom):
    d, b = INCIDENTS[nom]()
    total_avant = b["concentration"]["total_dh"]
    q = qr.appliquer(d, b)
    assert q and q["statut"] == "non_recoupe"
    assert d["masi"]["recoupement"] == b["recoupement"] == q
    assert b["concentration"] is None
    assert b["constats"][0].startswith(qr.PREFIXE_CONSTAT)
    assert not any(c.startswith(qr.PREFIXE_CONCENTRATION) for c in b["constats"])
    # Les cours, eux, ne sont pas touchés.
    assert all("price" in t for t in d["tickers"])
    # Les chiffres déclarés sont ceux que le test de la garde recalcule.
    c2 = bf.concentration(d["tickers"], b["seance"])
    assert c2["total_dh"] == total_avant
    vol = d["masi"]["volume_mad"]
    assert qr.declaration_conforme(d, b, "total_briefing",
                                   c2["total_dh"] + (d["masi"]["volume_hors_registre_dh"] or 0), vol)


@pytest.mark.parametrize("nom", INCIDENTS)
def test_une_declaration_aux_chiffres_faux_bloque(nom):
    d, b = INCIDENTS[nom]()
    qr.appliquer(d, b)
    vol = d["masi"]["volume_mad"]
    c2 = bf.concentration(d["tickers"], b["seance"])
    assert not qr.declaration_conforme(d, b, "total_briefing", c2["total_dh"] + 5_000, vol)
    # Déclaration présente dans data.json mais pas dans le briefing.
    b2 = copy.deepcopy(b)
    b2.pop("recoupement")
    assert not qr.declaration_conforme(d, b2, "total_briefing", c2["total_dh"], vol)
    # Concentration laissée en place : l'écran afficherait une part fausse.
    b3 = copy.deepcopy(b)
    b3["concentration"] = {"total_dh": 1}
    assert not qr.declaration_conforme(d, b3, "total_briefing", c2["total_dh"], vol)


def test_sans_declaration_rien_n_est_conforme():
    d, b = _incident_16_12()
    assert not qr.declaration_conforme(d, b, "total_briefing", 0, 0)


def test_ne_touche_rien_quand_tout_recoupe():
    d, b = _charger("2026-12-16")
    avant = (copy.deepcopy(d), copy.deepcopy(b))
    assert qr.appliquer(d, b) is None
    assert (d, b) == avant


def test_phrase_sans_mot_d_action_ni_cause():
    d, b = _incident_16_12()
    p = qr.phrase(qr.evaluer(d, b)[0])
    assert "M DH" in p and "écart" in p
    for mot in ("ACHETER", "ÉVITER", "SURVEILLER", "parce que", "en raison"):
        assert mot.lower() not in p.lower()


# ── Branchement dans le moteur ──────────────────────────────────────────────

def test_le_moteur_applique_la_quarantaine_avant_la_redaction_et_l_ecriture():
    src = (RACINE / "update_data.py").read_text(encoding="utf-8")
    i_comp = src.index("_b = _brief_dater(_brief(output)")
    i_q = src.index("_q = _quarantaine(output, _b)")
    i_red = src.index("_rediger(_b, _anc)")
    i_ecr = src.index("_brief_ecrire(_b)")
    assert i_comp < i_q < i_red < i_ecr
    # data.json est réécrit avec la déclaration.
    bloc = src[i_q:i_red]
    assert "OUTPUT.write_text(json.dumps(output" in bloc


def test_module_bibliotheque_standard_seulement():
    import re
    s = (RACINE / "pipeline" / "quarantaine_releve.py").read_text(encoding="utf-8")
    assert set(re.findall(r"^\s*(?:from|import) ([a-zA-Z_]+)", s, re.M)) <= {"__future__", "math"}
