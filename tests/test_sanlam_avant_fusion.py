"""Sanlam (SAF) : le semestre d'AVANT la fusion du 02/07/2026, sur la fiche seulement.

Décision d'Abd Moutalib du 19/12/2026 (option A) : afficher les comptes du
S1 2026 avec la mention « Sanlam seul, avant fusion du 02/07 », et le PER et
le P/B en « n.s. » avec leur raison.

Ce que ces tests gardent :
  · le relevé est dans `_avant_fusion`, PAS dans `titres` : il n'alimente ni
    le résultat sur douze mois, ni le BPA, ni le PER, ni la note ;
  · le motif d'exclusion reste dans `_ecartes` ;
  · chaque chiffre est celui de `datasets/etats_financiers/SAF.json` (relevé
    sur pièce, document et page) ;
  · la mention de périmètre est la PREMIÈRE réserve ;
  · PER et P/B portent un motif « n.s. », et le terminal le lit.
"""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from pipeline import fiche_comptes as F  # noqa: E402

S1 = json.loads((RACINE / "datasets" / "resultats_s1_2026.json").read_text(encoding="utf-8"))
EF = json.loads((RACINE / "datasets" / "etats_financiers" / "SAF.json").read_text(encoding="utf-8"))
AV = S1["_avant_fusion"]["SAF"]


def _bloc():
    x = [{"symbol": "SAF", "_meta": {}}]
    return F.annexer_fiche(x)["SAF"]["comptes_s1"]


def test_hors_de_titres_et_toujours_ecarte():
    assert "SAF" not in S1["titres"]
    assert "SAF" in S1["_ecartes"]
    # Un champ qui ferait entrer le titre dans le calcul sur douze mois est absent.
    for cle in ("rnpg_exercice_2025", "actions", "capitaux_propres_pg_30_06_2026"):
        assert cle not in AV, cle


def test_chiffres_recopies_des_etats_releves():
    h25 = EF["periodes"]["H1-2025"]["donnees"]
    h26 = EF["periodes"]["H1-2026"]["donnees"]
    assert AV["rnpg_s1_2026"] == h26["resultat_net_part_groupe"]["valeur_mdh"] == -88.608
    assert AV["rnpg_s1_2025"] == h25["resultat_net_part_groupe"]["valeur_mdh"] == 1177.155
    assert AV["ca_s1_2026"] == h26["chiffre_affaires"]["valeur_mdh"] == 4181.242
    assert AV["ca_s1_2025"] == h25["chiffre_affaires"]["valeur_mdh"] == 3378.468
    # Document et page de chaque chiffre, tels que l'état relevé les cite.
    assert h26["resultat_net_part_groupe"]["document"] == "Sanlam_Maroc_RFS_S1_26.pdf"
    assert "p.5" in AV["pages"] and "p.12" in AV["pages"] and "Sanlam_Maroc_RFS_S1_25.pdf p.11" in AV["pages"]
    assert AV["url"].endswith(h26["resultat_net_part_groupe"]["document"])


def test_bloc_releve_avec_mention_en_tete():
    b = _bloc()
    assert b["etat"] == "releve"
    assert b["reserves"][0]["champ"] == "perimetre_avant_fusion"
    assert b["reserves"][0]["texte"].startswith("Sanlam seul, avant la fusion du 02/07/2026")
    assert b["sources"][0]["releve"].endswith("› _avant_fusion › SAF")
    rn = next(l for l in b["lignes"] if l["cle"] == "rnpg")
    assert (rn["s1_2025"], rn["s1_2026"]) == (1177.155, -88.608)


def test_per_et_pb_ns_avec_motif():
    ns = _bloc()["ratios_ns"]
    assert set(ns) == {"pe", "pb"}
    assert "avant la fusion du 02/07/2026" in ns["pe"] and "5 341 874" in ns["pe"]
    assert "avant la fusion du 02/07/2026" in ns["pb"]
    # 23 % = 1 − 4 116 874 ÷ 5 341 874, arrondi.
    assert round((1 - 4116874 / 5341874) * 100) == 23 and "23 %" in ns["pe"]


def test_les_autres_titres_n_ont_pas_de_ratios_ns():
    x = [{"symbol": s, "_meta": {}} for s in list(S1["titres"])[:10]]
    for v in F.annexer_fiche(x).values():
        assert "ratios_ns" not in v["comptes_s1"]


def test_le_terminal_lit_le_motif():
    src = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    assert "const perNSr=r=>r.comptes_s1?.ratios_ns?.pe||" in src
    assert "const pbNSr=r=>r.comptes_s1?.ratios_ns?.pb||null;" in src
    assert 'r.comptes_s1?.ratios_ns?.[cle])return r.comptes_s1.ratios_ns[cle];' in src
