#!/usr/bin/env python3
"""Suivi de la fiabilisation, une ligne par titre (commande d'Abd Moutalib, 24/12/2026).

    python3 tools/suivi_fiabilisation.py            → affiche le bilan
    python3 tools/suivi_fiabilisation.py --ecrire   → réécrit docs/SUIVI_FIABILISATION.md

Niveau visé (Delta Holding), de 2020 au 1er semestre 2026, sur neuf lignes :
une case est remplie, ou vide avec une raison DÉFINITIVE (non publié, sans objet,
pas encore cotée). « Non relevé » et « non lu » ne sont pas des raisons
définitives : elles comptent « à reprendre ». Lecture seule des dossiers ;
aucun chiffre n'est calculé pour remplir une case.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

LIGNES = {
    "chiffre_affaires": "CA / PNB", "resultat_exploitation": "résultat d'exploitation",
    "resultat_net_ensemble": "résultat net", "resultat_net_part_groupe": "RNPG",
    "interets_minoritaires": "minoritaires", "capitaux_propres_part_groupe": "fonds propres",
    "dette_nette_publiee": "dette nette publiée", "flux_exploitation": "flux d'exploitation",
    "flux_investissement": "flux d'investissement"}
DEBUT = "2020-06-30"
# Une raison qui dit que NOUS n'avons pas lu, pas que la société n'a pas publié.
A_REPRENDRE = re.compile(
    r"non relev|non lu\b|non lus\b|non relus?\b|image sans texte|non retrouv|non recherch|sans couche texte"
    r"|à confirmer|non reconstitu|non calculée sur", re.I)


def a_reprendre(raison: str | None) -> bool:
    return not raison or bool(A_REPRENDRE.search(raison))


def bilan_titre(dossier: dict) -> dict:
    """{remplies, definitives, reprendre: [(période, ligne)]} sur DEBUT → aujourd'hui."""
    remplies, definitives, reprendre = 0, 0, []
    for nom, p in dossier["periodes"].items():
        if p["cloture"] < DEBUT:
            continue
        for k in LIGNES:
            c = p["donnees"].get(k) or {}
            if c.get("valeur_mdh") is not None:
                remplies += 1
            elif k == "dette_nette_publiee" and (dossier.get("archetype") in ("bank", "insurance")
                                                 or dossier.get("recherche_dette_publiee")):
                definitives += 1          # sans objet pour une banque ou un assureur ; cherchée dans les documents, la société n'en publie pas
            elif a_reprendre(c.get("raison_null")):
                reprendre.append((nom, k))
            else:
                definitives += 1
    return {"remplies": remplies, "definitives": definitives, "reprendre": reprendre}


def ecart_dette(dossier: dict, fiche: dict) -> tuple | None:
    """(ratios, dossier) quand la dette nette 2025 des ratios n'est pas celle du dossier."""
    r = ((fiche.get("ratios_publies") or {}).get("dette_nette") or {})
    c = ((dossier["periodes"].get("FY2025") or {}).get("donnees") or {}).get("dette_nette_publiee") or {}
    a, b = r.get("valeur"), c.get("valeur_mdh")
    if a is None or b is None or r.get("date") != "2025-12-31":
        return None
    return (a, b) if abs(a - b) > 0.06 else None      # les ratios reprennent le chiffre publié tel quel


def tableau() -> list[dict]:
    import update_data as moteur
    from bvc_config import COMPANY_NAMES, INTRODUCTIONS, TICKERS_ALL, est_suspendu, sans_comptes
    if not moteur.FAITS_DATA:
        moteur.FAITS_DATA = json.loads((RACINE / "pipeline" / "faits_financiers.json").read_text(encoding="utf-8"))
    fond = json.loads((RACINE / "fondamentaux.json").read_text(encoding="utf-8"))
    out = []
    for t in sorted(set(TICKERS_ALL) | set(INTRODUCTIONS)):
        f = RACINE / "datasets" / "etats_financiers" / f"{t}.json"
        x = {"titre": t, "nom": COMPANY_NAMES.get(t, t), "remplies": 0, "definitives": 0, "reprendre": [],
             "ecart_dette": None, "pb_au": None, "pb_motif": None}
        if not f.exists():
            x["etat"] = "impossible"
            x["pourquoi"] = ("aucun compte publié par la société" if sans_comptes(t)
                             else "cotation suspendue, aucun dossier" if est_suspendu(t) else "aucun dossier")
            out.append(x)
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        x.update(bilan_titre(d))
        x["ecart_dette"] = ecart_dette(d, fond.get(t) or {})
        x["pb_au"] = (moteur._pb_detail(t, 1.0) or {}).get("fonds_propres_au")
        x["pb_motif"] = moteur._motif_pb_absent(t)
        manques = []
        if x["reprendre"]:
            manques.append(f"{len(x['reprendre'])} case(s) à relire")
        if x["ecart_dette"]:
            manques.append("dette nette 2025 des ratios {:g} ≠ dossier {:g} MDH".format(*x["ecart_dette"]))
        x["etat"] = "à compléter" if manques else "conforme"
        x["pourquoi"] = " ; ".join(manques)
        out.append(x)
    return out


def _fr(d: str | None) -> str:
    return "/".join(reversed(d.split("-"))) if d else "—"


def markdown(lignes: list[dict]) -> str:
    n = {e: sum(x["etat"] == e for x in lignes) for e in ("conforme", "à compléter", "impossible")}
    s = ["# Suivi de la fiabilisation, titre par titre", "",
         "Écrit par `tools/suivi_fiabilisation.py --ecrire` : ne pas modifier à la main.", "",
         "Niveau visé : celui de Delta Holding, de 2020 au 1er semestre 2026, sur neuf lignes "
         f"({', '.join(LIGNES.values())}).",
         "Une case vide est acceptée si la société n'a pas publié le chiffre, s'il est sans objet, ou si elle "
         "n'était pas encore cotée. « Non lu » n'est pas accepté.", "",
         f"**{n['conforme']} titres conformes sur {len(lignes)}** · {n['à compléter']} à compléter · "
         f"{n['impossible']} impossibles · {sum(len(x['reprendre']) for x in lignes)} cases à relire.", "",
         "| Titre | Société | État | Remplies | Vides justifiées | À relire | P/B au bilan du | Reste à faire |",
         "|---|---|---|---:|---:|---:|---|---|"]
    for x in lignes:
        pb = _fr(x["pb_au"]) if x["pb_au"] else (x["pb_motif"] or "—")
        s.append(f"| {x['titre']} | {x['nom']} | {x['etat']} | {x['remplies']} | {x['definitives']} | "
                 f"{len(x['reprendre'])} | {pb} | {x['pourquoi'] or '—'} |")
    s += ["", "## Cases à relire", ""]
    for x in lignes:
        if x["reprendre"]:
            par = {}
            for p, k in x["reprendre"]:
                par.setdefault(LIGNES[k], []).append(p)
            s.append(f"- **{x['titre']}** : " + " ; ".join(f"{k} ({', '.join(v)})" for k, v in par.items()))
    return "\n".join(s) + "\n"


def main() -> int:
    lignes = tableau()
    texte = markdown(lignes)
    if "--ecrire" in sys.argv[1:]:
        (RACINE / "docs" / "SUIVI_FIABILISATION.md").write_text(texte, encoding="utf-8")
    print(texte.split("\n")[7])
    for x in lignes:
        if x["etat"] != "conforme":
            print(f"  {x['titre']:5} {x['etat']} — {x['pourquoi']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
