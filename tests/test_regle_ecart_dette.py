"""Règle UNIQUE de l'écart de dette nette (16/10/2026).

⚠️ Depuis le 24/12/2026, la dette nette publiée est celle de la société : elle ne
peut plus se contredire elle-même. La règle reste comme garde-fou d'une dette
nette d'une autre origine ; ses cas réels sont archivés (archive/tests/).


Relecture externe : ADI était contesté pour 4,5 % d'écart entre le chiffre de la
société et la dette nette recalculée au bilan, pendant que VCNE restait noté
malgré 18,5 %, parce que le chiffre de Vicenne n'était rangé que dans
`_ecarts_mesures`. La règle, écrite en tête du registre CONTESTES de
`pipeline/smart_money/fond_score.py` :
  1. le chiffre de la société est rangé pour TOUS dans `faits.endettement_net` ;
  2. écart ≤ SEUIL_ECART_DETTE : concordant ;
  3. au-delà, accepté seulement si expliqué sur pièce — définition de la
     société citée, éléments nommés par un poste de la liste admise, chiffrés,
     page et citation — et que le résidu recalculé reste sous le même seuil ;
     sinon CONTESTÉ.
"""
import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from pipeline.smart_money import fond_score as fg  # noqa: E402
from pipeline.smart_money import fond_score_sectoriel as fs  # noqa: E402

FAITS = json.loads((RACINE / "pipeline" / "faits_financiers.json").read_text(encoding="utf-8"))
_FOND = json.loads((RACINE / "fondamentaux.json").read_text(encoding="utf-8"))
FOND = _FOND.get("societes", _FOND)


def _faits(endettement, rapprochement=None):
    en = {"valeur": endettement, "page": 1}
    if rapprochement is not None:
        en["rapprochement"] = rapprochement
    return {"exercice": 2025, "faits": {"endettement_net": en}}


def _rap(base, elements, definition=True):
    r = {"etabli": True, "dette_nette_base": base, "elements": elements}
    if definition:
        r["definition_de_la_societe"] = {"page": 2, "citation": "Endettement net = ... +/- comptes courants"}
    return r


# ── seuil et liste : un seul endroit ─────────────────────────────────────────

def test_le_seuil_et_les_explications_vivent_dans_le_registre():
    assert fs.ECART_DETTE_MAX is fg.SEUIL_ECART_DETTE == 0.02
    assert fs.EXPLICATIONS_ECART_DETTE_ADMISES is fg.EXPLICATIONS_ECART_DETTE_ADMISES
    for poste in ("ifrs16_location", "derives_couverture", "comptes_courants_associes",
                  "mise_en_equivalence", "depots_tresorerie_bloquee", "titres_de_placement"):
        assert poste in fg.EXPLICATIONS_ECART_DETTE_ADMISES


# ── cas construits ───────────────────────────────────────────────────────────

def test_ecart_sous_le_seuil_concordant_sans_explication():
    # 1 000 contre 1 015 : 1,5 % ≤ 2 %
    assert fs._dette_nette_contestee({"valeur": 1000.0}, _faits(1015.0)) is None


def test_ecart_explique_sur_piece_par_un_poste_admis_est_accepte():
    rap = _rap(100.0, [{"poste": "comptes_courants_associes", "valeur": -500.0, "page": 43,
                        "citation": "Comptes d'associés 500 000 000"}])
    assert fs._dette_nette_contestee({"valeur": 100.0}, _faits(-400.0, rap)) is None


def test_ecart_non_explique_est_conteste():
    motif = fs._dette_nette_contestee({"valeur": -368.7}, _faits(-311.0))
    assert motif and "grandeur contestée" in motif and "18.6%" in motif


@pytest.mark.parametrize("element,definition", [
    ({"poste": "a_l_appreciation", "valeur": -500.0, "page": 43, "citation": "x"}, True),   # poste hors liste
    ({"valeur": -500.0, "page": 43, "citation": "x"}, True),                                 # poste non nommé
    ({"poste": "comptes_courants_associes", "valeur": -500.0, "page": 43, "citation": "x"}, False),  # sans définition
    ({"poste": "comptes_courants_associes", "valeur": -450.0, "page": 43, "citation": "x"}, True),  # résidu 50/400 > 2 %
])
def test_une_explication_hors_regle_ne_leve_pas_la_contestation(element, definition):
    rap = _rap(100.0, [element], definition)
    assert "grandeur contestée" in fs._dette_nette_contestee({"valeur": 100.0}, _faits(-400.0, rap))


# ── données réelles ──────────────────────────────────────────────────────────

def test_la_dette_nette_de_la_societe_n_est_jamais_contestee_par_notre_calcul():
    n = 0
    for sym, f in FOND.items():
        dn = ((f.get("ratios_publies") or {}) if isinstance(f, dict) else {}).get("dette_nette")
        if isinstance(dn, dict):
            n += 1
            assert fs._dette_nette_contestee(dn, FAITS.get(sym) or {}) is None, sym
    assert n >= 30
    assert fg.charger_contestations(FOND, FAITS) == {}
    fg.CONTESTES.clear()


def test_tout_endettement_net_porte_sa_page():
    for sym, e in FAITS.items():
        en = (e.get("faits") or {}).get("endettement_net") if isinstance(e, dict) else None
        if en:
            assert isinstance(en.get("page"), int), sym
