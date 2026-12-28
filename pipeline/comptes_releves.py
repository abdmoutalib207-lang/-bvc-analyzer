"""Le dernier exercice et le dernier semestre d'une société sont-ils relevés ?

⚠️ 25/12/2026, accord d'Abd Moutalib (« Oui pour les deux »). Deux points de la
fiabilité (0 à 5) dépendaient de nos calculs : la note fondamentale interne
(ROIC, dette nette recalculée, retirés de l'écran le 24/12) et la source du BPA.
Douze sociétés aux comptes relevés affichaient « Données insuffisantes ».
Ils deviennent deux FAITS, lus dans `datasets/etats_financiers/<TICKER>.json`.

« Relevé » : le résultat net ET les capitaux propres de la période sont lus dans
un document officiel. Un seul chiffre de communiqué ne suffit pas (CMGP, S1 2026).

« Dernier » : une période manque quand son délai de dépôt est passé — quatre
mois après la clôture pour un exercice, trois pour un semestre. La date de
clôture est celle de la société : Cartier Saada clôt fin mars. Le critère
vieillit donc tout seul, sans année écrite dans le code.
"""
from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path

DOSSIERS = Path(__file__).resolve().parent.parent / "datasets" / "etats_financiers"
DELAI_MOIS = {"annuel": 4, "semestriel": 3}
_RESULTAT = ("resultat_net_part_groupe", "resultat_net_ensemble")
_CAPITAUX = ("capitaux_propres_part_groupe", "capitaux_propres_ensemble", "capitaux_propres_pg_somme")


def _lu(donnees: dict, cles: tuple) -> bool:
    return any((donnees.get(k) or {}).get("valeur_mdh") is not None for k in cles)


def derniere_cloture_relevee(dossier: dict, type_: str) -> str | None:
    """La clôture la plus récente dont le résultat net et les capitaux propres sont lus."""
    return max((p["cloture"] for p in (dossier.get("periodes") or {}).values()
                if p.get("type") == type_ and _lu(p.get("donnees") or {}, _RESULTAT)
                and _lu(p.get("donnees") or {}, _CAPITAUX)), default=None)


def a_jour(cloture: str | None, type_: str, au: str) -> bool:
    """Vrai tant que le délai de dépôt de la période SUIVANTE n'est pas passé."""
    if not cloture:
        return False
    c, j = date.fromisoformat(cloture), date.fromisoformat(au[:10])
    mois = c.month + DELAI_MOIS[type_]                    # même clôture, un an plus tard
    return (j.year, j.month) <= (c.year + 1 + (mois - 1) // 12, (mois - 1) % 12 + 1)


@lru_cache(maxsize=None)
def _clotures(ticker: str, dossiers: Path) -> dict:
    f = dossiers / f"{ticker}.json"
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    return {t: derniere_cloture_relevee(d, t) for t in DELAI_MOIS}


def derniere_cloture(ticker: str, dossiers: Path = DOSSIERS) -> str | None:
    """La dernière clôture relevée, exercice ou semestre (AAAA-MM-JJ)."""
    return max(filter(None, _clotures(ticker, dossiers).values()), default=None)


def comptes_releves(ticker: str, au: str, dossiers: Path = DOSSIERS) -> dict:
    """{"annuel": bool, "semestriel": bool} à la date `au` (AAAA-MM-JJ)."""
    return {t: a_jour(c, t, au) for t, c in _clotures(ticker, dossiers).items()}
