"""Chaque nouvelle publication suit la méthode de collecte et de contrôle.

Demande de Noureddine (20/12/2026, 04h53 UTC) : « adopter cette méthode de
collecte et de contrôle pour les prochaines publications et résultats
financiers officiels des sociétés, à chaque nouvelle publication ».
Accord sur la proposition le 20/12/2026 (05h27 UTC) : « oui pour la méthode ».

La règle ne vise que les périodes À VENIR : celles qui clôturent après le
30/06/2026 (exercice 2026, puis tout ce qui suit). Les périodes antérieures
sont traitées par la revue en cours ; les y soumettre bloquerait tout dès
aujourd'hui (2 180 cellules « non_verifie » au 20/12/2026).

Ce que ce test garde, pour chaque cellule remplie d'une période à venir :
  · sa pièce : document, page, citation, unité de la pièce ;
  · sa comparaison avec MS Screener, faite APRÈS la lecture : jamais
    « non_verifie » ; un écart porte son arbitrage ;
  · la dette nette selon la définition unique du 20/12/2026 (crédit-bail et
    location compris, moins trésorerie et titres de placement) : état
    « conforme » (calculée d'emblée ainsi) ou « appliquee » (réintégrée par
    tools/dette_definition_unique.py), jamais « non_verifiee ».
Les cas fabriqués en bas prouvent que le contrôle refuse bien une période
incomplète : sans eux, ce test passerait à vide tant qu'aucune période 2026
n'est relevée.
"""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "tools"))

import dette_definition_unique as D  # noqa: E402

DOSSIERS = sorted((RACINE / "datasets" / "etats_financiers").glob("*.json"))
DEBUT = "2026-06-30"                     # périodes qui clôturent APRÈS cette date
ETATS_DETTE_ADMIS = {"conforme", "appliquee"}


def defauts(ticker: str, per: str, periode: dict) -> list[str]:
    """Liste ce qui manque à une période à venir ; vide si elle suit la méthode."""
    out = []
    for cle, c in (periode.get("donnees") or {}).items():
        if not isinstance(c, dict) or c.get("valeur_mdh") is None:
            continue
        ou = f"{ticker} {per} {cle}"
        for champ in ("document", "page", "citation", "unite_source"):
            if c.get(champ) in (None, ""):
                out.append(f"{ou} : {champ} manquant (chaque chiffre a sa pièce)")
        ctl = c.get("controle_ms") or {}
        res = ctl.get("resultat")
        if res in (None, "non_verifie"):
            out.append(f"{ou} : comparaison MS Screener non faite")
        elif res == "ecart" and not (c.get("arbitrage") or ctl.get("arbitrage")):
            out.append(f"{ou} : écart MS Screener non arbitré")
        if cle == "dette_nette":
            etat = (c.get("definition_unique") or {}).get("etat")
            if etat not in ETATS_DETTE_ADMIS:
                out.append(f"{ou} : dette nette hors définition unique du 20/12/2026 (état {etat!r})")
            retires = [k for sg, k in D._termes(c.get("formule") or "") if sg == "-" and D.LOCATION.search(k)]
            if retires:
                out.append(f"{ou} : la formule retranche encore {retires} (crédit-bail et location sont COMPRIS)")
    return out


def test_les_publications_a_venir_suivent_la_methode():
    problemes = []
    for f in DOSSIERS:
        d = json.loads(f.read_text(encoding="utf-8"))
        for per, periode in (d.get("periodes") or {}).items():
            if str(periode.get("cloture", "")) > DEBUT:
                problemes += defauts(d.get("ticker", f.stem), per, periode)
    assert not problemes, "\n".join(problemes[:40])


# --- le contrôle lui-même : il doit refuser ce qui manque -------------------

def _cellule(**k):
    c = {"valeur_mdh": 10.0, "document": "X_RFA_2026.pdf", "page": 12,
         "citation": "Chiffre d'affaires 10 000", "unite_source": "KDH",
         "controle_ms": {"resultat": "concordant"}}
    c.update(k)
    return c


def test_une_periode_complete_passe():
    p = {"cloture": "2026-12-31", "donnees": {
        "chiffre_affaires": _cellule(),
        "resultat_net_ensemble": _cellule(controle_ms={"resultat": "ecart"}, arbitrage="pièce p.14 : 9,8"),
        "dette_nette": _cellule(definition_unique={"date": "2027-04-30", "etat": "conforme"}),
        "ebe": {"valeur_mdh": None, "raison_null": "non publié"},
    }}
    assert defauts("XXX", "FY2026", p) == []


def test_une_periode_incomplete_est_refusee():
    p = {"cloture": "2026-12-31", "donnees": {
        "chiffre_affaires": _cellule(page=None),
        "resultat_exploitation": _cellule(controle_ms={"resultat": "non_verifie"}),
        "resultat_net_ensemble": _cellule(controle_ms={"resultat": "ecart"}),
        "capitaux_propres_part_groupe": _cellule(controle_ms=None),
        "dette_nette": _cellule(definition_unique={"date": "2026-12-20", "etat": "non_verifiee"},
                                formule="+ dettes_financement - tresorerie_actif - dettes_location"),
    }}
    d = defauts("XXX", "FY2026", p)
    assert len(d) == 6, d
    for attendu in ("page manquant", "comparaison MS Screener non faite", "non arbitré",
                    "hors définition unique", "retranche encore"):
        assert any(attendu in x for x in d), attendu


def test_les_periodes_anciennes_ne_sont_pas_visees():
    assert not ("2026-06-30" > DEBUT)     # le S1 2026 relève de la revue en cours
    assert "2026-12-31" > DEBUT           # l'exercice 2026 est visé
