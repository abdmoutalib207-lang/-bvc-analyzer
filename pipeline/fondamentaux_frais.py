#!/usr/bin/env python3
"""La société a-t-elle publié des comptes plus récents que les nôtres ?

⚠️ LA QUESTION QUE PERSONNE N'AVAIT POSÉE
─────────────────────────────────────────
Le terminal affiche « fondamentaux · 18/06/2026 (99 j) » et s'arrête là. Un
âge, sans point de comparaison. Quatre-vingt-dix-neuf jours, est-ce grave ?
On ne peut pas le dire — **tant qu'on ignore si la société a publié entre-temps**.

Relevé le 25/09/2026 : **dix-huit sociétés cotées ont déposé leurs comptes du
premier semestre 2026 entre le 7 et le 24 septembre.** Nos chiffres pour ces
mêmes titres datent tous de juin. Et ces dépôts étaient **déjà dans notre
collecte d'actualités depuis des jours**.

La source existait, nous étions à sa porte, personne n'était entré.

⚠️ CE MODULE NE LIT PAS LES CHIFFRES, ET C'EST DÉLIBÉRÉ
Il dit QUE des comptes plus récents existent, QUAND ils ont été déposés et OÙ
les lire. Il ne dit pas ce qu'ils contiennent.

Extraire un bénéfice par action de cent rapports aux mises en page
hétérogènes est un travail distinct, et le faire mal produirait des chiffres
faux là où il n'y en avait aucun — le pire des deux mondes, parce qu'un
lecteur retient le nombre et oublie l'avertissement.

⚠️ CE QU'IL CHANGE QUAND MÊME, ET CE N'EST PAS RIEN
« 99 jours » devient « 99 jours, et la société a publié ses comptes
semestriels il y a deux jours ». Le premier est une information sur nous ; le
second est une information sur ce qu'il faut faire. Avec le lien vers le
dépôt, la mise à jour manuelle cesse d'être une chasse.

⚠️ ON NE RÉINVENTE PAS LA CLASSIFICATION
Un dépôt est retenu sur les deux champs du collecteur : `source_tier == "S1"`
(source officielle — AMMC, société, Bourse) et `event_type == "resultats"`.
Reconstruire ce jugement ici par expressions régulières créerait une seconde
définition de « la société a publié », et deux définitions finissent toujours
par diverger.
"""

from __future__ import annotations

import re
from datetime import date

from pipeline.comptes_releves import derniere_cloture

# ⚠️ Un dépôt antérieur à nos chiffres n'apprend rien : c'est celui dont ils
# sont probablement tirés. Seul un dépôt POSTÉRIEUR signale un retard.
# La marge de un jour absorbe les décalages d'horodatage entre la date de
# dépôt et celle de la saisie.
MARGE_JOURS = 1


def _jour(v) -> date | None:
    """Une date, ou None. Accepte « 2026-09-24 » comme « 2026-09-24T12:03:08Z »."""
    if not v:
        return None
    try:
        return date.fromisoformat(str(v)[:10])
    except (TypeError, ValueError):
        return None


def depots_officiels(articles: list) -> dict:
    """{ticker: {date, titre, url}} — le dépôt de comptes le plus RÉCENT.

    ⚠️ Un émetteur non rattaché à un ticker est ignoré, pas deviné. Relevé du
    25/09 : « Saham Leasing - CP relatif aux résultats du 1er semestre 2026 »
    porte `tickers: []`. Lui attribuer un ticker par ressemblance de nom
    rejouerait le piège d'`IDB_TICKER_MAP`, où le `SNA` du bulletin est
    Stokvis et non Sonasid.
    """
    out: dict[str, dict] = {}
    for x in articles or []:
        if not isinstance(x, dict):
            continue
        # ⚠️ Le jugement du collecteur, pas le nôtre.
        if x.get("source_tier") != "S1" or x.get("event_type") != "resultats":
            continue
        j = _jour(x.get("date"))
        if not j:
            continue
        for t in (x.get("tickers") or []):
            garde = out.get(t)
            if garde and _jour(garde["date"]) >= j:
                continue
            out[t] = {"date": j.isoformat(), "titre": x.get("title"),
                      "url": x.get("url"),
                      "source": x.get("publisher") or x.get("source")}
    return out


def retard(fond_asof, depot: dict | None) -> dict | None:
    """Ce que le dépôt dit de nos chiffres, ou None s'il ne dit rien.

    ⚠️ `fond_asof` absent est un cas RÉEL et distinct : quatre titres — T2S,
    MDP, DLM, DIS — sont absents de `fondamentaux.json` et retombent sur la
    table figée, qui ne porte aucune date. Pour eux, tout dépôt est un retard,
    et son ampleur est inconnue plutôt que nulle.
    """
    if not depot:
        return None
    d = _jour(depot.get("date"))
    if not d:
        return None
    a = _jour(fond_asof)
    if a is None:
        return {**depot, "retard_jours": None,
                "_lecture": ("la société a publié des comptes, et nos chiffres "
                             "ne portent aucune date — impossible de dire "
                             "s'ils en tiennent compte")}
    ecart = (d - a).days
    if ecart <= MARGE_JOURS:
        return None
    return {**depot, "retard_jours": ecart,
            "_lecture": (f"comptes déposés le {d.isoformat()}, "
                         f"nos chiffres datent du {a.isoformat()} — "
                         f"{ecart} jours d'écart")}


