#!/usr/bin/env python3
"""Label'Vie (LBV) → Label Vie Groupe (LBG), le 15/12/2026.

CE QUI EST ÉTABLI SUR PIÈCE (datasets/pieces/LBV/index.json, PDF non commités)
──────────────────────────────────────────────────────────────────────────────
- avis de la Bourse AV-2026-147 du 27/11/2026, p. 2 : libellé LABEL VIE GROUPE,
  ticker LBG, première cotation le 15/12/2026 ; étape 7 : admission de LBG et
  radiation de Label'Vie le même jour ;
- prospectus VI/EM/035/2026 : p. 14, 8 actions Retail Holding pour 11 Label'Vie,
  1 056 736 actions admises ; p. 15, ISIN MA0000012908 ; p. 21 et p. 25,
  capital de 1 168 395 à 2 225 131 actions ;
- prospectus de fusion VI/EM/034/2026 : p. 25, dissolution de Label'Vie ;
  p. 37, 2 893 957 actions Label'Vie ; p. 39, 1 440 935 détenues par Retail Holding.

⚠️ AUCUN EFFET AVANT LE 15/12 : chaque contrôle est posé la veille (rien ne
bouge) et le jour même (la bascule a lieu).
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

import bvc_config as C  # noqa: E402

VEILLE, JOUR = "2026-12-14", "2026-12-15"


def _isin_valide(isin: str) -> bool:
    chiffres = "".join(str(int(c, 36)) for c in isin[:-1])
    total = 0
    for i, ch in enumerate(reversed(chiffres)):
        d = int(ch) * (2 if i % 2 == 0 else 1)
        total += d - 9 if d > 9 else d
    return (10 - total % 10) % 10 == int(isin[-1])


# ── le registre ──────────────────────────────────────────────────────────

def test_l_isin_de_lbg_est_celui_du_prospectus_et_sa_cle_est_juste():
    assert C.ISIN_MAP["LBG"] == "MA0000012908"
    assert _isin_valide("MA0000012908")
    assert list(C.ISIN_MAP.values()).count("MA0000012908") == 1


def test_l_entree_lbv_est_archivee_pas_modifiee():
    """Accord R2 : ajouter LBG, retirer ou remplacer LBV — rien d'autre. LBV
    est gardée telle quelle, comme TIM : on archive une valeur radiée."""
    assert C.ISIN_MAP["LBV"] == "MA0000011801"


def test_nom_secteur_code_officiel():
    assert C.COMPANY_NAMES["LBG"] == "Label Vie Groupe"
    assert C.COMPANY_SECTORS["LBG"] == C.COMPANY_SECTORS["LBV"] == "Distribution"
    assert C.IDB_TICKER_MAP["LBG"] == "LBG"
    assert list(C.IDB_TICKER_MAP.values()).count("LBG") == 1


def test_la_conversion_est_sourcee_et_coherente():
    c = C.CONVERSIONS["LBV"]
    assert c["vers"] == "LBG" and c["date"] == JOUR
    assert c["parite"] == {"nouvelles": 8, "anciennes": 11}
    assert c["facteur_cours"] == c["parite"]["anciennes"] / c["parite"]["nouvelles"] == 11 / 8
    assert "AV-2026-147" in c["source"] and "VI/EM/035/2026" in c["source"]
    index = json.loads((RACINE / c["piece"]).read_text(encoding="utf-8"))
    fichiers = {x["fichier"] for x in index["pieces"]}
    assert {x["piece"] for x in c["citations"]} <= fichiers


def test_l_arithmetique_des_pieces_se_recoupe():
    """1 056 736 actions nouvelles = (2 893 957 − 1 440 935) actions LBV hors
    Retail Holding, moins 10 rompus, × 8/11 ; et 1 168 395 + 1 056 736 =
    2 225 131. Les « au plus 10 actions » non converties (p. 23) en découlent."""
    hors_rh = 2_893_957 - 1_440_935
    assert hors_rh % 11 == 10
    assert (hors_rh - 10) * 8 // 11 == 1_056_736 == C.INTRODUCTIONS["LBG"]["actions_admises"]
    assert 1_168_395 + 1_056_736 == C.INTRODUCTIONS["LBG"]["actions"]


# ── R11 : l'historique n'est pas rattaché ────────────────────────────────

def test_l_historique_de_lbv_n_est_pas_rattache():
    assert C.CONVERSIONS["LBV"]["historique"] == "non_rattache"
    # ⚠️ 15/12/2026 — ce test exigeait qu'AUCUN fichier n'existe : vrai jusqu'à
    # la première séance de LBG, faux dès qu'elle a coté. Ce qu'il protège, c'est
    # que la série ne soit pas fabriquée à partir de LBV : aucune séance de LBG
    # avant sa date d'admission.
    f = RACINE / "pipeline" / "candles" / "LBG.json"
    if f.exists():
        serie = json.loads(f.read_text(encoding="utf-8"))
        avant = [b["d"] for b in serie if str(b["d"])[:10] < C.CONVERSIONS["LBV"]["date"]]
        assert not avant, (
            f"aucune série LBG ne doit être fabriquée à partir de LBV : séances "
            f"antérieures au 15/12 {avant[:5]}")
    assert "LBG" not in C.SPLITS and "LBV" not in C.SPLITS, (
        "la conversion n'est pas un split : rien à rétro-ajuster dans la série de LBV")


# ── l'univers bascule PAR LA DATE ────────────────────────────────────────

@pytest.mark.parametrize("jour", ("2026-12-01", "2026-12-04", VEILLE))
def test_avant_le_15_12_l_univers_ne_change_pas(jour):
    u = C.univers_au(jour)
    assert u == C._TICKERS_ALL_ECRITS
    assert "LBV" in u and "LBG" not in u
    assert "LBV" not in C.radiees_au(jour)


@pytest.mark.parametrize("jour", (JOUR, "2026-12-16", "2027-01-04"))
def test_a_partir_du_15_12_lbg_remplace_lbv_a_la_meme_place(jour):
    u = C.univers_au(jour)
    assert "LBG" in u and "LBV" not in u
    # une introduction inscrite d'avance (Watec, 24/12) s'ajoute à sa date
    ajoutees = {t for t in u if t not in C._TICKERS_ALL_ECRITS} - {"LBG"}
    assert all(C.INTRODUCTIONS[t]["date"] <= jour for t in ajoutees)
    assert len(u) == len(C._TICKERS_ALL_ECRITS) + len(ajoutees)
    assert u.index("LBG") == C._TICKERS_ALL_ECRITS.index("LBV")
    assert C.radiees_au(jour)["LBV"]["date"] == JOUR


def _au(jour: str, code: str) -> str:
    env = {**os.environ, "BVC_DATE_ANALYSE": jour}
    r = subprocess.run([sys.executable, "-c", code], cwd=RACINE, env=env,
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-2000:]
    return r.stdout.strip()


@pytest.mark.parametrize("jour,attendu", ((VEILLE, "LBV"), (JOUR, "LBG")))
def test_le_moteur_collecte_l_univers_de_sa_date(jour, attendu):
    """Rejeu daté : bvc_config ET update_data voient l'univers du jour."""
    sortie = _au(jour, "import bvc_config as c, update_data as u;"
                       "print(sorted({'LBV','LBG'} & set(c.TICKERS_ALL)), sorted({'LBV','LBG'} & set(u.TICKERS)),"
                       " u.TICKER_INFO.get('LBG', {}).get('name'), 'LBV' in c.VALEURS_RADIEES)")
    assert sortie.startswith(f"['{attendu}'] ['{attendu}']")
    assert sortie.endswith("Label Vie Groupe True" if attendu == "LBG" else "None False")


