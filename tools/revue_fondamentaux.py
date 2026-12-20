#!/usr/bin/env python3
"""Revue des fondamentaux, société par société — demande d'Abd Moutalib du 20/12/2026.

Trois questions, mesurées sur les fichiers du dépôt, SANS RIEN MODIFIER :

1. Couverture — pour chacun des titres de data.json : états financiers
   relevés ou non, PER / P/B / RSI présents ou vides (et pourquoi), confiance,
   et la cause de chaque case vide des états financiers.
2. MS Screener — combien de chiffres concordent, diffèrent, ou manquent chez
   lui ; et, pour chaque écart, si le dossier dit déjà quel chiffre est juste.
   MS Screener reste un point de comparaison, jamais une source.
3. Dette nette — nos deux calculs (fiche « États financiers » et ratios
   publiés) face au chiffre publié par la société, et l'écart explicable par
   le seul crédit-bail / location quand la formule les retire.

Usage : python3 tools/revue_fondamentaux.py [--sortie docs/revue/REVUE_FONDAMENTAUX.md]
Le script lit ; il n'écrit que le rapport demandé.
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import re

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Une formule de dette s'écrit « + a + b - c — INCLUS : … ». Ces mots
# repèrent les composantes de crédit-bail / location qu'elle peut retirer.
_LOCATION = re.compile(r"credit_bail|location|leasing|ifrs16")


def _json(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return json.load(f)


def cause_vide(raison: str | None) -> str:
    """Range la raison d'une case vide dans une des cinq familles du rapport."""
    r = (raison or "").lower()
    if "sans objet" in r:
        return "sans objet"
    if any(w in r for w in ("illisible", "police", "image sans texte", "en image")):
        return "image ou texte illisible"
    if any(w in r for w in ("introuvable", "non trouv", "absent", "aucun document", "pas de document",
                            "non déposé", "non publié", "pas publié", "non disponible", "non imprimé")):
        return "document absent ou chiffre non imprimé"
    if "non relev" in r or "pas relev" in r or "non lu" in r:
        return "non relevé"
    return "autre"


CAUSES = ("sans objet", "image ou texte illisible", "document absent ou chiffre non imprimé", "non relevé", "autre")


def a_un_arbitrage(v: dict) -> bool:
    """L'arbitrage d'un écart avec MS Screener s'écrit à deux endroits selon les
    dossiers : dans `controle_ms` (`arbitrage` ou `note`) ou au niveau de la
    valeur (`arbitrage`). ⚠️ 20/12/2026 : la première version ne lisait que le
    premier et annonçait à tort 97 écarts sans arbitrage — ils en avaient tous un."""
    cm = v.get("controle_ms") or {}
    return bool(cm.get("arbitrage") or cm.get("note") or v.get("arbitrage"))


def signes_formule(formule: str) -> dict[str, int]:
    """{composante: +1 ou -1} lu dans la partie de la formule avant « — »."""
    tete = (formule or "").split("—")[0]
    return {m.group(2): (1 if m.group(1) == "+" else -1) for m in re.finditer(r"([+-])\s*([a-z0-9_]+)", tete)}


def expliquer_dette(calc: dict, publie: float) -> dict:
    """Écart entre notre calcul et le chiffre publié, et la part due au crédit-bail
    ou à la location que NOTRE formule retire (si la réintégrer suffit à
    rejoindre le chiffre publié, à 1 % ou 2 MDH près)."""
    nous = calc.get("valeur_mdh")
    signes = signes_formule(calc.get("formule", ""))
    comp = calc.get("composantes") or {}
    loc = sum((comp.get(k) or {}).get("valeur_mdh") or 0 for k, s in signes.items()
              if s < 0 and _LOCATION.search(k))
    ecart = publie - nous
    tol = max(2.0, abs(publie) * 0.01)
    if abs(ecart) <= tol:
        cause = "concordant"
    elif loc and abs(nous + loc - publie) <= tol:
        cause = "crédit-bail / location : retirés par notre formule, comptés par la société"
    else:
        cause = "non expliqué automatiquement"
    return {"nous": round(nous, 1), "publie": round(publie, 1), "ecart": round(ecart, 1),
            "location_retiree": round(loc, 1) if loc else None, "cause": cause}


