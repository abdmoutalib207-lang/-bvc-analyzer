"""Depuis quand le volume d'un titre est-il un NOMBRE DE TITRES ? (29/12/2026)

⚠️ POURQUOI. Nos séries commencent en juin 2023, l'export de l'opérateur (« Titres
Échangés ») quelques mois plus tard. Avant lui, notre ancienne source versait dans
`v` un MONTANT EN DIRHAMS, ou le COURS quand rien ne s'était échangé (voir
`volume_titres.py`). ATW passe de 241 650 824 le 22/09/2023 à 8 553 le 25/09.

LE CRITÈRE, titre par titre. Le repère est la première séance de l'export de
l'opérateur (`datasets/historiques_importes/<T>.json`, `periode_source`). À partir
de lui, le volume vient de la pièce. Avant lui, aucun document ne dit l'unité : le
bloc entier est ÉCARTÉ, sauf si ses propres chiffres prouvent des titres, par les
DEUX signes suivants :
  1. une séance au moins porte un volume inférieur au plus bas du jour : un
     montant en dirhams ne le peut pas, une seule action coûte au moins ce prix ;
  2. l'échelle est celle d'après : médiane avant ÷ médiane des 120 séances
     échangées suivantes < √cours. Des titres donnent un rapport proche de 1, des
     dirhams un rapport proche du cours ; √cours est à mi-chemin des deux.
TGCC est le seul titre qui passe les deux (11 séances de 2022 et 2023 sous le cours,
même échelle). HPS a quelques séances en titres dans un bloc en dirhams : il reste
écarté en entier, faute de pouvoir dire lesquelles.

⚠️ RIEN N'EST RÉÉCRIT. Les chandelles gardent leur `v` d'origine ; ce module dit
lesquels ne pas lire. Aucun score ne l'appelle (R8).

Usage : python3 pipeline/volumes_lisibles.py   (la liste, titre par titre)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from statistics import median

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))
IMPORTS = RACINE / "datasets" / "historiques_importes"
SEANCES_REPERE = 120
FENETRE_OBV = 20


def _v(b) -> float:
    try:
        v = float(b.get("v") or 0)
    except (TypeError, ValueError):
        return 0.0
    return v if math.isfinite(v) else 0.0


def debut_export(ticker: str, dossier: Path = IMPORTS) -> str | None:
    """Première séance de l'export de l'opérateur, None s'il n'y en a pas."""
    try:
        periode = json.loads((dossier / f"{ticker}.json").read_text(encoding="utf-8")).get("periode_source")
    except (OSError, ValueError):
        return None
    return str(periode[0])[:10] if periode else None


def examiner(bougies, repere: str | None) -> dict | None:
    """Le bloc d'avant `repere` jugé, ou None s'il n'y en a pas. Fonction pure."""
    if not repere:
        return None
    avant = [b for b in bougies or [] if str(b["d"])[:10] < repere]
    ech = [b for b in avant if _v(b) > 0]
    if not ech:
        return None
    apres = [_v(b) for b in bougies if str(b["d"])[:10] >= repere and _v(b) > 0][:SEANCES_REPERE]
    cours = median(float(b["c"]) for b in ech)
    rapport = median(map(_v, ech)) / median(apres) if apres else None
    # « + 1 » : l'ancienne source tronquait à l'unité (33 pour un cours de 33,50).
    sous = sum(1 for b in ech if _v(b) + 1 < float(b["l"]))
    return {"avant": repere, "du": str(avant[0]["d"])[:10], "au": str(avant[-1]["d"])[:10],
            "n": len(avant), "egales_au_cours": sum(1 for b in ech if abs(_v(b) - float(b["c"])) <= 1),
            "sous_le_plus_bas": sous, "rapport": rapport, "cours_median": cours,
            "en_titres": bool(sous and rapport is not None and rapport < math.sqrt(cours))}


def volumes_ecartes(ticker: str, bougies, dossier: Path = IMPORTS) -> dict | None:
    """{"avant": date, "n": séances} : volumes à ne pas lire comme des titres, ou None."""
    x = examiner(bougies, debut_export(ticker, dossier))
    return {"avant": x["avant"], "n": x["n"]} if x and not x["en_titres"] else None


def en_titres(ticker: str, bougies) -> list:
    """Un booléen par bougie, dans l'ordre des dates : son volume est-il lisible ?"""
    x = volumes_ecartes(ticker, bougies)
    return [not x or str(b["d"])[:10] >= x["avant"] for b in sorted(bougies, key=lambda b: b["d"])]


def obv_recent(ticker: str, bougies, calendrier, ecartes: dict | None = None,
               fenetre: int = FENETRE_OBV) -> dict | None:
    """Variation de l'OBV sur les `fenetre` dernières séances du MARCHÉ, en titres.

    Titres échangés les jours de hausse moins ceux des jours de baisse, un jour à
    cours inchangé comptant zéro. Volumes en actions d'après division (`SPLITS`). None si une séance n'a pas de précédente connue,
    ou si la fenêtre touche un volume écarté.
    """
    from bvc_config import SPLITS
    if len(calendrier) < fenetre:
        return None
    seances = sorted(calendrier)[-fenetre:]
    b = [x for x in bougies or [] if x.get("c") is not None and str(x["d"])[:10] <= seances[-1]]
    i0 = next((i for i, x in enumerate(b) if str(x["d"])[:10] >= seances[0]), None)
    if not b or i0 == 0 or (ecartes and seances[0] < ecartes["avant"]):
        return None
    total = 0.0
    if i0 is not None:
        for i in range(i0, len(b)):
            v = _v(b[i])
            for op in SPLITS.get(ticker) or []:
                if str(b[i]["d"])[:10] < op["date"]:
                    v *= op["ratio"]
            ecart = float(b[i]["c"]) - float(b[i - 1]["c"])
            total += v if ecart > 0 else -v if ecart < 0 else 0
    return {"titres": round(total), "seances": fenetre, "du": seances[0], "au": seances[-1]}


def main() -> int:
    lignes = []
    for f in sorted((RACINE / "pipeline" / "candles").glob("*.json")):
        b = json.loads(f.read_text(encoding="utf-8"))
        x = examiner(b, debut_export(f.stem)) if b else None
        if x:
            lignes.append((f.stem, x))
    print("titre,etat,du,au,seances,dont_egales_au_cours,volume_sous_le_plus_bas,rapport_avant_apres,cours_median")
    for t, x in lignes:
        print(f"{t},{'conserve' if x['en_titres'] else 'ecarte'},{x['du']},{x['au']},{x['n']},"
              f"{x['egales_au_cours']},{x['sous_le_plus_bas']},{x['rapport']:.1f},{x['cours_median']:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