# ── l'admission : plafond de ±20 % pendant cinq séances ──────────────────

def test_le_plafond_d_admission_ne_joue_qu_a_partir_du_15_12():
    """Le 15/12/2026 est un MARDI : les cinq séances à ±20 % sont les 15, 16,
    17, 18 et le LUNDI 21/12 ; le samedi 19 et le dimanche 20 ne comptent pas.
    ±10 % à partir du mardi 22/12 (sixième séance)."""
    from datetime import date
    assert [date.fromisoformat(d).weekday() for d in ("2026-12-15", "2026-12-19", "2026-12-21")] \
        == [1, 5, 0], "mardi 15, samedi 19, lundi 21"
    assert C.seances_depuis_introduction("LBG", VEILLE) is None
    assert [(d, C.plafond_variation_pct("LBG", d)) for d in
            ("2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-21")] == [
        ("2026-12-15", 20.0), ("2026-12-16", 20.0), ("2026-12-17", 20.0),
        ("2026-12-18", 20.0), ("2026-12-21", 20.0)]
    # Le samedi 19 n'est pas une séance : il ne fait pas avancer le compte.
    assert C.seances_depuis_introduction("LBG", "2026-12-18") == 4
    assert C.seances_depuis_introduction("LBG", "2026-12-19") == 4
    assert C.seances_depuis_introduction("LBG", "2026-12-20") == 4
    assert C.seances_depuis_introduction("LBG", "2026-12-21") == 5, "lundi 21/12 : cinquième séance"
    assert C.seances_depuis_introduction("LBG", "2026-12-22") == 6
    assert C.plafond_variation_pct("LBG", "2026-12-22") == 10.0, "sixième séance : ±10 %"
    # LBV n'est pas une admission : son plafond ne change jamais.
    assert C.plafond_variation_pct("LBV", "2026-12-03") == 10.0