# Titres cotés récemment dont les comptes d'une société prédécesseur se relèvent (décision du 20/12/2026).
COMPTES_A_RELEVER = {"LBG": "comptes de Retail Holding à relever, ceux de Label'Vie gardés à part sous leur nom"}


def pas_encore_de_comptes(introduction: str | None, derniere_cloture: str | None) -> bool:
    """Décision du 20/12/2026 (LPH, NRJ) : un titre coté APRÈS la dernière clôture relevée
    n'a pas encore de comptes publiés en tant que société cotée. Dès qu'une clôture
    postérieure à sa cotation est relevée ailleurs (exercice 2026), il redevient « non »."""
    return bool(introduction and derniere_cloture and introduction > derniere_cloture)


def _introductions() -> dict:
    import sys
    sys.path.insert(0, RACINE)
    import bvc_config
    return {t: (v or {}).get("date") for t, v in (getattr(bvc_config, "INTRODUCTIONS", {}) or {}).items()}


def mesurer() -> dict:
    tickers = {x["symbol"]: x for x in _json("data.json")["tickers"]}
    etats = {}
    for f in sorted(glob.glob(os.path.join(RACINE, "datasets/etats_financiers/*.json"))):
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        etats[d["ticker"]] = d

    intro = _introductions()
    derniere = max((P.get("cloture") or "" for d in etats.values() for P in d["periodes"].values()), default=None)
    societes, ms_total, dettes = [], collections.Counter(), []
    for sym in sorted(set(tickers) | set(etats)):
        x, d = tickers.get(sym) or {}, etats.get(sym)
        ligne = {"ticker": sym, "nom": x.get("name") or (d or {}).get("nom"), "cote": sym in tickers,
                 "etats": d is not None, "pe": x.get("pe"), "pb": x.get("pb"),
                 "rsi": x.get("rsi"), "confiance": (x.get("_meta") or {}).get("confidence"),
                 "devise": ((x.get("ratios_devise") or {}).get("devise")),
                 "introduction": intro.get(sym)}
        ligne["pas_encore_de_comptes"] = (d is None and sym not in COMPTES_A_RELEVER
                                          and pas_encore_de_comptes(intro.get(sym), derniere))
        vides, ms = collections.Counter(), collections.Counter()
        exercices, semestres, sans_arbitrage = [], [], []
        if d:
            for p, P in d["periodes"].items():
                donnees = P.get("donnees") or {}
                if any(isinstance(v, dict) and v.get("valeur_mdh") is not None for v in donnees.values()):
                    (exercices if p.startswith("FY") else semestres).append(p)
                for k, v in donnees.items():
                    if not isinstance(v, dict):
                        continue
                    if v.get("valeur_mdh") is None:
                        vides[cause_vide(v.get("raison_null"))] += 1
                    r = (v.get("controle_ms") or {}).get("resultat")
                    if r:
                        ms[r] += 1
                        ms_total[r] += 1
                    if r == "ecart" and not a_un_arbitrage(v):
                        sans_arbitrage.append(f"{k} {p}")
                calc, pub = donnees.get("dette_nette") or {}, donnees.get("dette_nette_publiee") or {}
                if calc.get("valeur_mdh") is not None and pub.get("valeur_mdh") is not None:
                    dettes.append({"ticker": sym, "periode": p, **expliquer_dette(calc, pub["valeur_mdh"]),
                                   "piece": f"{pub.get('document')}, p. {pub.get('page')}"})
        ligne.update({"exercices": sorted(exercices), "semestres": sorted(semestres),
                      "vides": dict(vides), "ms": dict(ms), "ecarts_ms_sans_arbitrage": sans_arbitrage})
        rp = ((x.get("ratios_publies") or {}).get("dette_nette") or {}).get("valeur")
        fy = ((d or {}).get("periodes", {}).get("FY2025", {}).get("donnees") or {})
        ligne["dette_2025"] = {"ratios": rp, "fiche": (fy.get("dette_nette") or {}).get("valeur_mdh"),
                               "societe": (fy.get("dette_nette_publiee") or {}).get("valeur_mdh")}
        societes.append(ligne)
    return {"societes": societes, "ms": dict(ms_total), "dettes": dettes}


