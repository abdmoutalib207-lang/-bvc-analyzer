#!/usr/bin/env python3
"""Les dépôts de résultats, lus à la source : la liste des communiqués AMMC.

⚠️ POURQUOI CE MODULE — 29/09/2026
──────────────────────────────────
Le détecteur de comptes récents (`fondamentaux_frais.py`) ne voyait que les
publications que le collecteur d'actualités avait ÉTIQUETÉES avec un code de
titre. Relevé ce soir-là sur les 15 dernières pages de l'AMMC : 58 dépôts de
résultats semestriels, dont une douzaine de NOS titres jamais signalés —
CMGP et Vicenne (MASI 1), Salafin, AFMA, Agma, BMCI, Fenie Brossette,
Holcim, SBM, SNEP, Taqa, Mutandis. Et l'étiquetage se trompait aussi dans
l'autre sens : trois articles sur les « alliances » politiques d'après les
élections étaient rattachés à Alliances (ADI).

On lit donc la liste du régulateur elle-même. Chaque entrée porte une date,
un titre « Émetteur - objet » et le lien du dépôt.

⚠️ L'IDENTITÉ NE SE DEVINE PAS
Trois voies, et aucune ressemblance de noms :
  1. `ammc_etats_financiers.resoudre()` — code entre parenthèses posé par
     l'émetteur, ou nom normalisé en correspondance ENTIÈRE ;
  2. un nom égal à un CODE OFFICIEL BVC de `IDB_TICKER_MAP` (« SBM » est
     notre SBS, « BCP », « CMT », « SMI ») — vérifié sans doublon ;
  3. `ALIAS_AMMC` pour les trois noms que l'AMMC écrit autrement que nous.
Un émetteur qui ne passe aucune voie est IGNORÉ : Autoroutes du Maroc, OCP,
TMPA, Saham Bank… émettent des obligations, pas des actions cotées.

    python pipeline/depots_ammc.py        # met à jour pipeline/depots_ammc.json
"""

from __future__ import annotations

import html as _html
import json
import re
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

BASE = "https://www.ammc.ma"
LISTE = BASE + "/fr/communiques-presse-emetteurs"
CACHE = Path(__file__).parent / "depots_ammc.json"
UA = "BVC-Analyzer/1.0 (recherche quantitative; contact via le dépôt GitHub)"
# Dix entrées par page. Huit pages couvrent les jours de rush de fin de
# semestre (≈ 60 dépôts en deux jours relevés le 29/09) ; le cache accumule
# ce qui a déjà été vu, donc un passage manqué ne perd rien.
PAGES = 8
PAUSE = 0.4
CONSERVES = 600

# Noms que l'AMMC écrit autrement que notre référentiel. Chacun relevé sur la
# liste du 29/09/2026 et rapproché du titre coté correspondant.
ALIAS_AMMC = {
    "eqdom": "EQD",          # « Eqdom » — notre « Crédit Eqdom »
    "labelvie": "LBV",       # « LabelVie » — notre « Label Vie »
    "marsa maroc": "MSA",    # « Marsa Maroc » — notre « Sodep-Marsa Maroc »
    # Ajoutés le 30/09/2026 : leurs dépôts S1 (29-30/09) n'entraient pas dans
    # la file d'attente. Noms tels que l'AMMC les écrit ; identités établies
    # par les chiffres (Rebab : BPA 2025 5,97 = yuna ; T2S : capitalisation
    # yuna ÷ 21 785 174 actions du référentiel de l'opérateur).
    "rebab company": "REB",  # « Rebab Company »
    "t2s": "T2S",            # « T2S Group » (le normaliseur retire « group »)
    # Ajouté le 01/10/2026 : « Addoha - Résultats financiers du 1er semestre
    # 2026 » (30/09) n'entrait pas dans la file d'attente. Notre référentiel
    # dit « Douja Prom Addoha » ; même émetteur, ISIN MA0000011512.
    "addoha": "ADH",
    # Ajouté le 20/10/2026 : « Compagnie de Transports au Maroc - Résultats
    # financiers du 1er semestre 2026 » (Bourse de Casablanca, ctm_s1_26.pdf)
    # restait non apparié. Notre référentiel dit « CTM » ; ISIN MA0000010340.
    "compagnie de transports au maroc": "CTM",
    # Ajoutés le 05/10/2026 : « Ennakl Automobiles - Résultats financiers du
    # 1er semestre 2026 » (02/10) ne passait aucune des trois voies — notre
    # nom est « Ennakl » — et la file d'attente affichait 0. Même défaut pour
    # « DLM (Delattre Levivier Maroc) » (le normaliseur garde la parenthèse).
    "ennakl automobiles": "ENK",
    "dlm delattre levivier maroc": "DLM",
    # Ajouté le 08/12/2026 : Sanlam Maroc a absorbé Allianz Maroc ; l'AMMC
    # écrit « SanlamAllianz Maroc » depuis le 20/11/2026 (« CP relatif aux
    # indicateurs du 3ème trimestre 2026 », CP_SANLAMALLIANZ_MAROC_T3_26.PDF),
    # même fiche émetteur AMMC (n° 2760) que « Sanlam Maroc ». Notre
    # référentiel dit « Sanlam Maroc » (SAF).
    "sanlamallianz maroc": "SAF",
}

