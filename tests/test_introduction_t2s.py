"""T2S GROUP HOLDING, introduite le 27/07/2026 — inscrite au registre le 17/12.

Le registre des introductions a été créé le 17/11/2026 pour NRJ. T2S, cotée
depuis le 27/07, relevait déjà du plafond de ±20 % de la décision AMMC du
23/06/2026, mais n'y avait pas été portée. Ce qui est vérifié, chaque fois avec
le cas qui doit rester refusé :
1. l'entrée vient de la pièce (note d'opération, empreinte dans l'index) et se
   recoupe par le calcul (clé ISIN, nombre d'actions, relevé de l'opérateur) ;
2. le plafond vaut ±20 % pendant les cinq premières séances — le 30/07, fête
   du Trône, n'en est pas une —, ±10 % ensuite ;
3. la première séance (+19,98 % sur 223) se lit contre le prix d'introduction,
   et une variation au-delà de 20 % reste refusée.
"""
import json
import logging
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
logging.disable(logging.CRITICAL)

import bvc_config as C  # noqa: E402

NOTE = "T2S_IPO_NO_021_2026.pdf"
NOTE_SHA256 = "d6a56e3844b4deaa45c8aa733d34d3d77b5eedb95b5d08caeafed1da9a54ae88"


def _cle_isin_valide(isin: str) -> bool:
    chiffres = "".join(str(int(c, 36)) for c in isin[:-1])
    total = 0
    for i, ch in enumerate(reversed(chiffres)):
        n = int(ch)
        if i % 2 == 0:
            n = n * 2 - 9 if n * 2 > 9 else n * 2
        total += n
    return (10 - total % 10) % 10 == int(isin[-1])


def test_entree_inscrite_sur_piece():
    assert C.ISIN_MAP["T2S"] == "MA0000012858"
    assert _cle_isin_valide(C.ISIN_MAP["T2S"])
    assert not _cle_isin_valide("MA0000012857"), "contrôle négatif de la clé"
    e = C.INTRODUCTIONS["T2S"]
    assert (e["date"], e["prix"], e["actions"]) == ("2026-07-27", 223.0, 21_785_174)
    # note p. 43 : 20 215 668 actions avant, 1 569 506 émises
    assert 20_215_668 + 1_569_506 == e["actions"]
    assert NOTE in e["url"] and "VI/EM/021/2026" in e["source"]
    index = json.loads((RACINE / e["piece"]).read_text(encoding="utf-8"))
    note = next(p for p in index["pieces"] if p["fichier"] == NOTE)
    assert note["sha256"] == NOTE_SHA256 and note["url"] == e["url"]


def test_meme_nombre_que_le_releve_de_l_operateur():
    """Le registre ne fait pas concurrence au relevé : même nombre à la date de
    l'opération. L'augmentation réservée aux dirigeants (+798 944) vient après
    et vit dans ACTIONS_BOURSE, pas ici."""
    import update_data as ud
    assert ud.ACTIONS_OPERATEUR["T2S"] == C.INTRODUCTIONS["T2S"]["actions"]
    assert ud.ACTIONS_BOURSE["T2S"] == C.INTRODUCTIONS["T2S"]["actions"] + 798_944


def test_plafond_selon_le_rang_de_seance():
    # 30/07 : fête du Trône, pas une séance — la 5e séance est le lundi 03/08
    attendu = {"2026-07-27": 20.0, "2026-07-28": 20.0, "2026-07-29": 20.0,
               "2026-07-31": 20.0, "2026-08-03": 20.0, "2026-08-04": 10.0}
    assert {d: C.plafond_variation_pct("T2S", d) for d in attendu} == attendu
    assert C.seances_depuis_introduction("T2S", "2026-08-03") == 5
    assert C.seances_depuis_introduction("T2S", "2026-07-24") is None, "avant l'admission"
    assert C.plafond_variation_pct("T2S", "2026-12-17") == 10.0


def test_premiere_seance_sur_le_prix_d_introduction():
    import update_data as ud
    bougies = json.loads((RACINE / "pipeline" / "candles" / "T2S.json").read_text(encoding="utf-8"))
    premiere = bougies[0]
    assert (premiere["d"], premiere["c"]) == ("2026-07-27", 267.55)
    jour = C.INTRODUCTIONS["T2S"]["date"]
    assert ud.reference_d_admission("T2S", jour) == 223.0
    assert ud.reference_d_admission("T2S", "2026-07-28") is None
    assert ud.recalculer_variation("T2S", 267.55, 0.0, None, jour, jour) == 19.98
    # contrôle négatif : au-delà de 20 % sur le prix d'introduction, refusé
    assert ud.recalculer_variation("T2S", 270.0, 0.0, None, jour, jour) == 0.0


def test_bornes_de_la_fiche():
    from pipeline.niveaux import bornes_reglementaires
    assert bornes_reglementaires(267.55, "T2S", "2026-07-27")["pct"] == 20.0
    # séance 5 publiée (03/08) : la prochaine est la 6e, de nouveau ±10 %
    assert bornes_reglementaires(238.75, "T2S", "2026-08-03")["pct"] == 10.0
