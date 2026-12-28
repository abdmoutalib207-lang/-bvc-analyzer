"""Dette nette / EBITDA : aucun titre de la cote ne reste à fin 2025 sans raison (28/12/2026).

SGTM affichait 0,06 (fin 2025) avec 2,4 milliards de dette en juin ; treize autres
titres étaient dans le même cas, leurs chiffres de juin étant déjà au dossier. Ce
fichier relit TOUTE la cote : un titre dont la société a publié la dette de juin et
les trois EBITDA doit avoir un ratio de juin, ou une raison écrite (`ecarte`).
"""
import copy
import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
import bvc_config  # noqa: E402
from pipeline.fiche_comptes import comptes_s1  # noqa: E402
from pipeline.ratios_financiers import dette_publiee, est_financier, periode_bilan  # noqa: E402


def _lire(p):
    return json.loads((RACINE / p).read_text(encoding="utf-8"))


REGISTRE = _lire("datasets/bilan_ebitda_s1_2026.json")["titres"]
FOND = _lire("fondamentaux.json")
PERIODES = ("FY2025", "H1-2026", "H1-2025")
DOSSIERS = {s: _lire(f"datasets/etats_financiers/{s}.json")["periodes"] for s in bvc_config.TICKERS_ALL
            if (RACINE / f"datasets/etats_financiers/{s}.json").exists()}


def trois_ebitda(sym):
    """Les EBITDA de l'exercice et des deux semestres sous UNE même ligne et UN même périmètre, ou None."""
    for cle in ("ebitda_ajuste", "ebe"):
        c = [((DOSSIERS[sym].get(p) or {}).get("donnees") or {}).get(cle) or {} for p in PERIODES]
        if all(x.get("valeur_mdh") is not None and not x.get("autre_perimetre") for x in c) and len(
                {x.get("perimetre") for x in c}) == 1:
            return dict(zip(PERIODES, c))
    return None


def en_retard(fond, registre):
    """Les titres restés à une date d'avant juin 2026 alors que la société a tout publié, sans raison écrite."""
    out = []
    for s in DOSSIERS:
        r = ((fond.get(s) or {}).get("ratios_publies") or {}).get("dette_nette_ebitda")
        if not r or r["date"] >= "2026-06-30":
            continue        # sans ratio : la raison est dans `non_calcules_2025`
        if dette_publiee(s, "H1-2026") and trois_ebitda(s) and len((registre.get(s) or {}).get("ecarte") or "") < 40:
            out.append(s)
    return out


def _ratios(sym):
    return (FOND.get(sym) or {}).get("ratios_publies") or {}


def test_toute_la_cote_est_relue():
    """Un titre sans dossier de comptes (IB Maroc, Delattre Levivier, Diac Salaf) ne porte aucun ratio de dette."""
    assert DOSSIERS and not [s for s in bvc_config.TICKERS_ALL if s not in DOSSIERS and "dette_nette_ebitda" in _ratios(s)]


def test_des_chiffres_complets_sans_ratio_ont_une_raison():
    """Hors banques et assurances : raison écrite, ou pas de fiche de fondamentaux (en créer une changerait une note, R8)."""
    for s in DOSSIERS:
        if dette_publiee(s, "H1-2026") and trois_ebitda(s) and "dette_nette_ebitda" not in _ratios(s) and s in FOND:
            assert est_financier(FOND[s]) or (_ratios(s).get("non_calcules_2025") or {}).get("dette_nette_ebitda"), s


def test_aucun_ratio_en_retard_sans_raison():
    assert en_retard(FOND, REGISTRE) == []


def test_le_controle_voit_un_titre_oublie():
    """Un contrôle s'essaie dans le cas où il se déclenche (ERRORS, famille 49)."""
    fond, registre = copy.deepcopy(FOND), copy.deepcopy(REGISTRE)
    r = fond["IAM"]["ratios_publies"]
    r["dette_nette_ebitda"] = r["dette_nette_ebitda_31_12_2025"]
    del registre["GAZ"]["ecarte"]
    assert sorted(en_retard(fond, registre)) == ["GAZ", "IAM"]


def test_un_titre_ecarte_garde_fin_2025_et_dit_pourquoi():
    for s, mot in (("GAZ", "à confirmer par la société"), ("CMGP", "périmètre")):
        r = FOND[s]["ratios_publies"]["dette_nette_ebitda"]
        assert r["date"] == "2025-12-31" and mot in r["periode"], s
    rb = {"ebitda": {"valeur_exacte": 100.0, "origine": "publié"}, "dette_nette_ebitda": {"valeur": 0.5, "date": "2025-12-31"}}
    s1 = {"valeur": 50.0, "page": 1}
    e = {"base_ebitda": "publié", "dette_nette_30_06_2026": {"valeur": 60.0}, "ebitda_s1_2026": s1, "ebitda_s1_2025": s1}
    ecarte = copy.deepcopy(rb)
    periode_bilan(ecarte, {**e, "ecarte": "périmètres différents"})
    assert ecarte["dette_nette_ebitda"]["date"] == "2025-12-31"
    periode_bilan(rb, {**e, "reserve": "dette provisoire"})
    assert rb["dette_nette_ebitda"]["date"] == "2026-06-30" and rb["dette_nette_ebitda"]["reserve"].endswith("dette provisoire")


@pytest.mark.parametrize("sym", [s for s, e in REGISTRE.items() if e.get("base_ebitda") == "publié"])
def test_le_registre_reprend_le_dossier(sym):
    """Deux fichiers portent ces montants : ils ne doivent jamais diverger (T2S divergeait jusqu'au 28/12/2026)."""
    e, d = REGISTRE[sym], trois_ebitda(sym)
    assert d, sym
    assert e["ebitda_s1_2026"]["valeur"] == d["H1-2026"]["valeur_mdh"]
    assert e["source"].endswith(d["H1-2026"]["document"]) and e["ebitda_s1_2026"]["page"] == d["H1-2026"]["page"]
    if "PRO FORMA" not in e["ebitda_s1_2025"]["formule"]:       # Risma : filiale comptée douze mois en 2025
        assert e["ebitda_s1_2025"]["valeur"] == d["H1-2025"]["valeur_mdh"]


def test_t2s_ebitda_hors_elements_non_recurrents():
    """L'EBE 2025 (388,402) exclut la cession de Varian ; les semestres doivent l'exclure aussi : 781,261 ÷ 460,821."""
    r = FOND["T2S"]["ratios_publies"]["dette_nette_ebitda"]
    assert (r["valeur"], r["ebitda_12m"]) == (1.7, 460.821)


def test_managem_dette_de_juin():
    """9 963 ÷ (5 982 + 6 197 − 1 442) = 0,93 ; il affichait 2,12 à fin 2025."""
    r = FOND["MNG"]["ratios_publies"]
    assert r["dette_nette_ebitda"]["valeur"] == 0.93 and r["dette_nette_ebitda_31_12_2025"]["valeur"] == 2.12


def test_la_fiche_cite_le_rapport_du_s1_2025_quand_il_est_a_part():
    b = comptes_s1("AKD", _lire("datasets/resultats_s1_2026.json")["titres"]["AKD"], ebitda=REGISTRE["AKD"])
    src = [s for s in b["sources"] if "EBITDA" in (s.get("formule") or "")][0]
    assert src["document"] == "Akdital_RFS_S1_26.pdf" and src["pages"] == "p.4 ; S1 2025 : Akdital_RFS_S1_25.pdf p.4"