# ⚠️ « indicateurs » N'EN FAIT PAS PARTIE. Relevé le 29/09 sur RDS : « CP
# relatif aux indicateurs du 2ème trimestre 2026 » donne un chiffre d'affaires
# trimestriel, pas des comptes. Le compter comme un dépôt de résultats
# signalerait « comptes plus récents publiés » là où il n'y en a aucun.
_RESULTATS = re.compile(r"(?i)r[ée]sultats|rapport financier|\bRFS\b|profit warning")
_AVERTISSEMENT = re.compile(r"(?i)profit warning|avertissement")

# ⚠️ « RÉSULTATS » D'UNE OPÉRATION ≠ COMPTES — 01/01/2027. Le briefing du 31/12
# annonçait un dépôt de résultats d'Attijariwafa : c'étaient les « résultats de
# l'emprunt obligataire » (montants souscrits). Cinq des 132 titres retenus
# étaient dans ce cas (ATW, WTC, LPH, CMT, HAL), et le plus récent masquait le
# dernier vrai dépôt quand le registre en avait un (CMT). La liste des opérations est FERMÉE : un libellé
# inconnu reste retenu, car manquer des comptes coûte plus qu'un titre de trop.
_RESULTATS_OPERATION = re.compile(
    r"(?i)\br[ée]sultats\s+(?:provisoires\s+|d[ée]finitifs\s+)?(?:de\s+la\s+|de\s+l['’]\s*|des\s+|du\s+|de\s+|d['’]\s*)"
    r"(?:op[ée]rations?\s+(?:de\s+la\s+|de\s+l['’]\s*|de\s+|d['’]\s*))?"
    r"(?:emprunts?|[ée]missions?|placements?|souscriptions?|augmentations?\s+(?:de|du)\s+capital"
    r"|introductions?\s+en\s+bourse|IPO|OP[AVRE]|offres?|rachats?\s+d['’]\s*actions)\b")
# Le même titre peut annoncer les deux : « … de l'OPA et du 1er semestre ».
_PERIODE_COMPTABLE = re.compile(r"(?i)\bsemestre|\btrimestre|\bcomptes\b|\bannuels\b|[ée]tats financiers")


def est_resultat_d_operation(texte: str | None) -> bool:
    """« Résultats » d'un emprunt, d'une introduction, d'une offre… et rien d'autre. Pure."""
    t = texte or ""
    if not _RESULTATS_OPERATION.search(t):
        return False
    reste = _RESULTATS_OPERATION.sub(" ", t)
    return not (_RESULTATS.search(reste) or _PERIODE_COMPTABLE.search(reste))


def est_depot_de_resultats(titre: str | None) -> bool:
    """Ce titre annonce-t-il des résultats comptables (ou un avertissement) ? Pure.

    LA définition, commune au briefing, au moteur et au contrôle avec la Bourse."""
    t = titre or ""
    return bool(_RESULTATS.search(t)) and not est_resultat_d_operation(t)


