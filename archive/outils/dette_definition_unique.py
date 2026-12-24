#!/usr/bin/env python3
"""Dette nette : une seule définition dans la fiche « États financiers ».

Décision d'Abd Moutalib du 20/12/2026 : « une seule dette nette partout, celle
des ratios (crédit-bail et location compris, moins trésorerie et titres de
placement), avec le chiffre de la société affiché à côté ».

Ce que fait l'outil, dans `datasets/etats_financiers/*.json`, période par période :

1. RÉINTÉGRATION — quand la formule du dossier RETIRE le crédit-bail ou une
   dette de location, chiffrés sur pièce, d'un total qui les contient (« dont »,
   « isolés par la note ») : la soustraction est supprimée, la valeur augmente
   d'autant, et les postes retirés sont gardés pour la trace dans
   `composantes_reintegrees`. Aucun chiffre nouveau n'est saisi : seuls des
   montants déjà relevés, avec leur page, sont remis dans le total.
2. RÉSERVE — pour toute autre dette nette calculée, une réserve dit qu'elle
   suit encore la formule du dossier et n'est pas vérifiée contre la définition
   unique. Elle disparaîtra période par période, pièce relue.

Idempotent : une période déjà traitée porte `definition_unique` et n'est pas
retouchée. Le Score BVC ne lit pas cette dette (R8 non concerné) ; les ratios
publiés ne la lisent pas non plus.

Usage : python3 tools/dette_definition_unique.py [--ecrire]
Sans `--ecrire`, l'outil mesure et n'écrit rien.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATE_DECISION = "2026-12-20"
DEFINITION = ("dettes financières, crédit-bail et location compris, + trésorerie passif "
              "− trésorerie actif − titres de placement")
LOCATION = re.compile(r"credit_bail|location|leasing|ifrs16|droit_usage")
RESERVE = ("Dette nette calculée selon la formule propre à ce dossier : pas encore vérifiée "
           "contre la définition unique du 20/12/2026 (" + DEFINITION + ")")


LOCATION_TEXTE = re.compile(r"cr[ée]dit[- ]bail|location|leasing|IFRS 16|droit d.usage", re.I)
TOLERANCE_MS = 0.1  # MS Screener arrondit au dixième de million


def _fr(x: float) -> str:
    return f"{x:,.1f}".replace(",", " ").replace(".", ",")


def _recomparer_ms(dn: dict) -> None:
    """La valeur a changé : la comparaison à MS Screener se refait sur la nouvelle."""
    cm = dn.get("controle_ms") or {}
    ms = cm.get("ms_valeur")
    if ms is None or cm.get("resultat") not in ("concordant", "ecart"):
        return
    ancien = dict(cm)
    nouveau = {k: v for k, v in cm.items() if k not in ("resultat", "arbitrage", "ecart_relatif", "note")}
    if abs(dn["valeur_mdh"] - ms) <= TOLERANCE_MS:
        nouveau["resultat"] = "concordant"
    else:
        nouveau["resultat"] = "non_verifie"
        nouveau["note"] = (f"comparaison à refaire : après réintégration du crédit-bail et de la location, "
                           f"la valeur vaut {_fr(dn['valeur_mdh'])} et ms-screener {_fr(ms)} ; "
                           f"origine de l'écart non établie")
    nouveau["avant_definition_unique"] = ancien
    dn["controle_ms"] = nouveau


def _termes(formule: str) -> list[tuple[str, str]]:
    return re.findall(r"([+-])\s*(\w+)", (formule or "").split("—")[0])


def _sans_termes(formule: str, retires: set[str]) -> str:
    tete, _, queue = (formule or "").partition("—")
    garde = [f"{s} {k}" for s, k in _termes(formule) if k not in retires]
    note = (f"DÉFINITION UNIQUE ({DATE_DECISION}) : crédit-bail et location RÉINTÉGRÉS "
            f"({', '.join(sorted(retires))}), comme dans les ratios publiés.")
    return " ".join(garde) + " — " + note + (" Formule d'origine : " + queue.strip() if queue.strip() else "")


def traiter(dn: dict) -> str | None:
    """Modifie la cellule en place ; renvoie "reintegree", "reserve" ou None."""
    if not isinstance(dn, dict) or dn.get("valeur_mdh") is None or not dn.get("formule"):
        return None
    if dn.get("definition_unique"):
        return None
    comp = dn.get("composantes") or {}
    retires = {k for s, k in _termes(dn["formule"]) if s == "-" and LOCATION.search(k) and k in comp}
    if retires:
        ajout = sum(comp[k]["valeur_mdh"] for k in retires)
        dn["composantes_reintegrees"] = {k: comp.pop(k) for k in sorted(retires)}
        dn["valeur_avant_definition_unique"] = dn["valeur_mdh"]
        dn["valeur_mdh"] = round(dn["valeur_mdh"] + ajout, 6)
        dn["formule"] = _sans_termes(dn["formule"], retires)
        dn["definition_unique"] = {"date": DATE_DECISION, "etat": "appliquee",
                                   "reintegre_mdh": round(ajout, 6)}
        # La liste « non inclus » ne doit plus nommer ce qui vient d'être réintégré.
        if dn.get("composantes_exclues"):
            dn["composantes_exclues"] = [e for e in dn["composantes_exclues"] if not LOCATION_TEXTE.search(str(e))]
            if not dn["composantes_exclues"]:
                del dn["composantes_exclues"]
        precision = (f"crédit-bail et location compris ({_fr(ajout)} MDH réintégrés, montants relevés sur pièce), "
                     f"définition unique du 20/12/2026, la même que celle des ratios publiés")
        dn["note"] = (dn["note"].rstrip(". ") + ". " + precision) if dn.get("note") else precision
        # L'ancien arbitrage portait sur l'ancienne valeur : gardé pour la trace, plus affiché comme actuel.
        if dn.get("arbitrage"):
            dn["arbitrage_avant_definition_unique"] = dn.pop("arbitrage")
        _recomparer_ms(dn)
        return "reintegree"
    dn["reserve"] = (dn["reserve"].rstrip(". ") + ". " + RESERVE) if dn.get("reserve") else RESERVE
    dn["definition_unique"] = {"date": DATE_DECISION, "etat": "non_verifiee"}
    return "reserve"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ecrire", action="store_true")
    a = ap.parse_args()
    bilan = {"reintegree": [], "reserve": []}
    for f in sorted(glob.glob(os.path.join(RACINE, "datasets/etats_financiers/*.json"))):
        with open(f, encoding="utf-8") as fh:
            brut = fh.read()
        d = json.loads(brut)
        touche = False
        for p, P in d["periodes"].items():
            r = traiter((P.get("donnees") or {}).get("dette_nette"))
            if r:
                bilan[r].append(f"{d['ticker']} {p}")
                touche = True
        if touche and a.ecrire:
            # Format du dépôt : indentation 1, accents en clair, fin de ligne conservée.
            with open(f, "w", encoding="utf-8") as fh:
                fh.write(json.dumps(d, ensure_ascii=False, indent=1) + ("\n" if brut.endswith("\n") else ""))
    for k, v in bilan.items():
        print(f"{k} : {len(v)}")
    if not a.ecrire:
        print("(mesure seule : rien n'est écrit sans --ecrire)")


if __name__ == "__main__":
    main()
