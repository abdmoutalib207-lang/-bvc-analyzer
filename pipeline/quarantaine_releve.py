"""Quarantaine de la synthèse de séance — lot 1b-1, stabilité du run (19/12/2026).

POURQUOI
────────
Deux contrôles comparent la SYNTHÈSE de séance servie par l'opérateur (volume
du marché central) à la SOMME de nos montants par titre :

  A. `test_briefing::test_le_total_du_briefing_egale_le_volume_de_l_operateur`
     — total du briefing (`concentration.total_dh`) contre `masi.volume_mad`,
     à 0,05 % près ;
  B. `test_tableau_de_bord_seance::test_le_releve_publie_se_recoupe_reellement`
     — titres du relevé (`titresDuReleve` du terminal) contre le volume de la
     séance du briefing, à 0,5 % près.

Du 05/11 au 18/12, ils ont refusé la publication cinq jours sur douze jours
touchés (06/11, 13/11, 16/11, 25/11, 16/12 : voir
docs/POST_MORTEMS_MOTEUR_2026-11_2026-12.md). Les COURS étaient justes à
chaque fois. L'élément douteux était une synthèse — en retard, en avance, mal
datée, ou un titre coté hors de notre registre.

CE QUE FAIT LA QUARANTAINE
──────────────────────────
Elle rejoue les deux comparaisons AVANT l'écriture du briefing, avec les
mêmes règles que les tests. Si l'une échoue :

  · `data.json` porte `masi.recoupement` : statut « non_recoupe » et, pour
    chaque contrôle en échec, les deux totaux, l'écart et la tolérance ;
  · le briefing perd sa CONCENTRATION (une part calculée sur un total qui ne
    recoupe pas n'a pas de sens) et sa phrase, et gagne un constat qui dit
    l'écart, en clair, à l'écran ;
  · les visuels par titre du tableau de bord se retirent déjà d'eux-mêmes
    (`titresDuReleve`) et le déclarent.

Les cours partent. Les deux tests ne bloquent plus quand l'écart est DÉCLARÉ et
que les chiffres déclarés sont ceux qu'ils mesurent ; un écart NON déclaré les
fait toujours échouer. Ce n'est pas une tolérance élargie : c'est un défaut
nommé et affiché au lieu d'un terminal figé.

⚠️ Ce module ne décide pas QUEL côté est faux. Le 06/11, c'étaient les
montants par titre (IDBourse, date fictive) ; le 16/12, la synthèse (CDG,
date de la veille). Le constat le dit sans trancher.

Fonctions pures, bibliothèque standard seulement (R4).
"""

from __future__ import annotations

import math

STATUT = "non_recoupe"
TOL_BRIEFING_REL = 0.0005      # contrôle A, test_briefing
TOL_BRIEFING_ABS = 10.0
TOL_RELEVE_REL = 0.005         # contrôle B, titresDuReleve du terminal
PREFIXE_CONCENTRATION = "L'activité est concentrée"
PREFIXE_CONSTAT = "Synthèse de séance non recoupée"