# ── R9 : la variation de la séance 1 se lit sur le cours d'admission ─────

def test_la_variation_du_15_12_se_calcule_sur_le_cours_d_admission():
    """Cas mesuré par la relecture : la source sert 5 100 avec chg=0 et vol=120.
    Sans bougie avant le 15/12, le `chg` de la source passait tel quel : 0,00 %
    publié au lieu de +1,61 % sur 5 019 (R9)."""
    import pandas as pd
    import update_data as ud
    assert round((5100 - 5019) / 5019 * 100, 2) == 1.61
    assert ud.reference_d_admission("LBG", JOUR) == 5019.0
    for bougies in (None, pd.DataFrame()):
        assert ud.recalculer_variation("LBG", 5100.0, 0.0, bougies, JOUR, JOUR) == 1.61
    # la variation de la source, quand elle est juste, n'est pas changée
    assert ud.recalculer_variation("LBG", 5100.0, 1.61, None, JOUR, JOUR) == 1.61
    # cours égal au cours d'admission : 0,00 % est alors une mesure, pas un repli
    assert ud.recalculer_variation("LBG", 5019.0, 0.0, None, JOUR, JOUR) == 0.0


def test_le_plafond_de_20_pct_s_applique_sur_le_cours_d_admission_des_la_seance_1():
    import update_data as ud
    # +19,98 % et −19,98 % : dans le plafond de la séance 1
    assert ud.recalculer_variation("LBG", 6021.8, 0.0, None, JOUR, JOUR) == 19.98
    assert ud.recalculer_variation("LBG", 4016.2, 0.0, None, JOUR, JOUR) == -19.98
    # +15 % : au-delà de ±10 % (R10 ordinaire), en deçà de ±20 % — conservé
    assert ud.recalculer_variation("LBG", 5771.85, 0.0, None, JOUR, JOUR) == 15.0
    # contrôle négatif : +25 % sur 5 019 reste refusé (cours suspect)
    assert ud.recalculer_variation("LBG", 6273.75, 0.0, None, JOUR, JOUR) == 0.0


def test_le_cours_d_admission_ne_sert_que_le_jour_de_l_admission():
    """La veille, LBG n'existe pas ; le lendemain, la clôture du 15/12 redevient
    la référence ordinaire (la bougie du jour 1)."""
    import pandas as pd
    import update_data as ud
    assert ud.reference_d_admission("LBG", VEILLE) is None
    assert ud.reference_d_admission("LBG", "2026-12-16") is None
    assert ud.reference_d_admission("LBG", "") is None
    assert ud.reference_d_admission("LBV", JOUR) is None, "LBV n'est pas une admission"
    j1 = pd.DataFrame([{"d": JOUR, "o": 5019.0, "h": 5150.0, "l": 5000.0, "c": 5100.0, "v": 120}])
    # 16/12 : +2 % sur la clôture du 15/12 (5 100), et non +3,65 % sur 5 019
    assert ud.recalculer_variation("LBG", 5202.0, 0.0, j1, "2026-12-16", "2026-12-16") == 2.0


def test_nrj_et_lph_ne_changent_pas():
    """Introductions passées. Hors de leur jour d'admission, la fonction ne
    rend rien ; le jour même, elle redonne la variation de la source (NRJ
    171,55 sur 143 : +19,97 % ; LPH 300 sur 341 : −12,02 %), recoupée sur la
    première bougie relevée chez l'opérateur."""
    import pandas as pd
    import update_data as ud
    for t, jour, lendemain, attendu in (("NRJ", "2026-11-16", "2026-11-17", 19.97),
                                        ("LPH", "2026-11-25", "2026-11-26", -12.02)):
        premiere = json.loads((RACINE / "pipeline" / "candles" / f"{t}.json").read_text(encoding="utf-8"))[0]
        assert premiere["d"] == jour == C.INTRODUCTIONS[t]["date"]
        assert ud.reference_d_admission(t, jour) == C.INTRODUCTIONS[t]["prix"]
        assert ud.recalculer_variation(t, premiere["c"], attendu, None, jour, jour) == attendu
        for autre in (lendemain, "2026-12-08", JOUR):
            assert ud.reference_d_admission(t, autre) is None
    # deuxième séance de LPH : le résultat de tests/test_introduction_lph.py est inchangé
    b = pd.DataFrame([{"d": "2026-11-25", "o": 305.0, "h": 333.0, "l": 300.0, "c": 300.0, "v": 358274}])
    assert ud.recalculer_variation("LPH", 255.0, 0.0, b, "2026-11-26", "2026-11-26") == -15.0


