# Post-mortems du moteur — 04/11 au 18/12/2026

> Lot 1 du plan de travail du 19/12/2026 (stabilité du run). Rédigé le 19/12.
> Chaque chiffre vient de l'API GitHub Actions (passages d'`update_bvc`, leurs
> étapes et leurs journaux) ou de l'historique git de `main` (commits `data:`).
> Commande de mesure : `python3 pipeline/passages_moteur.py 2026-11-05`.

## La mesure, sur les 30 dernières séances (05/11 → 18/12)

| | valeur |
|---|---|
| passages terminés d'`update_bvc` | **598** |
| passages qui n'ont pas publié | **53** (52 refus de la garde, 1 échec du push) |
| jours touchés | **12** |
| clôtures publiées à temps (avant 8h00 J+1) | **30 / 30** |
| clôture la plus tardive | 16/11, publiée le 17/11 à **07h50** — dix minutes avant l'échéance |

Le compteur publié (« 49 jours consécutifs à temps ») est exact. Il ne
mesure pas la même chose que le plan : la clôture est presque toujours partie
à 15h56, mais **le terminal est resté figé des heures en séance** douze jours
sur trente. Ce lot ajoute ce second chiffre à `etat_service.json`.

⚠️ Le plan cite six arrêts (#385, #391, #392, #393, #412, #416). La mesure en
trouve **onze**. Le 29/11 n'en est pas un : #393 est la réponse de structure à
celui du 27/11, sans passage refusé ce jour-là.

## Les incidents

Durée : du premier passage refusé à la publication suivante. Heures de
Casablanca (UTC+0 depuis le 20/09).

| jour | refus | durée | contrôle fautif | cause | titres | correctif |
|---|---|---|---|---|---|---|
| 03-04/11 | ≥1 | 03/11 soir → 04/11 10h21 | `test_declencheur_worker` | le rapporteur par défaut des tests Node a changé sur les machines de GitHub (#324 impose TAP) | aucun | #324 |
| 06/11 (férié) | 4 | 16h55 → 20h43 | recoupement relevé / volume CDG | IDBourse a daté du 06 la clôture du 05 : une date fictive a gagné l'arbitrage | 64 titres mal datés | #327 |
| 09/11 matin | 1 | 09h55 → 10h48 | `test_controles_echelle` (STK) | test à valeur figée : la hausse simulée ne dépassait plus l'ancien plafond | STK | #331 |
| 09/11 soir | 4 | 18h55 → 10/11 01h27 | `test_la_phrase_d_un_gap_ouvert` | test à valeur figée : « ouvert depuis 0 séance » le jour même du gap | un titre (gap du 09/11) | #333 |
| 13/11 | 1 | 17h35 → 18h59 | relevé / volume CDG ; `test_titre_non_cote…` | relevé non recoupé ; cause non établie | aucun | — (levé seul) |
| **16-17/11** | 12 | **15h55 → 17/11 07h55** | briefing / volume de l'indice | introduction de JET ENERGY (NRJ), comptée par CDG, absente de nos 80 fiches ; puis verrou : séance échue gelée sur le relevé de 14h56 | NRJ ; 37 titres gelés sur le relevé de 14h56 | #357 |
| 25/11 (#385) | 1 | 09h55 → 10h38 | `test_le_releve_publie_se_recoupe_reellement` | CDG en HTTP 429 : relevé resté au 24/11, 47 cours déjà au 25/11 | aucun (cours justes) | #385 |
| 27/11 matin (#391) | 1 | 09h55 → 10h26 | `test_score_rupture_couverture` | test à valeur figée : 50e séance de CMT depuis sa reprise | CMT (et ADH, arrondi) | #391 |
| 27/11 midi (#392) | 2 | 12h55 → 14h47 | `test_classement_des_depots_reels` | dépôt AMMC du jour (Cartier Saada, exercice à cheval) | CAR (registre des dépôts) | #392, #393 |
| 09/12 | 1 | 09h55 → 11h00 | `test_masi1_pas_massivement_perime` | 6 MASI 1 encore à la veille à 09h55, BMCE injoignable (DNS) ; part de chacun non établie | 6 MASI 1 | — (levé seul) |
| **11/12** | 6 | **12h55 → 19h46** | `test_serie_et_cache` (LPH) | BMCE lue avant l'ouverture, datée du jour : 27 fausses bougies « du 11/12 » | 27 titres | #409, #410, #411 |
| **15/12** (#412) | 15 | **07h26 → 22h14** | six tests d'univers | bascule LBV → LBG : les tests relisaient l'univers d'avant | LBV / LBG | #412 |
| 16/12 (#416) | 4 | 09h55 → 13h34 | briefing / volume de l'indice | CDG sert une `DateCotation` de la veille avec les chiffres du jour | aucun (cours justes) | #416 |
| 18/12 | 1 | sans effet | push | « Connection reset by peer » à 20h00 ; clôture déjà publiée à 15h56 | aucun | — |

## Trois familles

**1. La synthèse de marché ne recoupe pas les fiches — 5 jours sur 12**
(06/11, 13/11, 16/11, 25/11, 16/12). Le relevé de séance (volume, transactions, briefing) et les
cours viennent de deux appels distincts. Quand l'un est en retard, en avance
ou mal daté, la garde refuse **tout**, alors que **les cours étaient justes à
chaque fois**. C'est la famille la plus coûteuse, et celle où bloquer protège
le moins : l'élément douteux est une synthèse, pas un prix.

**2. Un test écrit avec une valeur ou un univers figés — 4 jours**
(04/11, 09/11 ×2, 27/11 matin, 15/12). Le test est juste le jour où il est
écrit et faux le jour où le monde avance : 50e séance de CMT, gap du jour,
nouveau titre. La donnée publiée n'est pas en cause. Parade déjà consignée
(`ERRORS.md`, famille 34) ; le 15/12 montre qu'elle ne suffit pas quand le
changement est un changement de code (lot 1c).

**3. Une vraie erreur de donnée — 2 jours** (11/12, 09/12). Le 11/12, la garde
a eu raison de refuser… mais **trois heures trop tard** : les passages de
10h00, 11h00 et 12h00 avaient publié les 27 fausses bougies sans rien voir,
et ce sont les passages suivants, à partir de 12h55, qui ont été refusés. Bloquer tout le marché n'a protégé personne ; isoler les 27 titres
l'aurait fait.

## Ce que chaque incident serait devenu avec la quarantaine (lot 1b, à décider)

Principe demandé : un contrôle qui échoue sur UN titre ou UN registre met ce
titre en quarantaine (marquée à l'écran) et laisse publier le reste ; seule une
anomalie de marché, tirée d'une liste courte et écrite, bloque.

| incident | sous ce principe |
|---|---|
| 06/11, 13/11, 25/11, 16/12 | relevé de séance mis en quarantaine (« synthèse non recoupée »), cours publiés |
| 16-17/11 (NRJ) | NRJ hors registre signalée ; relevé en quarantaine ; cours publiés |
| 09/11, 27/11 matin | STK, ADH, CMT en quarantaine ; le reste publié |
| 27/11 midi | déjà réglé par #393 (registre extérieur) |
| 09/12 | **bloque encore** : 6 MASI 1 périmés relève de la liste de marché |
| 11/12 | LPH en quarantaine ; les 26 autres fausses bougies passaient la garde, elles passeraient encore — c'est la limite |
| 15/12 | changement de code : relève du registre unique et de sa procédure (lot 1c), pas de la quarantaine |
| 04/11 | outillage (test Node) : bloque encore ; c'est un test de code, pas de donnée |

⚠️ Ce tableau est un raisonnement, pas une mesure : les fichiers refusés n'ont
pas été conservés, aucun ne peut être rejoué. C'est corrigé dans ce lot (le
fichier refusé est désormais joint au passage, 30 jours).

## Ce que ce lot change (PR 1a)

- `pipeline/passages_moteur.py` : lit les passages dans l'API GitHub et classe
  chaque passage non publié (`refus_garde`, `coupure`, `echec_publication`,
  `echec_moteur`). Un passage coupé APRÈS avoir publié n'est pas un blocage
  (les neuf « annulés » du 08/12 avaient tous publié).
- `etat_service.json` gagne un bloc `blocages` (par jour, et sur les 30
  dernières séances) et, pour chaque séance, `passages_bloques`. L'API muette
  ne bloque rien : l'état part avec ce qu'il savait déjà.
- `update_bvc.yml` : le fichier refusé par la garde est joint au passage
  (`refus-garde-<n>`), sans rien publier.