def _f(v, d=1):
    return "—" if v is None else f"{v:,.{d}f}".replace(",", " ")


def rapport(m: dict, jour: str) -> str:
    S = m["societes"]
    cotees = [s for s in S if s["cote"]]
    sans_etats = [s["ticker"] for s in cotees if not s["etats"]]
    pas_encore = [s["ticker"] for s in cotees if s.get("pas_encore_de_comptes")]
    L = [f"# Revue des fondamentaux — mesure du {jour}", "",
         "> Produit par `tools/revue_fondamentaux.py`, qui lit les fichiers du dépôt et ne modifie rien.",
         "> MS Screener sert de comparaison, jamais de source : chaque chiffre retenu vient du document de la société.", "",
         "## En bref", "",
         f"- Titres cotés dans data.json : **{len(cotees)}** ; avec un dossier d'états financiers : "
         f"**{len(cotees) - len(sans_etats)}** ; sans : **{len(sans_etats)}** ({', '.join(sans_etats)})"
         + (f", dont **{len(pas_encore)}** pas encore de comptes publiés car cotés après la dernière clôture relevée "
            f"({', '.join(pas_encore)})" if pas_encore else "") + ".",
         f"- PER vide : **{sum(1 for s in cotees if s['pe'] is None)}** · P/B vide : "
         f"**{sum(1 for s in cotees if s['pb'] is None)}** · RSI vide : **{sum(1 for s in cotees if s['rsi'] is None)}**.",
         "- Comparaison MS Screener, chiffre par chiffre : " + " · ".join(f"{k} **{v}**" for k, v in sorted(m["ms"].items())) + ".",
         f"- Écarts avec MS Screener sans arbitrage écrit : **{sum(len(s['ecarts_ms_sans_arbitrage']) for s in S)}** "
         f"sur {m['ms'].get('ecart', 0)}.",
         f"- Dette nette, notre calcul face au chiffre de la société : **{len(m['dettes'])}** paires, dont "
         f"**{sum(1 for d in m['dettes'] if d['cause'] == 'concordant')}** concordantes, "
         f"**{sum(1 for d in m['dettes'] if d['cause'].startswith('crédit-bail'))}** expliquées par le seul crédit-bail / location, "
         f"**{sum(1 for d in m['dettes'] if d['cause'].startswith('non expliqué'))}** à expliquer à la main.", "",
         "## 1. Couverture, société par société", "",
         "Cases vides des états financiers, par cause : SO = sans objet (ex. dette nette d'une banque), "
         "IMG = dépôt en image ou texte illisible, ABS = document absent ou chiffre non imprimé, NR = non relevé, AUT = autre.", "",
         "| Titre | États | Exercices | Semestres | PER | P/B | RSI | Conf. | SO | IMG | ABS | NR | AUT |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in S:
        v = s["vides"]
        ex = f"{s['exercices'][0][2:]}–{s['exercices'][-1][2:]} ({len(s['exercices'])})" if s["exercices"] else "—"
        se = f"{len(s['semestres'])}" if s["semestres"] else "—"
        L.append(f"| {s['ticker']}{'' if s['cote'] else ' (non coté)'} | {'oui' if s['etats'] else ('pas encore de comptes publiés (cotée le ' + '/'.join(reversed(s['introduction'].split('-'))) + ')' if s.get('pas_encore_de_comptes') else '**non**' + (' — ' + COMPTES_A_RELEVER[s['ticker']] if s['ticker'] in COMPTES_A_RELEVER else ''))} | {ex} | {se} | "
                 f"{_f(s['pe']) if s['pe'] is not None or not s['devise'] else 'en ' + s['devise']} | {_f(s['pb'], 2)} | {_f(s['rsi'])} | {s['confiance'] if s['confiance'] is not None else '—'} | "
                 + " | ".join(str(v.get(c, 0) or "") for c in CAUSES) + " |")
    L += ["", "## 2. MS Screener — les écarts", "",
          "Pour chaque titre : écarts, dont ceux où le dossier ne dit pas encore quel chiffre est juste.", "",
          "| Titre | concordant | écart | dont sans arbitrage | absent chez MS | MS dit « non publié » | non vérifié |",
          "|---|---|---|---|---|---|---|"]
    for s in S:
        ms = s["ms"]
        if not ms:
            continue
        L.append(f"| {s['ticker']} | {ms.get('concordant', 0)} | {ms.get('ecart', 0)} | {len(s['ecarts_ms_sans_arbitrage'])} | "
                 f"{ms.get('absent_ms', 0)} | {ms.get('ms_indique_non_publie', 0)} | {ms.get('non_verifie', 0)} |")
    sa = [(s["ticker"], e) for s in S for e in s["ecarts_ms_sans_arbitrage"]]
    if sa:
        L += ["", f"Écarts sans arbitrage écrit ({len(sa)}) : " + " ; ".join(f"{t} {e}" for t, e in sa) + "."]
    L += ["", "## 3. Dette nette — notre calcul face à la société", "",
          "« Location retirée » : crédit-bail et dettes de location que notre formule soustrait ; si les "
          "réintégrer suffit à retrouver le chiffre de la société (à 1 % ou 2 MDH près), la cause est établie.", "",
          "| Titre | Période | Notre calcul | Société | Écart | Location retirée | Cause | Pièce de la société |",
          "|---|---|---|---|---|---|---|---|"]
    for d in sorted(m["dettes"], key=lambda d: (d["cause"] == "concordant", d["ticker"], d["periode"])):
        L.append(f"| {d['ticker']} | {d['periode']} | {_f(d['nous'])} | {_f(d['publie'])} | {_f(d['ecart'])} | "
                 f"{_f(d['location_retiree'])} | {d['cause']} | {d['piece']} |")
    L += ["", "### Nos deux calculs de dette nette, exercice 2025", "",
          "La fiche « États financiers » et les ratios publiés (dette nette / EBITDA) calculent chacun la dette. "
          "Lignes où ils diffèrent de plus de 1 % ou 2 MDH :", "",
          "| Titre | Ratios publiés | Fiche états financiers | Société |", "|---|---|---|---|"]
    for s in S:
        d = s["dette_2025"]
        if d["ratios"] is not None and d["fiche"] is not None and abs(d["ratios"] - d["fiche"]) > max(2.0, abs(d["fiche"]) * .01):
            L.append(f"| {s['ticker']} | {_f(d['ratios'])} | {_f(d['fiche'])} | {_f(d['societe'])} |")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sortie", default="docs/revue/REVUE_FONDAMENTAUX.md")
    ap.add_argument("--jour", default=None, help="date affichée (AAAA-MM-JJ) ; défaut : updated de data.json")
    a = ap.parse_args()
    m = mesurer()
    jour = a.jour or str(_json("data.json").get("updated", ""))[:10]
    chemin = os.path.join(RACINE, a.sortie)
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(rapport(m, jour))
    print(f"{a.sortie} : {len(m['societes'])} titres, {len(m['dettes'])} paires de dette")


if __name__ == "__main__":
    main()
