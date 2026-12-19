"""17/11/2026 — deux trous comblés sans rien inventer.

1. NRJ (introduite le 16/11) n'avait pas de capitalisation : absente du relevé
   de la Bourse du 20/10 et sans comptes relevés. Le nombre d'actions d'après
   l'opération est au registre des introductions, avec sa pièce.
2. ENK publie ses comptes en dinars : la capitalisation convertie exige le taux
   BCT du jour du cours (règle g). Il n'était relevé qu'à la main — le dernier
   datait du 19/10. Le moteur le relève désormais à chaque passage.
"""
import json
import logging
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
logging.disable(logging.CRITICAL)

import update_data as ud  # noqa: E402


def test_nrj_prend_le_nombre_d_actions_de_l_introduction(monkeypatch):
    monkeypatch.setattr(ud, "FAITS_DATA", {})
    assert ud._actions_sourcees("NRJ") == 13_125_000
    assert round(13_125_000 * 171.55 / 1e6) == 2252          # recoupement MASI Screener
    # contrôle négatif : un titre ni au relevé ni introduit n'a toujours rien
    assert ud._actions_sourcees("ZZZ") is None


def test_le_taux_du_jour_du_cours_est_releve_et_range(monkeypatch, tmp_path):
    from pipeline import change_bct
    fichier = tmp_path / "change.json"
    fichier.write_text(json.dumps({"taux": {}}), encoding="utf-8")
    monkeypatch.setattr(change_bct, "TAUX", fichier)
    vus = []

    def relever(d):
        vus.append(d)
        return {"date": d, "tnd_par_mad": 0.30517, "source": "BCT"} if d == "2026-11-13" else None
    monkeypatch.setattr(change_bct, "relever", relever)
    monkeypatch.setattr(ud, "FAITS_DATA", {"ENK": {"devise": "TND"}, "IAM": {}})
    monkeypatch.setattr(ud, "_TAUX_MAD_TND", {})
    assert ud._completer_taux_bct({"ENK": {"asof": "2026-11-13"}, "IAM": {"asof": "2026-11-13"}}) == ["2026-11-13"]
    assert ud._TAUX_MAD_TND["2026-11-13"]["tnd_par_mad"] == 0.30517
    assert json.loads(fichier.read_text())["taux"]["2026-11-13"]["tnd_par_mad"] == 0.30517
    # seul ENK publie en dinars : la journée de SON cours, plus le rattrapage
    # des jours ouvrés précédents (19/12/2026), rien pour IAM
    assert "2026-11-13" in vus and max(vus) == "2026-11-13"
    assert all(__import__("datetime").date.fromisoformat(d).weekday() < 5 for d in vus)
    assert len(vus) == 1 + sum(1 for k in range(1, ud.JOURS_RATTRAPAGE_BCT + 1)
                               if (__import__("datetime").date(2026, 11, 13)
                                   - __import__("datetime").timedelta(days=k)).weekday() < 5)


def test_controle_negatif_journee_non_publiee_et_taux_deja_connu(monkeypatch, tmp_path):
    from pipeline import change_bct
    fichier = tmp_path / "change.json"
    fichier.write_text(json.dumps({"taux": {}}), encoding="utf-8")
    monkeypatch.setattr(change_bct, "TAUX", fichier)
    monkeypatch.setattr(change_bct, "relever", lambda d: None)
    monkeypatch.setattr(ud, "FAITS_DATA", {"ENK": {"devise": "TND"}})
    monkeypatch.setattr(ud, "_TAUX_MAD_TND", {})
    assert ud._completer_taux_bct({"ENK": {"asof": "2026-11-17"}}) == []
    assert ud._TAUX_MAD_TND == {} and json.loads(fichier.read_text())["taux"] == {}
    # déjà connu, ainsi que tout le rattrapage : aucun appel à la BCT
    monkeypatch.setattr(change_bct, "relever", lambda d: (_ for _ in ()).throw(AssertionError("appel inutile")))
    from datetime import date, timedelta
    connus = {(date(2026, 11, 13) - timedelta(days=k)).isoformat(): {"tnd_par_mad": 0.3}
              for k in range(0, ud.JOURS_RATTRAPAGE_BCT + 1)}
    monkeypatch.setattr(ud, "_TAUX_MAD_TND", connus)
    assert ud._completer_taux_bct({"ENK": {"asof": "2026-11-13"}}) == []


def test_rattrapage_d_une_journee_publiee_en_retard(monkeypatch, tmp_path):
    """19/12/2026 : la BCT publie avec deux jours ouvrés de retard. La journée
    du cours (18/12) n'existe pas encore, celle du 16/12 oui : elle est rangée
    sous SA date, et la journée du cours reste sans taux (rien d'inventé)."""
    from pipeline import change_bct
    fichier = tmp_path / "change.json"
    fichier.write_text(json.dumps({"taux": {}}), encoding="utf-8")
    monkeypatch.setattr(change_bct, "TAUX", fichier)
    publies = {"2026-12-15": 0.29967, "2026-12-16": 0.2996}
    monkeypatch.setattr(change_bct, "relever",
                        lambda d: {"date": d, "tnd_par_mad": publies[d], "source": "BCT"} if d in publies else None)
    monkeypatch.setattr(ud, "FAITS_DATA", {"ENK": {"devise": "TND"}})
    monkeypatch.setattr(ud, "_TAUX_MAD_TND", {})
    assert ud._completer_taux_bct({"ENK": {"asof": "2026-12-18"}}) == ["2026-12-15", "2026-12-16"]
    assert "2026-12-18" not in ud._TAUX_MAD_TND
    assert json.loads(fichier.read_text())["taux"]["2026-12-16"]["tnd_par_mad"] == 0.2996


def test_une_panne_reseau_ne_bloque_pas(monkeypatch, tmp_path):
    from pipeline import change_bct
    monkeypatch.setattr(change_bct, "TAUX", tmp_path / "change.json")

    def panne(d):
        raise OSError("réseau")
    monkeypatch.setattr(change_bct, "relever", panne)
    monkeypatch.setattr(ud, "FAITS_DATA", {"ENK": {"devise": "TND"}})
    monkeypatch.setattr(ud, "_TAUX_MAD_TND", {})
    assert ud._completer_taux_bct({"ENK": {"asof": "2026-11-17"}}) == []