# ── Score BVC au 15/12 : NON_CALCULABLE (R8 : on fige, on ne touche pas) ─

def test_le_score_bvc_de_lbg_sort_non_calculable_le_15_12():
    """Le 15/12 (mardi), le score publié est celui de la semaine close le
    vendredi 11/12 : LBG n'a aucune séance jusque-là. Il sort donc
    NON_CALCULABLE, motif « aucune séance échangée… », et non « historique
    limité ». Comportement figé ici ; le score n'est pas modifié (R8)."""
    from pipeline import score_bvc as S
    seances = ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", JOUR]
    fin = S.fin_de_semaine_close(seances, JOUR)
    assert fin == "2026-12-11"
    rec = {"symbol": "LBG", "price": 5100.0, "chg": 1.61, "vol": 120,
           "_meta": {"prix_asof": JOUR, "stale": False, "suspendu": False}}
    j1 = [{"d": JOUR, "o": 5019.0, "h": 5150.0, "l": 5000.0, "c": 5100.0, "v": 120}]
    out = S.score_titre_bvc_semaine(rec, j1, fin)
    assert out["etat"] == "NON_CALCULABLE" and out["valeur"] is None
    assert out["motif"] == "aucune séance échangée jusqu'à la clôture de la semaine du 11/12/2026"
    assert "historique" not in out["motif"]
    assert out["semaine"] == {"fin": fin, "cours_du": None, "cours": None}


def test_le_cours_d_admission_est_celui_de_l_avis_pas_notre_produit():
    """Avis AV-2026-149 du 04/12/2026, p. 1 : 5 019,00 MAD. Le produit exact de
    la clôture du 03/12 (3 650, bulletin de la cote n° 224) par 11/8 vaut
    5 018,75 : la Bourse arrondit, et c'est son chiffre qui fait foi (R11)."""
    e = C.INTRODUCTIONS["LBG"]
    assert e["prix"] == 5019.0
    assert 3650 * 11 / 8 == 5018.75 != e["prix"]
    assert abs(e["prix"] - 3650 * C.CONVERSIONS["LBV"]["facteur_cours"]) < 0.5, "arrondi, pas autre chose"
    assert "11/8" in e["prix_formule"] and "AV-2026-149" in e["source"]
    assert e["url"].endswith("/avis/2026-12/av-2026-149_fr.pdf")
    assert e["prix_citation"] == {"page": 1, "texte": "le prix ressort à 5.019,00 MAD par action."}
    index = json.loads((RACINE / e["piece"]).read_text(encoding="utf-8"))
    x = {p["url"]: p for p in index["pieces"]}[e["url"]]
    assert x["sha256"] == e["prix_sha256"] and x["commitable"] is False


# ── la fiche ─────────────────────────────────────────────────────────────

def test_la_fiche_de_lbg_explique_la_conversion_a_partir_du_15_12():
    from pipeline.fiche_comptes import a_savoir
    assert [f for f in a_savoir("LBG", {}, VEILLE) if f["nature"] == "conversion"] == []
    f = [f for f in a_savoir("LBG", {}, JOUR) if f["nature"] == "conversion"]
    assert len(f) == 1 and f[0]["date"] == JOUR and f[0]["pages"] == [1, 2]
    assert "8 actions LBG pour 11 actions LBV" in f[0]["texte"]
    assert "n'est pas rattaché" in f[0]["texte"]
    # Rien sur la fiche de LBV avant sa radiation (hors la suspension du 04/12).
    assert [x for x in a_savoir("LBV", {}, VEILLE) if x["nature"] == "conversion"] == []


# ── le terminal ──────────────────────────────────────────────────────────

def test_le_terminal_retire_une_ligne_absente_de_data_json():
    """Le 15/12, LBV quitte data.json ; sa ligne de libellés (STATIC) ne doit
    pas rester à l'écran sans cours ni score."""
    s = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    assert "const base=complet?prev.filter(s=>liveMap[s.symbol||s.ticker]):prev;" in s
    assert "mergeLive(m,true);" in s
    assert "mergeLive(liveMap);" in s, "l'overlay live (cours seuls) ne retire rien"
