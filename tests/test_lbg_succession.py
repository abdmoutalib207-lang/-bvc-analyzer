"""LBG (Label Vie Groupe) : PER et P/B « n.s. » motivés, historique de LBV décrit à part.

Décision d'Abd Moutalib du 19/12/2026 : ne pas reprendre les comptes de
Label'Vie pour LBG (R11) ; afficher « n.s. » avec une note sur la fusion
(8 LBG pour 11 LBV) et un lien vers l'historique de LBV.

Ce que ces tests gardent :
  · le motif « n.s. » est tiré du registre CONVERSIONS, pas écrit à la main ;
  · il n'est posé que sur une valeur ADMISE, à partir de sa date, et sans relevé ;
  · aucun chiffre de LBV n'est attribué à LBG (pe, pb, bpa intacts) ;
  · l'historique de LBV est décrit (séances, dates, dernière clôture) sous son
    propre nom, et ses états financiers s'ouvrent dans un pli à son nom.
"""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

import bvc_config as C  # noqa: E402
from pipeline import fiche_comptes as F  # noqa: E402

CV = C.CONVERSIONS["LBV"]


def test_motif_tire_du_registre():
    ns = F.ratios_ns_conversion("LBG", "2026-12-19")
    assert set(ns) == {"pe", "pb"}
    pa = CV["parite"]
    for t in ns.values():
        assert f"{pa['nouvelles']} LBG pour {pa['anciennes']} LBV" in t
        assert "15/12/2026" in t and "ne lui sont pas attribués" in t
    assert ns["pe"].startswith("PER non significatif") and ns["pb"].startswith("P/B non significatif")


def test_pas_de_motif_hors_cas():
    assert F.ratios_ns_conversion("LBG", "2026-12-14") is None      # avant la date d'effet
    assert F.ratios_ns_conversion("LBV", "2026-12-19") is None      # la valeur radiée
    assert F.ratios_ns_conversion("ATW", "2026-12-19") is None      # sans conversion


def test_historique_lbv_decrit_sans_rattachement():
    h = F.historique_predecesseur("LBV")
    serie = json.loads((RACINE / "pipeline" / "candles" / "LBV.json").read_text(encoding="utf-8"))
    assert h["seances"] == len(serie) and h["du"] == serie[0]["d"] and h["au"] == serie[-1]["d"]
    assert h["derniere_cloture"] == serie[-1]["c"]
    assert h["au"] < CV["date"]                                     # rien après la radiation
    ix = json.loads((RACINE / "datasets" / "etats_publies" / "index.json").read_text(encoding="utf-8"))
    assert h["etats_financiers"] is ("LBV" in ix["titres"])


def test_annexion_sur_lbg_sans_toucher_aux_ratios():
    x = {"symbol": "LBG", "_meta": {}, "pe": None, "pb": None, "bpa": None}
    c = F.annexer_fiche([x], jour="2026-12-19")["LBG"]
    assert c["comptes_s1"]["etat"] == "non_releve"
    assert c["comptes_s1"]["ratios_ns"]["pe"].startswith("PER non significatif")
    conv = [f for f in c["a_savoir"] if f["nature"] == "conversion"]
    assert len(conv) == 1 and conv[0]["historique"]["ticker"] == "LBV"
    assert (x["pe"], x["pb"], x["bpa"]) == (None, None, None)       # rien d'attribué


def test_un_titre_releve_garde_son_bloc():
    x = [{"symbol": "ATW", "_meta": {}}]
    c = F.annexer_fiche(x, jour="2026-12-19")["ATW"]["comptes_s1"]
    assert c["etat"] == "releve" and "ratios_ns" not in c


def test_le_terminal_ouvre_les_comptes_de_lbv_sous_son_nom():
    src = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    assert "f.historique?.etats_financiers&&efCouvert(ixEtats,f.historique.ticker)" in src
    assert "<EtatsFinanciers sym={f.historique.ticker}/>" in src
    assert "avant la fusion`}" in src
    assert 'className="historique-predecesseur"' in src
