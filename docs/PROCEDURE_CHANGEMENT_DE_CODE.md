# Procédure — changement de code à la cote

> Lot 1c du plan du 19/12/2026 (stabilité du run). S'applique à toute
> introduction, conversion (fusion-absorption, LBV → LBG), radiation,
> suspension ou reprise, et à tout split.

## Pourquoi

Deux des onze arrêts du moteur entre le 04/11 et le 18/12 sont des changements
de code, et ce sont les deux plus longs (docs/POST_MORTEMS_MOTEUR_2026-11_2026-12.md) :

| jour | événement | refus | terminal figé |
|---|---|---|---|
| 16-17/11 | introduction de JET ENERGY (NRJ) | 12 | 16 h, clôture publiée à 07h50 J+1 |
| 15/12 | bascule Label'Vie (LBV) → Label Vie Groupe (LBG) | 15 | 27 h |

Le 15/12, le registre était juste et le moteur avait été rejoué au 15/12 dès
le 08/12. Ce qui n'avait jamais été joué, c'est la **garde** (la suite de
tests entière) sur le fichier que le moteur produirait ce jour-là : six tests
relisaient l'univers d'avant.

## Le registre

Chaque fait reste dans **son** registre de `bvc_config.py`, inscrit sur pièce
(R11), et rien d'autre ne change :

| fait | registre |
|---|---|
| introduction (prix, nombre d'actions) | `INTRODUCTIONS` |
| conversion (ancienne valeur radiée, nouvelle admise, parité) | `CONVERSIONS` (+ `INTRODUCTIONS` pour la nouvelle) |
| radiation | `VALEURS_RADIEES` |
| suspension, reprise | `SUSPENSIONS` |
| split | `SPLITS` |
| nouvel ISIN | `ISIN_MAP` — ajout seulement (R2, accord du 26/11) |

La **lecture unique** est `bvc_config.evenements_cote(depuis, jusqu_au)` : tous
les événements datés des cinq registres, dans l'ordre chronologique. C'est elle
que la répétition consulte.

## La procédure

1. **Dès que l'événement est public** (avis de la Bourse, note d'opération
   visée par l'AMMC), une PR de registre l'inscrit avec sa pièce.
   Pour une introduction, le prix et le nombre d'actions viennent de l'avis et
   de la note d'opération, jamais d'un cours observé.
2. **Dans cette même PR**, lancer la répétition du jour J :

   ```
   python3 tools/repetition_evenement.py AAAA-MM-JJ
   ```

   Elle copie le dépôt, le ramène à la veille de J, fait tourner le moteur
   hors réseau avec l'univers de J et l'horloge fixée à J 18h05 (heure de
   Casablanca), puis lance la garde de publication sur le résultat. Elle rend
   la liste des tests qui refuseraient. Comptez une dizaine de minutes.
3. **Corriger dans la PR tout test qui refuserait**, jusqu'à « la garde
   passerait ». Un test qui relit l'univers doit le lire dans `bvc_config`
   (`TICKERS_ALL`, `univers_au`, `VALEURS_RADIEES`), jamais dans une liste
   écrite en dur.
4. **La veille de J**, relancer la répétition sur `main` : d'autres PR ont pu
   être fusionnées entre-temps.
5. **Le jour J**, après le premier passage du moteur : relever le code du
   titre dans la charge utile de CDG (et d'IDBourse), puis vérifier la
   variation sur le prix d'introduction et le plafond de ±20 %.
6. Écrire le résultat de la répétition dans la description de la PR (sortie
   JSON de l'outil).

## Ce qui a été mesuré (19/12/2026)

Rejeu du 15/12 sur l'état du dépôt de ce matin-là (commit `daf54e75e`, avant
#412), le même que celui des quinze passages refusés :

| | répétition | passage réel refusé de 16h55 (run 4996) |
|---|---|---|
| verdict | refuserait | refusé |
| tests en échec | 6 | 6 |
| écart entre les deux listes | aucun | — |

Les six : `test_univers` ×2, `test_indicateurs_trimestriels[T3-2026/LBV]`,
`test_previsions_emetteurs`, `test_conversion_lbv_lbg` (R11),
`test_bascule_lbg_run_complet` (source muette).

Contre-épreuve sur l'état corrigé (commit `adece2901`, #412) : **passerait**,
aucun échec — comme le passage réel de 22h08 qui a publié.

⚠️ Le passage de 09h55 (run 4985, même commit) avait une autre liste (neuf
tests, dont `test_r1_univers_complet`) : en séance, tous les titres n'ont pas
encore coté. La répétition joue le **soir** de J, c'est la publication qui
compte ; elle ne dit rien des passages de séance.

Trois réglages ont été nécessaires pour arriver à zéro faux refus, chacun
établi sur sa cause :

- **horloge** : le moteur lit `datetime.now()` (semaine close du Score BVC,
  bougie du jour). Rejouée le 19, la semaine du 15 était close et LBG sortait
  « PARTIEL » au lieu de « NON_CALCULABLE ». Rejouée la veille, aucune bougie
  ne se serait écrite (séance postérieure à aujourd'hui) ;
- **sources** : les chandelles ne s'écrivent que depuis CDG ou BMCE, et
  l'état du marché vient de l'indice CDG. La répétition imite donc les
  réponses de CDG (cotations et MASI), pas seulement IDBourse ;
- **copie** : un index git (plusieurs tests lisent `git ls-files`), le
  dossier `.claude` inclus, et des titres non cotés (ceux sans échange la
  veille), comme sur tout marché réel.

## Ce que la répétition ne couvre pas

- Le comportement réel des sources le jour J : code servi, champs vides,
  retard. La répétition sert les cours à partir du `data.json` de la copie.
- Un titre absent de tout registre (NRJ le 16/11) : rien à répéter. La parade
  est l'étape 1, avec l'inscription dès l'avis de la Bourse
  (agent `collecteur-publications`).
- Les cours sont simulés (+0,5 % sur la veille, prix d'introduction +1 %) :
  un contrôle qui dépend d'un mouvement de marché particulier (plafond de
  ±10 %, séance fantôme) n'est pas éprouvé.
- `pd.Timestamp.now()` et le module `time` gardent l'horloge réelle : pandas
  doit être chargé avant le remplacement de `datetime`, sinon l'interpréteur
  plante. Seul usage relevé dans le moteur : la fenêtre de 52 semaines du
  cache (`recalculer_cache.extremes_glissants`) — un écart de quelques jours
  sur une fenêtre d'un an.
- Les passages de séance (voir plus haut).
- La quarantaine par titre (lot 1b-2, `pipeline/quarantaine_titres.py`) :
  la répétition rejoue le PREMIER passage de la garde. Un refus qui ne nomme
  qu'au plus 3 titres serait, le jour J, mis en quarantaine plutôt que
  bloquant — mais le titre partirait au cours de la veille, avec une alerte.
  Le but reste zéro refus à la répétition.