# ⚠️ « À LIRE » SUR UN DOCUMENT DÉJÀ LU — 28/12/2026. Sept fiches portaient
# « Publication du … à lire », dont Stokvis pour le rapport que la même fiche
# cite. La date de saisie des fondamentaux ne dit pas ce qui est relevé : le
# relevé vit dans `datasets/etats_financiers/`. Une société arrête des comptes
# tous les six mois ; un dépôt fait avant le prochain arrêté ne peut donc rien
# apporter de plus récent que la dernière clôture relevée.
_SEMESTRE = re.compile(r"\b(1er|premier) semestre (?:de |de l'année )?(20\d\d)", re.I)
_ARRETE = re.compile(r"\bau (\d{1,2})(?:er)? (mars|juin|septembre|décembre) (20\d\d)", re.I)
_MOIS = {"mars": 3, "juin": 6, "septembre": 9, "décembre": 12}
_AVERTIT = re.compile(r"avertissement|profit warning|rectifi|modificati|erratum", re.I)


def periode_du_titre(titre) -> str | None:
    """La clôture que le TITRE du dépôt nomme (« 1er semestre 2026 »), ou None."""
    t = str(titre or "")
    if x := _ARRETE.search(t):
        return f"{x[3]}-{_MOIS[x[2].lower()]:02d}-{int(x[1]):02d}"
    x = _SEMESTRE.search(t)
    return f"{x[2]}-06-30" if x else None


def deja_releve(depot: dict, cloture: str | None) -> bool:
    """Ce dépôt porte-t-il sur une période que nos états financiers ont déjà ?

    `cloture` : la dernière clôture relevée (résultat net ET capitaux propres).
    Un avertissement ou un rectificatif n'est tu que si son titre nomme une
    période relevée ; un rectificatif, jamais : il peut changer un chiffre lu."""
    c, d = _jour(cloture), _jour(depot.get("date"))
    if not c or not d:
        return False
    titre = str(depot.get("titre") or "")
    if depot.get("avertissement") or _AVERTIT.search(titre):
        p = periode_du_titre(titre)
        return bool(p and p <= c.isoformat()) and not re.search(r"rectifi|modificati|erratum", titre, re.I)
    mois = c.month + 6                                    # fin du prochain arrêté, au mois près
    return (d.year, d.month) <= (c.year + (mois - 1) // 12, (mois - 1) % 12 + 1)


def par_ticker(tickers: list, articles: list, depots_ammc: dict | None = None,
               integres: dict | None = None, clotures: dict | None = None) -> dict:
    """{ticker: retard} pour les seuls titres en retard.

    `clotures` — {ticker: dernière clôture relevée}. Absent : lu dans
    `datasets/etats_financiers/` (voir `deja_releve`).

    ⚠️ `depots_ammc` — ajouté le 29/09/2026 : les dépôts lus directement sur
    la liste du régulateur (`depots_ammc.py`). Les actualités étiquetées en
    manquaient une douzaine. Des deux sources, la plus RÉCENTE l'emporte.

    ⚠️ `integres` — {ticker: url du dépôt intégré}, ajouté le 06/10/2026. T2S,
    sans fiche dans fondamentaux.json (R8), restait signalé « en retard » alors
    que son dépôt S1 était intégré dans datasets/resultats_s1_2026.json : sans
    date propre, tout dépôt passait pour un retard. Un dépôt DÉJÀ INTÉGRÉ ne
    signale rien.
    """
    depots = depots_officiels(articles)
    for t, d in (depots_ammc or {}).items():
        if t not in depots or (_jour(d.get("date")) or date.min) > (_jour(depots[t]["date"]) or date.min):
            depots[t] = d
    out = {}
    for x in tickers or []:
        sym = (x or {}).get("symbol")
        if not sym:
            continue
        dep = depots.get(sym)
        if dep and dep.get("url") and (integres or {}).get(sym) == dep.get("url"):
            continue
        if dep and deja_releve(dep, derniere_cloture(sym) if clotures is None else clotures.get(sym)):
            continue
        r = retard(((x.get("_meta") or {}).get("fond_asof")), dep)
        if r:
            out[sym] = r
    return out


def resume(retards: dict, tickers: list) -> dict:
    """De quoi écrire une ligne honnête dans le flux."""
    n = len(retards)
    dates = sorted(r["date"] for r in retards.values())
    return {
        "titres_en_retard": n,
        "sur": len(tickers or []),
        "depot_le_plus_ancien": dates[0] if dates else None,
        "depot_le_plus_recent": dates[-1] if dates else None,
        "_lecture": (
            f"{n} société(s) ont déposé des comptes postérieurs à nos "
            f"fondamentaux. Le dépôt dit QUE des chiffres plus récents "
            f"existent et OÙ les lire ; il ne dit pas ce qu'ils contiennent."
            if n else
            "aucune société n'a déposé de comptes postérieurs à nos chiffres"),
    }
