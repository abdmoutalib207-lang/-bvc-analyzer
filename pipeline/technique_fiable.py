"""Le pilier technique est-il lisible sur ce titre ? Règle unique, partagée par
le moteur (`update_data.py`) et par la mesure qui l'a justifiée
(`pipeline/mesure_neutralisation_tech.py`, publiée avec le calibrage
technique : `pipeline/mesure_score_tech.py`, résultats dans
`datasets/calibrage_technique/`).

⚠️ POURQUOI — étape 0 du calibrage technique, 03/10/2026
Rejoué au jour le jour sur trois ans, le pilier technique actuel annonce
l'INVERSE de la suite sur les titres peu liquides et au fixing : corrélation
de rang avec l'alpha à 5 séances −0,18 / −0,20 sur le tiers le moins liquide,
−0,19 / −0,30 au fixing (2023-24 / 2025-26). Avec peu d'échanges, la clôture
saute d'un côté à l'autre du carnet et revient : le pilier lit ce bruit comme
une tendance. Sur ces titres, sa part revient au fondamental (accord d'Abd
Moutalib, R8), jusqu'au nouveau pilier technique.

⚠️ LA RÈGLE, établie À LA DATE depuis les chandelles :
  · peu liquide : montant médian échangé sur les 20 dernières séances
    ÉCHANGÉES < 100 000 DH (`bvc_config.SEUIL_LIQUIDITE_DH`). ⚠️ Convention choisie
    le 29/12/2026, PAS un résultat de mesure : l'étape 0 et la mesure publiée
    ont été faites à 125 947 DH (tiers le moins liquide), et restent telles ;
  · au fixing : la majorité de ces 20 séances sont plates (O = H = B = C).
Un titre sans aucune séance échangée est traité comme peu liquide.
"""
from __future__ import annotations

from bvc_config import SEUIL_LIQUIDITE_DH as SEUIL_DH
from bvc_config import SEUIL_LISIBLE_DH, SEUIL_NON_LISIBLE_DH

FENETRE = 20


def motif_serie_courte(bougies) -> dict | None:
    """Motif d'un titre dont la série est trop courte pour le pilier technique.

    27/12/2026 : LBG (8 bougies) et WTC (2) affichaient « aucune chandelle » : le
    moteur écarte de son cache les séries de moins de 20 bougies, puis lisait
    cette absence comme un fichier vide. None si aucune bougie n'existe."""
    lignes = [b for b in bougies or [] if b.get("d")]
    if not lignes:
        return None
    s = "s" if len(lignes) > 1 else ""
    return {"motif": f"historique trop court : {len(lignes)} séance{s} depuis le "
                     f"{'/'.join(reversed(min(b['d'] for b in lignes)[:10].split('-')))}, il en faut {FENETRE}",
            "seances_echangees": sum(1 for b in lignes if (b.get("v") or 0) > 0)}


def _mediane(valeurs: list) -> float:
    v = sorted(valeurs)
    m = len(v)
    return v[m // 2] if m % 2 else (v[m // 2 - 1] + v[m // 2]) / 2


def assez_liquide(montants: list) -> bool:
    """Liquidité avec bande : l'état du titre, rejoué depuis le début de sa série.

    `montants` : DH échangés à chaque séance échangée, dans l'ordre. Lisible à partir
    de SEUIL_LISIBLE_DH, non lisible sous SEUIL_NON_LISIBLE_DH, état conservé entre
    les deux ; le premier état se juge à SEUIL_DH. Rien n'est mémorisé entre deux
    passages : la même série donne toujours la même réponse.
    """
    etat = None
    for i in range(min(FENETRE, len(montants)), len(montants) + 1):
        med = _mediane(montants[max(0, i - FENETRE):i])
        if etat is None:
            etat = med >= SEUIL_DH
        elif med >= SEUIL_LISIBLE_DH:
            etat = True
        elif med < SEUIL_NON_LISIBLE_DH:
            etat = False
    return bool(etat)


def technique_non_fiable(bougies) -> dict | None:
    """Motif si le pilier technique doit être neutralisé, sinon None.

    `bougies` : DataFrame ou liste de dicts {d, o, h, l, c, v}, dans l'ordre
    chronologique, arrêtée à la date de calcul.
    """
    if bougies is None:
        return {"motif": "aucune chandelle", "seances_echangees": 0}
    lignes = bougies.to_dict("records") if hasattr(bougies, "to_dict") else list(bougies)
    toutes = [b for b in lignes if (b.get("v") or 0) > 0]
    ech = toutes[-FENETRE:]
    if not ech:
        return {"motif": "aucune séance échangée", "seances_echangees": 0}
    plates = sum(1 for b in ech if b.get("o") == b.get("h") == b.get("l") == b.get("c"))
    montants = [float(b["c"]) * float(b["v"]) for b in toutes]
    median = _mediane(montants[-FENETRE:])
    motifs, arrondi = [], round(median)
    if not assez_liquide(montants):
        # Un montant sous une borne ne se publie pas arrondi à cette borne.
        borne = next((s for s in (SEUIL_NON_LISIBLE_DH, SEUIL_DH) if median < s), SEUIL_LISIBLE_DH)
        arrondi = min(arrondi, borne - 1)
        motifs.append("peu liquide")
    if plates * 2 > len(ech):
        motifs.append("coté au fixing")
    if not motifs:
        return None
    return {"motif": " et ".join(motifs), "montant_median_dh": arrondi,
            "seances_plates": plates, "seances_echangees": len(ech)}


FENETRE_ECHANGES = 60


def echanges_recents(bougies, calendrier, fenetre: int = FENETRE_ECHANGES) -> dict | None:
    """Sur combien des dernières séances du MARCHÉ ce titre s'est-il échangé ?

    29/12/2026 : `seances_echangees` ci-dessus vaut 20 sur presque tous les titres
    neutralisés (il compte 20 séances échangées, où qu'elles soient) ; il ne dit pas
    qu'Auto Nejma s'est échangée 3 fois en 60 séances. `calendrier` : les séances du
    marché, triées (`pipeline.risque.calendrier_seances`). Un titre coté depuis peu
    se compte depuis sa première bougie. None si le titre n'a aucune bougie."""
    lignes = [b for b in bougies or [] if b.get("d")]
    if not lignes:
        return None
    echangees = {str(b["d"])[:10] for b in lignes if (b.get("v") or 0) > 0}
    premiere = min(str(b["d"])[:10] for b in lignes)
    seances = [d for d in list(calendrier)[-fenetre:] if d >= premiere]
    return {"n": sum(d in echangees for d in seances), "sur": len(seances),
            "dernier": max(echangees, default=None)}