def _n(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _meta(t):
    return t.get("_meta") or {}


def controle_briefing(data: dict, briefing: dict) -> dict | None:
    """Contrôle A. None quand il ne s'applique pas (mêmes sorties que le test)."""
    c = briefing.get("concentration")
    masi = data.get("masi") or {}
    vol = _n(masi.get("volume_mad"))
    if not c or vol is None or c.get("lignes_approchees"):
        return None
    if str(masi.get("asof") or "")[:10] != str(briefing.get("seance") or "")[:10]:
        return None
    hors = _n(masi.get("volume_hors_registre_dh")) or 0.0
    total = float(c["total_dh"]) + hors
    ecart = abs(total - vol)
    tol = max(TOL_BRIEFING_ABS, vol * TOL_BRIEFING_REL)
    return {"controle": "total_briefing", "total_titres_dh": round(total),
            "volume_operateur_dh": round(vol), "ecart_dh": round(ecart),
            "tolerance_dh": round(tol), "ok": ecart <= tol}


def controle_releve(data: dict, briefing: dict) -> dict | None:
    """Contrôle B. None quand il ne s'applique pas (mêmes sorties que le test)."""
    j = (briefing.get("veille") or {}).get("jour") or {}
    masi = data.get("masi") or {}
    seance = briefing.get("seance")
    vol = _n(j.get("volume_mad"))
    if masi.get("asof") != seance or masi.get("transactions") != j.get("transactions"):
        return None
    tickers = data.get("tickers") or []
    # 25/11 (#385) : des cours postérieurs au relevé = relevé resté en retard.
    if any(str(_meta(t).get("prix_asof") or "") > str(seance or "") for t in tickers):
        return None
    if not seance or not vol:
        return None
    lignes = [t for t in tickers
              if _meta(t).get("prix_asof") == seance and not _meta(t).get("suspendu")
              and _n(t.get("chg")) is not None]
    somme = sum(_n(t.get("echange_dh")) or 0.0 for t in lignes) \
        + (_n(j.get("volume_hors_registre_dh")) or 0.0)
    ecart = abs(somme - vol)
    return {"controle": "titres_du_releve", "total_titres_dh": round(somme),
            "volume_operateur_dh": round(vol), "ecart_dh": round(ecart),
            "tolerance_dh": round(vol * TOL_RELEVE_REL),
            "ok": bool(lignes) and ecart / vol <= TOL_RELEVE_REL}


def evaluer(data: dict, briefing: dict) -> list[dict]:
    """Les contrôles en échec (vide si tout recoupe, ou si rien ne s'applique)."""
    sortie = []
    for f in (controle_briefing, controle_releve):
        r = f(data, briefing)
        if r is not None and not r["ok"]:
            sortie.append({k: v for k, v in r.items() if k != "ok"})
    return sortie


def _md(x: float) -> str:
    return f"{x / 1e6:,.1f}".replace(",", " ").replace(".", ",") + " M DH"


def phrase(r: dict) -> str:
    return (f"{PREFIXE_CONSTAT} : la somme des montants par titre ({_md(r['total_titres_dh'])}) "
            f"diffère du volume publié par l'opérateur ({_md(r['volume_operateur_dh'])}), "
            f"écart de {_md(r['ecart_dh'])}. Les cours par titre sont publiés ; la "
            "concentration et les visuels par titre sont retirés tant que les deux ne "
            "se recoupent pas.")


def appliquer(data: dict, briefing: dict) -> dict | None:
    """Met la synthèse en quarantaine si elle ne recoupe pas. Modifie EN PLACE
    `data` et `briefing` ; rend la déclaration, ou None (rien touché)."""
    echecs = evaluer(data, briefing)
    if not echecs:
        return None
    declare = {"statut": STATUT, "seance": briefing.get("seance"), "controles": echecs}
    data.setdefault("masi", {})["recoupement"] = declare
    briefing["recoupement"] = declare
    briefing["concentration"] = None
    constats = [c for c in briefing.get("constats") or []
                if not (isinstance(c, str) and c.startswith(PREFIXE_CONCENTRATION))]
    constats.insert(0, phrase(echecs[0]))
    briefing["constats"] = constats
    return declare


def declaration_conforme(data: dict, briefing: dict, controle: str,
                         total: float, volume: float) -> bool:
    """Vrai si l'écart mesuré par un test est celui que le moteur a DÉCLARÉ.

    Utilisé par les deux tests : un écart déclaré ne bloque pas ; un écart non
    déclaré, ou déclaré avec d'autres chiffres, bloque toujours."""
    d = (data.get("masi") or {}).get("recoupement") or {}
    if d.get("statut") != STATUT or d != (briefing.get("recoupement") or {}):
        return False
    r = next((c for c in d.get("controles") or [] if c.get("controle") == controle), None)
    if r is None:
        return False
    if abs(r.get("total_titres_dh", math.nan) - total) > 1 \
            or abs(r.get("volume_operateur_dh", math.nan) - volume) > 1:
        return False
    constats = briefing.get("constats") or []
    return (briefing.get("concentration") is None
            and any(isinstance(c, str) and c.startswith(PREFIXE_CONSTAT) for c in constats)
            and not any(isinstance(c, str) and c.startswith(PREFIXE_CONCENTRATION)
                        for c in constats))
