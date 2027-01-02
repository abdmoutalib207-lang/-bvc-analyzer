# En cours

## ⚠️ EN ATTENTE — ne pas oublier

**Demande à GitHub Support** : purger `refs/pull/8/head` et
`refs/pull/9/head`, qui exposent encore 2 013 personnes et 588 numéros de
téléphone (catégorie « Removing sensitive data »). Tout le reste est
nettoyé. Détail : `.claude/memory/INCIDENT_VIE_PRIVEE.md`.

⚠️ **Ne pas rouvrir de pull request depuis une branche portant l'ancien
historique** — cela recréerait une référence exposée.

# En cours — à lire au démarrage de chaque session

## ▶ REPRISE — état au 31/12/2026, 2 h (à lire en premier)

**Indicateurs techniques : les six lots en ligne** (#512 à #520, #523, #525), relais de la page officielle de la Bourse (#522),
contrôle du soir sans fausse alerte (#524, fusionnée le 31/12).

**Lot 6, lecture des fiches : en ligne** (#525, fusionnée le 31/12 après revérification). Moteur non relancé, à la demande
d'Abd Moutalib : « Si c'est pas obligé ne le fais pas tout de suite ». Le passage habituel de 8h45 suffit.

**À vérifier**
1. Premier passage du moteur avec le nouveau code (vers 8h45 le 31/12) : garde franchie, 83 titres, Immorente, Salafin
   et Stokvis lisibles.
2. Contrôle du soir du 31/12, sur GitHub : aucune fausse alerte.
3. Lot 6 sur un vrai téléphone, et « Mouvements » dans le briefing suivant.

**À décider par Abd Moutalib**
- PR #521 (bulletin du 29/12), verte.
- Détail du Score BVC : « MACD au-dessus du signal » s'affiche aussi sur un titre non lisible (`pipeline/score_bvc.py`).
- MACD de CMT : trace du cours d'avant l'OPA (84,7 publié contre 65,8 en repartant de la reprise, au 29/12) (R8).
- Volumes écartés de 2023 dans la mesure du Score BVC : 9 641 → 9 377 observations, base 32,56 → 32,61 % (R8).
- Lettre à la Bourse de Casablanca (accès aux cours) : « lorsque notre moteur sera stable ».

**Sept titres (CMT, Sanlam, Stokvis, Laprophan, Eqdom, Unimer, Auto Nejma), revus le 02/01/2027** : PR #542, en attente
d'accord. Aucun compte plus récent que le 30/06/2026 déposé pour CMT, Sanlam, Stokvis et Laprophan ; les 11 dividendes
manquants sont relevés sur pièce ; nombre d'actions d'Auto Nejma déjà à 1 023 264 partout. PER et P/B de Sanlam, PER et
P/B de Stokvis, P/B de Laprophan et PER annuel d'Unimer restent vides, motif écrit à l'écran.

**Reste ensuite** : Ennakl (états en dinars tunisiens), après le lundi 04/01.

**À surveiller** : Cartier Saada, comptes au 30/09/2026 sans conclusion des commissaires (relire tout dépôt rectificatif) et réduction de capital (AGM du 09/01/2027, communiqué d'après assemblée, R11) ; Eqdom,
AGO du 29/01/2027 ; avis de la Bourse à reprendre à AV-2026-156 ; Bank Al-Maghrib, conseil du 23/03/2027.

**Règles de travail rappelées** : aucune fusion sans son accord, PR par PR ; ni fusion ni passage du moteur entre 15h30 et
16h00 ; un chiffre financier vient d'un document officiel de l'émetteur, sinon la case reste vide avec son motif ;
contre-lecture avant toute PR d'états financiers ; Score BVC inchangé sans mesure ni accord ; réponses courtes et simples.

## ▶ 26/12/2026 — Réparations d'après l'audit indépendant (une PR par lot)

Rapport lu en entier ; il n'est pas à relire, chaque anomalie est ci-dessous.

| Anomalie du rapport | PR | État | Test d'acceptation |
|---|---|---|---|
| M1 score en retard d'une semaine, anciens cours à l'accueil | #484, #485 | fait | vendredi 22 h : semaine = ce vendredi |
| M2 dettes sans date dans les alertes | #487 | fait | `test_dette_recente.py` |
| M3, Mi5 actualités mal rattachées, caractères codés | #486 | fait | `test_rattachement_actualites.py` |
| Mo2 MASI et ratios recoupés | #488 | fait | `test_recoupements.py` |
| Mo2 83 clôtures contre la Bourse chaque soir | #499 | fait : bulletin de la cote lu par le contrôle du soir ; rejoué sur 135 séances, aucune clôture fausse ; essayé sur GitHub le 27/12 (24 et 25/12 : 0 écart) ; depuis le 28/12, alerte dès la première clôture fausse, MASI et montants compris | `test_controle_clotures.py` |
| Mo3 versions figées | #487, #488, #490 | fait | `test_complements_audit_2612.py` |
| Mo4 liens par titre, adresse changée à la main | #485, #490 | fait | idem |
| Mo5 5/5 sans PER ni P/B (STK, NRJ, LPH) | #490, #494 | fait : PER de NRJ (38,0) et LPH (52,4) calculés ; STK sans PER : la réserve des commissaires (42,7 MDH) dépasse son bénéfice 2025 (26,2) ; P/B vides, motifs écrits | 5/5 exige un PER ou un P/B |
| Mo6 réserves périmées (BCP, Bank of Africa) | #489 | fait | `test_reserves_perimees_2612.py` |
| Mo7, Mo8 peu échangé, séance manquante | #487 | fait | `test_ecran_lot4_2612.py` |
| Mi3 cours qui bouge sans volume | #490, #492 | 26 cas sur 36 = dividendes détachés, contrôle corrigé ; Zellidja : 40 séances corrigées et 3 ajoutées sur relevé de l'opérateur, #497, en ligne | `test_historique_zellidja.py` |
| Mi4 période du graphique MASI | #490 | fait | `test_complements_audit_2612.py` |
| Mi9 libellé d'assureur | #485 | fait | — |
| Mi12 parenthèses du coût du risque | #490 | fait | `test_recoupements.py` |
| Mi2 période réelle de la MA20, Mi6 réserve sur le PER d'IAM, Mi7 textes de 11 px au moins, Mi8 bloc MASI replié hors accueil | #491 | fait | `test_lisibilite_2612.py` |
| Mi10 erreurs avalées | #492 | fait pour `except Exception` + `pass`/`continue` (29 cas) | `test_erreurs_visibles.py` |
| Mi11 module temps réel | — | laissé en place, coupé (décision du 11/10/2026) ; README et source : faits | — |
| Mo1 stabilité du score | #496 | **tranché le 26/12 par Abd Moutalib : formule actuelle gardée** ; étude `docs/ETUDE_STABILITE_SCORE_2612.md` | sans objet |
| Mi1 PER et rang au capital actuel, prévisions de juillet | #493 | fait, en ligne | `test_per_capital_actuel.py`, `test_audit_arithmetique.py` |
| Mi1 ROE d'Ennakl dans le score | #495 | fait, en ligne (20,6 → 32,5 ; seul titre changé) | `test_ratios_devise_enk.py` |
| C1 `refs/pull/8` et `/9` | — | GitHub Support, Abd Moutalib seul | — |

⚠️ Toute garde BLOQUANTE se rejoue sur l'historique de data.json avant d'être
proposée, passage suivant un refus compris (le recoupement du MASI aurait
enfermé le moteur : 26 refus à tort sur 462).

Règles : ratio à dates égales seulement, jamais de ratio croisé ; prévisions
IDBourse, ROE d'Ennakl et PER : effet mesuré, puis décision d'Abd Moutalib.

## ✅ TRANCHÉ LE 26/11/2026 (accord d'Abd Moutalib) — nouvelles cotations au référentiel ISIN

« Feu vert, et aussi pour toute cotation future » : une PR de registre peut
AJOUTER à `ISIN_MAP` l'entrée d'un titre nouvellement coté (ISIN relevé sur la
note d'opération visée par l'AMMC, clé de contrôle vérifiée), sur le modèle
NRJ (#358) / LPH (Laprophan, introduite le 25/11, branche `registre/laprophan`).
Jamais pour modifier ou supprimer une entrée existante (R2 inchangée).
Consigne écrite dans `.claude/agents/collecteur-publications.md`.

## Bilan de la mission du 26/12

- **Leçons** : `ERRORS.md`, familles 43 et 44 ; une garde bloquante se rejoue
  d'abord sur l'historique ; changer un calcul oblige à l'apprendre au contrôle
  avant publication, sinon il met les titres de côté.
- **Garde-fous ajoutés** : ceux de la colonne « Test d'acceptation » ci-dessus.
- **Automatisé** : `docs/AUTOMATISATION.md` (MASI, ratios, dates des dettes,
  rattachement des actualités, erreurs visibles, PER au capital actuel).
- **Encore manuel** : le relevé des nouveaux comptes, préparé puis contre-lu.

## Encore ouvert

- **Volumes corrigés au bulletin de la cote (#500, à montrer avant fusion)** : 34 volumes
  recopiés (22 au 28/09, 12 titres non échangés), 24 petits écarts (30/10, 02/11, 02/12,
  14/12), 2 extrêmes du 16/09. Promopharm 77,5 → 69,5 ; Agma 29,41 → non calculable.
  Fréquence « cassure »
  7,19 → 7,07 % (erratum publié). 19 ouvertures du 16/12 : lot suivant (PR de suite, aucun effet sur les scores).
- **Managem, avant la division du 27/07/2026 : montant échangé sous-estimé d'environ 10 fois**
  (constaté le 27/12, non traité). Cours divisés par 10, quantités laissées telles quelles :
  le 10/06/2026, 6 801 × 1 480 = 10,07 MDH chez nous, 103,41 MDH au bulletin. Score actuel non
  concerné (20 dernières séances) ; fréquences et backtests à mesurer avant toute correction (R8).
  La quantité médiane de la fiche (bloc risque) est convertie depuis le 28/12 : 11 895,5 → 13 687.
- Bulletins de la cote introuvables en ligne : 30/06, 01, 02, 03/07 et 05/10/2026.
- Séries courtes, mesurées le 26/12 : T2S (101 séances), ZLD (123), NRJ, LPH,
  LBG, WTC (introductions récentes) ; DLM et DIS sans bougie.
- Comptes en attente : Cartier Saada, semestre clos le 30/09/2026 (avertissement du 16/12) ;
  CMGP, comptes complets du S1 2026 désormais à l'AMMC (`CMGP_S1_26.pdf`, constaté le 28/12) ;
  dividendes manquants (EQD 2021 à 2024, CMT, UNI).
- ROE 12 mois : chiffres relevés mais ratio jamais tiré pour 22 sociétés, et ROE 2025 pour Med
  Paper (constaté le 28/12). Le ROE 2025 entre dans le Score BVC : à mesurer d'abord (R8).
- Cartier Saada : assemblée du 09/01/2027 (réduction de capital), à constater
  sur pièce (R11). Fêtes mobiles 2027 : dates officielles à confirmer.
- **La clé GitHub de cron-job.org expire le 25/12/2027** (tâche « BVC séance »,
  un lancement par heure à la minute 55). Rappel programmé le 06/12/2027. Marche à
  suivre : ERRORS, famille 50.

Tout l'historique d'avant le 26/12/2026 :
`archive/memoire/EN_COURS_jusqu_au_2026-12-26.md`.