def parser_page(page: str) -> list[dict]:
    """Les entrées d'une page de la liste. Fonction pure."""
    out = []
    for li in re.findall(r'<li class="actualites-row">(.*?)</li>', page, flags=re.S):
        d = re.search(r'datetime="(\d{4}-\d{2}-\d{2})', li)
        t = re.search(r'views-field-title"><span class="field-content">(.*?)</span>', li, flags=re.S)
        u = re.search(r'href="([^"]+\.pdf)"', li)
        if not (d and t):
            continue
        titre = " ".join(_html.unescape(re.sub(r"<[^>]+>", "", t.group(1))).split())
        out.append({"date": d.group(1), "titre": titre,
                    "url": (BASE + u.group(1)) if u and u.group(1).startswith("/") else (u.group(1) if u else None)})
    return out


def emetteur(titre: str) -> str:
    return titre.split(" - ")[0].strip()


def resoudre_emetteur(nom: str) -> str | None:
    """Notre ticker pour un nom d'émetteur AMMC, ou None."""
    from pipeline.ammc_etats_financiers import normaliser, resoudre
    from bvc_config import IDB_TICKER_MAP
    t = resoudre(nom)
    if t:
        return t
    officiels = {v: k for k, v in IDB_TICKER_MAP.items() if v}
    if nom.strip() in officiels:
        return officiels[nom.strip()]
    return ALIAS_AMMC.get(normaliser(nom))


def depots_par_ticker(entrees: list[dict]) -> dict:
    """{ticker: le dépôt de résultats le plus récent}. Fonction pure.

    Un avertissement sur résultats (« profit warning ») est signalé comme tel :
    il annonce des comptes, il n'en contient pas.
    """
    out: dict[str, dict] = {}
    for e in entrees:
        if not est_depot_de_resultats(e.get("titre")):
            continue
        t = resoudre_emetteur(emetteur(e["titre"]))
        if not t:
            continue
        if t in out and out[t]["date"] >= e["date"]:
            continue
        out[t] = {"date": e["date"], "titre": e["titre"], "url": e.get("url"),
                  "source": "AMMC — liste des communiqués des émetteurs",
                  **({"avertissement": True} if _AVERTISSEMENT.search(e["titre"]) else {})}
    return out


def _lire(url: str) -> str:
    req = Request(url, headers={"User-Agent": UA})
    with urlopen(req, timeout=30) as r:  # noqa: S310 — URL fixe du régulateur
        return r.read().decode("utf-8", "ignore")


def collecter(pages: int = PAGES, lire=_lire, pause: float = PAUSE) -> list[dict]:
    """Les entrées des `pages` premières pages, plus récentes d'abord."""
    out = []
    for p in range(pages):
        out.extend(parser_page(lire(f"{LISTE}?page={p}")))
        if pause:
            time.sleep(pause)
    return out


def fusionner(anciennes: list[dict], nouvelles: list[dict]) -> list[dict]:
    """Accumule sans doublon (clé : lien du dépôt, sinon titre + date)."""
    vus, out = set(), []
    for e in sorted(nouvelles + anciennes, key=lambda z: z["date"], reverse=True):
        k = e.get("url") or (e["titre"], e["date"])
        if k in vus:
            continue
        vus.add(k)
        out.append(e)
    return out[:CONSERVES]


def charger() -> list[dict]:
    try:
        return json.loads(CACHE.read_text(encoding="utf-8")).get("entrees") or []
    except (OSError, ValueError):
        return []


def mettre_a_jour(lire=_lire) -> list[dict]:
    entrees = fusionner(charger(), collecter(lire=lire))
    CACHE.write_text(json.dumps({"source": LISTE, "entrees": entrees},
                                ensure_ascii=False, indent=1), encoding="utf-8")
    return entrees


if __name__ == "__main__":
    e = mettre_a_jour()
    d = depots_par_ticker(e)
    print(f"{len(e)} entrées ; {len(d)} titres avec un dépôt de résultats : {', '.join(sorted(d))}")
