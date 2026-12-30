# Qui lit les volumes de 2023 ? (29/12/2026, lot 3)

Volumes écartés : 30 séries (29 titres de la cote, plus l'ancienne LBV), 2 270 séances, dont 525 au cours
recopié. Liste : `VOLUMES_ECARTES_PAR_TITRE_2026-12-29.csv`. Critère : `pipeline/volumes_lisibles.py`.
« Mesuré » : calcul avec les volumes tels quels, puis avec les volumes écartés mis à zéro.

| Lecteur | Effet mesuré | État |
|---|---|---|
| Graphique, barres et survol | 2 195 barres fausses en 3A et TOUT, 0 après | corrigé |
| OBV | cumul remplacé par une variation sur 20 séances | corrigé |
| Fréquences publiées (seuil de liquidité commun) | cassure 52,9 → 54,0 % ; surachat 49,6 → 50,7 % ; repli en tendance 44,0 → 43,8 % ; hors tendance inchangé | corrigé, errata publiés |
| Score BVC affiché | 0 titre sur 83 (il lit les 20 dernières séances) | rien à faire |
| Mesure passée du Score BVC (backtest hebdomadaire) | 9 641 → 9 377 observations, taux de base 32,56 → 32,61 % ; aucune tranche ne devient distincte. Par titre : `VOLUMES_OBV_AVANT_APRES_2026-12-29.csv` | **non modifié (R8)**, à décider |
| Seuil « technique lisible » (125 947 DH) | recalculé sans ces volumes : 113 204 DH ; trois titres sont entre les deux (IMI, SLM, STK) | décidé le 29/12 : 100 000 DH par convention, PR #517 |
| Figures publiées | aucune figure, ligne ni gap ne change ; seul le nombre de séances retenues change, et NEJ passerait « historique insuffisant » (149 → 74 séances échangées) | non modifié : `serie_propre.py` est partagé avec le backtest du score |
| Supports et résistances en 3A et TOUT | une séance au cours recopié y compte comme échangée ; nombre de niveaux touchés non mesuré | proposé pour le lot 4 |
| Risque (120 et 250 séances), séances échangées sur 60, briefings, radar | fenêtres récentes, postérieures à 2023 | rien à faire |
| Scripts d'étude (`backtest_reproductible`, `mesure_neutralisation_tech`, `mesure_score_tech`, `score_v2`, `calibrage_gaps`) | non mesuré ; leurs artefacts sont datés et ne sont pas recalculés | non modifié |

Mesure passée du Score BVC : 264 observations de moins. Écarter ces volumes retire aussi 16 semaines du
calendrier du marché (juin à septembre 2023, trop peu de titres échangés) : TGCC, dont les volumes sont bons,
en perd donc 16. Sur les 28 autres titres touchés, 32 notes passées changent, au plus tard le 26/04/2024.

Constaté au passage, non traité : les barres d'avant une division du nominal (Managem 07/2026, HPS 10/2023) ne
sont pas converties en actions d'aujourd'hui sur le graphique ; l'OBV, lui, l'est.
