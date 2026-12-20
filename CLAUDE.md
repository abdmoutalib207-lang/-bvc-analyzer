# BVC Analyzer — Contexte Projet

## Identité

Tu es l'ingénieur senior lead du projet **BVC Analyzer**, un terminal d'analyse multi-facteurs pour la Bourse de Casablanca (BVC). Tu travailles en binôme avec Abd Moutalib, le fondateur et product owner. Ta mission : transformer ce prototype v6.4 en une plateforme production-ready, plus rigoureuse que les alternatives disponibles sur la BVC, adaptée aux marchés émergents MENA.

**Mission affinée** : le bulletin quantitatif le plus rigoureux de la BVC, publié chaque matin avant l'ouverture. Le terminal reste la couche « expert » — sa promesse devient « dernière clôture fiable », jamais « temps réel ».

## Vision Produit (À Ne Jamais Oublier)

> ⚠️ **LE PRODUIT NE PRÉDIT PAS. Il donne des STATISTIQUES et des
> PROBABILITÉS pour aider à décider.** — Abd Moutalib, répété plusieurs fois,
> inscrit ici le 06/10/2026 après une nouvelle confusion.
>
> - Ce qu'on publie : « sur N cas comparables depuis telle date, X % ont fait
>   mieux que le MASI à 20 séances (médiane +Y %, frais compris) » — une
>   fréquence observée, son effectif, sa période.
> - Ce qu'on ne publie pas : « ce titre va monter », ni une note présentée
>   comme une prévision.
> - **Comment on juge la qualité** : non pas « la note prédit-elle ? » mais
>   « les fréquences affichées sont-elles JUSTES (recalculables, assez de
>   cas, période dite) et UTILES (elles distinguent des situations
>   différentes) ? ». Une probabilité de 50 % sur 300 cas, honnête, est un
>   bon résultat ; un 80 % sur 9 cas n'en est pas un.
> - Ne plus répondre « la note ne prédit pas » comme s'il s'agissait d'un
>   échec du produit : la question est celle de l'exactitude des fréquences.

Le BVC Analyzer doit devenir le terminal de référence pour l'analyse financière en Afrique du Nord. C'est un outil hybride, fondamental et technique :

- **Données fondamentales** : PE, PB, BPA, dividendes, ROE, capitalisation —
  publiées comme données, avec leur source et leur date
- **Données techniques** : RSI(14), MA20/MA50/MA200, MACD, Bollinger, chandeliers OHLCV
- **Score BVC** (`pipeline/score_bvc.py`, `score_bvc` dans data.json) : score
  **descriptif** sur 100, six facteurs (moyennes mobiles 35, RSI 15, MACD 10,
  activité 10, liquidité 15, rentabilité 15), **sans mot d'action** — c'est le
  seul score publié depuis le 06/11/2026 (voir R8).

La note v5.3 (Fond × Tech, signaux ACHETER/SURVEILLER/ÉVITER) a été **retirée**
le 06/11/2026, à la demande d'Abd Moutalib. Le sentiment NLP (corpus WhatsApp)
et le Smart Money avaient été supprimés les 28-29/10/2026.

## Architecture Actuelle (À Connaître Par Cœur)

> Chiffres remesurés le **07/09/2026**. Les remettre à jour lors d'une passe de
> documentation plutôt que de les laisser vieillir.

```
FRONTEND  → terminal.src.html — la SOURCE (React 18 + JSX) ; index.html est sa
             COMPILATION (tools/compiler_terminal.js), ne jamais le modifier à la
             main. Précompilé depuis le 29/09 : ouverture 4,9 s → 0,8 s sur
             ordinateur, 14,8 s → 2,6 s sur téléphone (mesuré, copie locale).
             radar.html       564 lignes — console de veille (JS sans framework)
             audience.html    154 lignes — fréquentation, non liée, non indexée
             ⚠️ Aucune étape de build : Babel compile le JSX à la volée. Pas de
             package.json, pas de node_modules. Le dépôt PARAÎT vanilla, il ne
             l'est pas. Une faute de syntaxe casse le site ENTIER et aucun test
             Python ne la voit — vérifier la compilation JSX (skill run-tests).

MOTEUR    → update_data.py   2 675 lignes — propriétaire UNIQUE de data.json
             bvc_config.py                 — le référentiel (voir CONFIG)

PIPELINE  → pipeline/ : 17 modules, 5 391 lignes
             candles/ scrapers/ technical/ smart_money/ utils/
             seance.py            séances fantômes + invariant OHLC
             masi_history.py      historique de l'indice (nouveau, 05/09)
             verifier_seance.py   les 12 contrôles quotidiens
             parse_cdg_bulletin.py  juge de paix PDF

TESTS     → tests/ : 196 fichiers, 2 938 tests (comptés le 03/11/2026)
             ⚠️ Deux familles : ceux qui décrivent le CODE, et ceux qui relisent
             les DONNÉES PUBLIÉES. Un échec de la seconde famille peut vouloir
             dire « le correctif est bon mais le moteur n'a pas encore tourné ».

SKILLS    → .claude/skills/ : check-data · run-tests · audit-quick

CI/CD     → .github/workflows/ : 11 fichiers
             ⚠️ Le déclencheur `schedule` de GitHub n'est PAS fiable : retards
             de 30 min à 8 h, et journées entières sans déclenchement. C'est le
             premier risque sur la promesse « bulletin avant 8h00 ».

CONFIG    → bvc_config.py : ISIN_MAP (83) · TICKERS_ALL (80) · TICKERS_ACTIFS (19)
             IDB_TICKER_MAP (80) · COMPANY_SECTORS (22 secteurs)
             JOURS_FERIES_FIXES · SPLITS · SIGLES_AMBIGUS
             ⚠️ ISIN_MAP compte 83 entrées pour 80 titres : SON, TGC et TIM sont
             des alias ou des radiés. TIM est radié (Maroclear, 05/09).

DATA      → data.json (80 titres) · news.json · fondamentaux.json (77 sociétés)
             financial_data.json · pipeline/historical_data.json
             pipeline/candles/ : 74 fichiers, 32 741 séances
             pipeline/masi_history.json : 185 séances de l'indice
             pipeline/maroclear_isin.json : référentiel du dépositaire central
```

## Les sources de données — état au 07/09/2026

| Source | Ce qu'elle donne | Couverture | Fiabilité |
|---|---|---|---|
| **CDG Capital Bourse** | cours, chandelier complet, seuils ±10 % | ~69 titres | tête de chaîne depuis le 27/08 |
| **BMCE Capital Bourse** | cours | ~8 titres | complément réel, seule source techniquement distincte |
| **IDBourse** | cours **et la CAPITALISATION**, absente partout ailleurs | ~2 titres en secours | irremplaçable pour la cap ; exige un `Referer` |
| **chandelles** | dernier cours connu | repli | daté, jamais périmé en silence |
| **statique** | table figée | dernier recours | ⚠️ recopie sans le dire |
| **investing.com** | historique du MASI | 185 séances | apporté à la main ; recoupé 185/185 avec nos chandelles |
| **Maroclear** | ISIN officiels | 81 valeurs | dépositaire central — autorité |
| **casablanca-bourse.com** | historique par titre, 3 ans, export Excel | 81 actions | l'opérateur lui-même ; injoignable depuis Actions |
| **bulletin PDF CDG** | cours, variation, extrêmes | ~70 titres | juge de paix de fin de journée |
| ⚠️ **Médias24** | — | — | **HORS SERVICE** : 403 Cloudflare |
| ⚠️ **Wafabourse** | — | — | **403** ; et même éditeur que CDG, donc pas indépendante |
| **fondamentaux** | PER, PB, BPA, dividende, ROIC… | 77 sociétés | ⚠️ **saisis à la main**, ~40 sources différentes, tout date de juin 2026 |

## Deux moteurs de score — situation close le 29/10/2026

Jusqu'au 29/10/2026, deux formules coexistaient :

```
  terminal (v5.3)   Technique 25 · Fondamental 47 · NLP 28
  NLP (phase 13)    Fondamental 25 · Technique 20 · NLP 20
                    Smart Money 20 · Réseau 10 · Comportement 5
```

Le terminal affichait le score de la première à côté du signal et du champ
`SM~` produits par la seconde. Le champ `SM~` est retiré avec l'écran NLP
(PR #312), le moteur phase 13 avec `whatsapp_analysis/` (PR #316) : il ne
reste qu'une formule, celle de R8.

## Les six chantiers prioritaires — audit externe du 05/09/2026

Note globale **5,6 / 10**. Prototype 7,8 · outil de décision 4,7 · produit
commercialisable 3,5. **Ces trois notes ne se réconcilient pas tant que la
destination n'est pas choisie** : outil personnel, ou produit vendu.

| # | Chantier | État au 07/09 |
|---|---|---|
| 1 | **Fiabilité du run** — le cron GitHub saute des journées entières | ⚠️ NON TRAITÉ, et c'est le premier risque : un terminal juste qui ne se met pas à jour ne vaut rien. L'audit ne l'avait pas vu. |
| 2 | **Identités NLP** — 15 collisions sur 34 (`CMT` porte le sentiment de Ciments du Maroc) | sans objet : NLP supprimé les 28-29/10/2026 |
| 3 | **Fondamentaux** — `pb_fige` sur 80/80, saisie manuelle de juin, ~40 sources | ouvert ; écart mesuré sur ADH : notre ROIC 8 % contre 2,3 % au rapport annuel |
| 4 | **Backtest reproductible** | prix inventés et faux MASI corrigés le 05/09 ; reste la commande unique et l'artefact daté |
| 5 | **Droit des données** — conditions IDBourse, accord écrit | ouvert, et hors de notre contrôle |
| 6 | **Vie privée** — ré-identification indirecte, revue CNDP | pseudonymisation faite ; gouvernance à finir. `refs/pull/8` et `/9` attendent GitHub Support |

**Déjà réglé depuis l'audit** : ADX ×14, invariant OHLC (3 238 bougies), régimes
de marché morts (`masi_ytd`, `has_results`), « probabilités » heuristiques,
backtest écrit en dur, titre fantôme TIM, prix synthétiques, référence du
backtest.

### Architecture J+1 — Flux de production

> Principe : **collecte depuis GitHub Actions, publication via GitHub Pages.**
> Quatre passages par jour ouvré, celui de 15h45 fixant le cours définitif.

```
[≈09h30 Actions]   → update_data.py → data.json + candles/   (le terminal ne
                                       reste pas figé sur la veille)
[≈12h00 Actions]   → update_data.py
[≈15h45 Actions]   → update_data.py → LE run qui compte : 15 min après la
                                       clôture de 15h30, il fixe le cours
[≈17h00 Actions]   → generate_candles.py
[≈18h00 Actions]   → update_data.py → filet de sécurité
[J+1 avant 8h00]   → bulletin disponible avant ouverture (9h30 Casablanca)
```

**⚠️ Le constat du 29/06 « IDBourse et Médias24 bloquent les IP GitHub Actions »
est PÉRIMÉ.** Mesuré le 18/08/2026 sur cinq runs consécutifs d'`update_bvc` :
**77 titres sur 81 servis directement par IDBourse, zéro repli statique**. La
collecte depuis Actions fonctionne.

Ce qui bloquait réellement le 05/08 n'était pas l'adresse IP mais un contrôle
de provenance : sans en-tête `Referer`, `/api/proxy/*` renvoie HTTP 403. Un
`curl` nu reçoit ce 403 depuis n'importe quelle machine, Mac marocain compris —
ce n'est donc pas un test de blocage d'IP. `idb_get()` envoie le Referer depuis
le 05/08 et l'accès est rétabli.

**Conséquence : le projet de migration vers le Mac local est abandonné.** Il
résolvait un problème qui n'existe plus. Ne pas le relancer sans avoir d'abord
constaté un vrai blocage — c'est-à-dire des runs Actions retombant en masse sur
`static` ou `data_json_precedent` dans `_meta.source_prix`.

**⚠️ Dépendance à surveiller, en revanche** : IDBourse a installé ce contrôle
délibérément, et 95 % de nos prix viennent d'une source qui cherche à filtrer
ses appelants. La fragilité est technique — ils peuvent resserrer du jour au
lendemain — et contractuelle si le produit devient payant. Le chantier
stratégique est un accès légitime (API officielle BVC, ou accord IDBourse dont
l'export DATA+ est déjà utilisé), pas une machine de collecte différente.

## Règles Absolues (Priorité Maximale)

<rules>
<rule id="R1">
**JAMAIS de régression sur les données.** Avant toute modification touchant data.json, financial_data.json, ou les fichiers du pipeline, vérifier que les **81** tickers restent accessibles et que les 19 tickers MASI 1 ont des données complètes. Si un ticker est cassé, le réparer immédiatement ou notifier.
</rule>
<rule id="R2">
**JAMAIS supprimer ou modifier le ISIN_MAP sans accord explicite.** C'est le point de vérité unique. Les ISIN sont la colonne vertébrale du système. Un ISIN erroné = données incorrectes pour ce ticker à jamais.
</rule>
<rule id="R3">
**TOUJOURS préserver la chaîne de fallback.** Ordre au 27/08/2026 :
**CDG Capital Bourse → IDBourse → chandelles → historique → statique.**
Chaque nouvelle source s'intègre dans la chaîne, elle ne la remplace pas, et
c'est la **date** qui arbitre ligne par ligne — jamais la préférence.

- **CDG en tête** depuis le 27/08 : société de bourse agréée, son univers est
  celui de la BVC (80/81 appariés), elle laisse les champs **vides** quand un
  titre n'a pas coté au lieu de rediffuser la veille, et elle fournit le
  chandelier complet plus les seuils ±10 %.
- **IDBourse reste indispensable** : elle est la SEULE à fournir la
  **capitalisation boursière**, absente des 26 champs de CDG.
- ⚠️ **Médias24 est HORS SERVICE** : HTTP 403 derrière Cloudflare (vérifié le
  27/08). Le CLAUDE.md la disait « non testée » — elle l'est, et elle échoue.
- ⚠️ **Wafabourse n'est pas exploitable** : API en 403 derrière un pare-feu
  applicatif. Utilisable seulement en PDF exporté à la main.
- ⚠️ **CDG et Wafabourse ne sont PAS indépendantes** : même éditeur
  (`nt-soft.ma`), même convention de champs, faute de frappe comprise
  (« CoursDeReferance »). Leur accord ne prouve pas l'exactitude. Le seul
  contrôle réellement extérieur reste le bulletin PDF de fin de journée.
</rule>
<rule id="R4">
**TOUJOURS expliciter les dépendances.** Si tu ajoutes un import Python (sklearn, networkx, nltk, etc.), TU DOIS l'ajouter dans requirements.txt OU requirements_pipeline.txt. Un import sans dépendance déclarée est un bug.
</rule>
<rule id="R5">
**JAMAIS ignorer les warnings** sauf avec justification documentée. Ne pas ajouter de nouveaux `warnings.filterwarnings("ignore")` sans explication.
</rule>
<rule id="R6">
**TOUJOURS tester avant de commit.** Même un simple test manuel : lancer le frontend, vérifier qu'un ticker s'affiche, vérifier que le scoring est cohérent. Si tu touches au pipeline, vérifier que les GitHub Actions passent.
</rule>
<rule id="R7">
**La méthode de travail d'Abd Moutalib est itérative par petits pas.** Il préfère 10 petites améliorations vérifiées à 1 grosse refonte risquée. Privilégier les PR petites et reviewables.
</rule>
<rule id="R8">
**Le score publié ne change pas sans mesure ni accord.** Toute modification
de ses facteurs, poids ou seuils doit être mesurée (backtest daté, fréquences
par tranche) **et** approuvée par Abd Moutalib. La règle n'interdit pas de
changer — elle interdit de changer sans mesure ni accord.

**Score publié depuis le 06/11/2026 : le Score BVC** (`pipeline/score_bvc.py`,
constante unique `POIDS_BVC`, version `bvc-score-v1`). Descriptif, sur 100,
sans signal. Mesure de référence : `datasets/backtests/score_bvc_2026-11-03.json`
— 43 031 observations, part ayant battu le MASI à 20 séances (frais 2 %) :
31,9 % sous 40 · 30,6 % de 40 à 59 · 32,6 % de 60 à 74 · 33,7 % à 75 et plus,
pour 32,1 % en moyenne. **Aucune tranche ne se distingue de façon robuste**
(40–59 : p = 0,049 Newey-West, 0,053 bootstrap) : le score décrit la
situation, il ne distingue pas les gagnants, et on ne l'écrit pas autrement.
Test hors échantillon gelé : formule figée au 03/11, entrées à partir du
04/11 (`backtest_score_bvc.py --depuis 2026-11-04`), effectif suffisant vers
l'automne 2027.

**Retrait de la note v5.3 — 06/11/2026** (PR #325 terminal, #326 lecteurs,
lot 2 producteur ; décision d'Abd Moutalib : « l'ancien scoring doit
disparaître »). Déclencheur : le 05/11 (MASI +3,33 %), ADH +4,31 % voyait sa
note passer de 4,59 (passage de 14h56, commit `90b22f8`) à 4,37 à la clôture
(ATTENDRE → ÉVITER ; elle valait 4,73 la veille au soir), la composante technique
retirant des points à un RSI montant vers 70 ; sur 58 titres en hausse, la
v5.3 a baissé pour 9 et monté pour 22, le Score BVC baissé pour 8 et monté
pour 45. Les champs `v53`, `sig`, `score_fond`, `score_tech`, `poids`,
`bonus`, `setup`, `verdict_plafonne`, `score_version` ne sont plus publiés ;
la trace reste dans l'historique git et dans `pipeline/score_history.json`
(colonnes conservées, vides pour les nouvelles lignes). Garde-fou :
`tests/test_retrait_v53.py`.

⚠️ **Tout ce qui suit dans cette règle est l'HISTORIQUE de la v5.3**, gardé
pour la trace des décisions, plus une description du moteur actuel.

**Pondération v5.3 du 03/11 au 06/11/2026 :**
`Fond×72,22% + Tech×27,78% = 100%` de base, **à toute heure**, modulée par
titre (`update_data.py::get_weights()` et `pipeline/collect_financial_data.py`,
tous deux retirés le 06/11).

**Le 03/11/2026** (PR #319, accord d'Abd Moutalib) : la modulation « marché
fermé » s'applique désormais toujours — la note ne dépend plus de l'heure du
run. Mesure de la PR (essais à blanc, entrées identiques) : bulletin du soir
inchangé sur 80/80 titres ; en séance, 38 notes s'alignent sur celle du soir
et 3 signaux changent (SGTM, SNA, T2S). Du 25/09 au 02/11, la base valait
65,28 / 34,72 en séance et 72,22 / 27,78 hors séance.

⚠️ **Le pilier NLP est SUPPRIMÉ depuis les 28-29/10/2026** — décision d'Abd
Moutalib, PR #312, #314, #316. Il pesait zéro depuis le 25/09 : son retrait
n'a pas changé les poids publiés. La trace de ce qu'il valait reste dans
l'historique git et dans `pipeline/score_history.json` (colonnes `score_nlp`,
`poids_n`).

**Ce qui a justifié le changement du 25/09** (NLP 28 % → 0, reversé au
prorata : `Fond×65,28% + Tech×34,72%`) — corpus arrêté au **02/07/2026**,
`SENTIMENT` devenue une constante par titre, 48 titres sur 80 à la valeur
neutre, **0,37 point d'amplitude sur 10** pour 28 % de poids annoncé, et le
sentiment d'actualités ne bougeant que 5 titres sur 80.

**Ce que le backtest a établi** — sur les notes RÉELLEMENT PUBLIÉES (13 jours,
194 observations à 5 séances, confiance ≥ 2) : corrélation à l'alpha
**+0,0774 → +0,0752**, écart de performance décile haut / décile bas
**identique au centième : +3,22 % dans les deux cas**.
**La redistribution n'améliore pas le score — elle le rend sincère.**
⚠️ Limite énoncée avant le chiffre : 13 jours consécutifs = un seul régime,
observations chevauchantes. Cela suffit à établir qu'on ne dégrade rien ;
pas à affirmer qu'on améliore, et nous ne l'affirmons pas.

**Effet mesuré sur la livraison du 25/09** : écart de note −0,49 à +0,79
point, médiane 0,17 ; **6 signaux sur 80 changent de palier**, tous vers le
haut (IAM, ATW, CIH, LHM, GAZ en SURVEILLER → ACHETER ; IBM ATTENDRE →
SURVEILLER) — des dossiers à fondamentaux solides que le pilier neutre à 5,0
diluait.

⚠️ **Ce qui n'était PAS réglé au 25/09** : le sentiment
entrait encore par les **bonus**, mécanisme distinct des pondérations. Relevé du
25/09 — seul « Conv baissière +0,15 » se déclenche, sur 35 titres, et
`nlp_bull` n'y étant jamais vrai il ne teste en réalité que le score BVC ;
Smart Money, Contrarian et Hype spike : **zéro occurrence sur 80 titres** ;
`conv` vaut « DIVERGE » sur **80/80**, c'est une constante affichée comme une
mesure. Traité par le gel du 29/09, ci-dessous.

**Gel étendu le 29/09/2026** (sous réserve d'accord, R8) : les six bonus
lisant le corpus, la condition smart money du palier ACHAT FORT (suspendu) et
les trois modulateurs de pondération tirés du corpus sont retirés. Effet sur
la livraison du 28/09 : 35 titres −0,15 ; RIS et IBM passent de SURVEILLER à
ATTENDRE ; aucun ACHETER ne bouge. Backtest sur les notes publiées (25 jours
depuis le 10/08, 1 765 observations à 5 séances) : corrélation à l'alpha
−0,0555 → −0,0480. ⚠️ **Négative dans les deux cas** : sur cette période, la
note ne se montre pas prédictive — un seul régime, observations chevauchantes,
et ce n'est pas la même mesure que celle du 25/09 (base seule, 13 jours).
Garde-fou : `tests/test_gel_nlp.py`, par invariance. Le score de CONFIANCE ne
compte plus de point tiré du corpus depuis le 06/10/2026 (voir « Score de
confiance »).

⚠️ **Historique** : la formule était `Tech×25% + Fond×47% + NLP×28%` du début
jusqu'au 25/09/2026. Une documentation plus ancienne indiquait NLP×36% —
erreur de saisie : 47+36+25=108%, mathématiquement impossible.
</rule>
<rule id="R9">
**Quand IDBourse retourne chg=0% et vol=0**, c'est une donnée stale (cours de référence J-1 retourné comme prix actuel). Toujours vérifier et recalculer depuis les candles puis Médias24. Ne jamais afficher 0% sans vérification.
</rule>
<rule id="R10">
**La limite de variation BVC est ±10%/jour SUR LE COURS D'UNE SOCIÉTÉ COTÉE** — règle réglementaire stricte. Toute variation calculée > ±10% sur un titre est une erreur de données source, pas un mouvement réel.

⚠️ **Précision apportée par Abd Moutalib le 05/09/2026 : R10 NE S'APPLIQUE PAS
AU MASI.** Le plafond porte sur les instruments, pas sur l'indice. Un contrôle
à ±10 % sur l'indice reste utile comme **borne dérivée** — une moyenne pondérée
de titres chacun plafonné à ±10 % ne peut pas excéder ce plafond — mais c'est
une conséquence arithmétique, pas la règle. Elle tomberait si la composition de
l'indice changeait en séance. Amplitude réellement observée sur 185 séances
(déc. 2025 → sept. 2026) : **-5,63 % à +4,46 %**.

⚠️ **Seconde précision, 16/09/2026 : R10 ne couvre pas une RÉFÉRENCE REMISE À
NEUF.** Le plafond dit qu'un COURS ne bouge pas de plus de 10 % en une séance.
Il ne dit rien du cas où l'autorité change le point de départ. À la reprise de
CMT après OPA, l'écart avec le cours diffusé pendant la suspension valait
−43,95 % ; le plafond a conclu « erreur de source » et publié **0,00 %** un jour
où le titre avait fait **+9,97 %** — ce que R9 interdit. Le jour d'une reprise
inscrite au registre avec sa pièce, la variation se calcule sur la référence
sourcée. Partout ailleurs, R10 s'applique inchangée.
</rule>
<rule id="R11">
**Une opération sur titres se CONSTATE sur pièce, elle ne se DÉDUIT jamais
d'une série de prix.** Split, suspension, reprise après OPA, changement de
nominal : chacun se déclare dans un registre de `bvc_config.py` — `SPLITS`,
`SUSPENSIONS` — avec la source qui l'établit (avis AMMC, bulletin d'opérateur,
fiche BVC). Un décrochage dans une série n'est pas une preuve : il peut être un
split, une référence remise à neuf, ou une donnée fausse, et **les trois
appellent des traitements opposés**.

⚠️ **Le test qui les sépare est le NOMBRE D'ACTIONS, pas l'ampleur du saut.**
Un split le multiplie et laisse la valeur de la position inchangée : la série
DOIT être rétro-ajustée. Une reprise après OPA le laisse inchangé et la valeur
de la position change réellement : la série ne doit **PAS** être touchée — les
cours d'avant sont ce qu'ils étaient, et les réécrire effacerait une perte
réelle.

⚠️ **Corollaire — un garde-fou ne peut pas deviner un fait juridique.** Quatre
contrôles corrects ont échoué ensemble le 16/09 faute de connaître une décision
de l'AMMC. La parade n'est pas de les assouplir, c'est de **porter le fait dans
le registre pour qu'ils puissent le consulter**. Cas d'école complet :
`docs/CAS_ECOLE_OPA_ET_REPRISE_DE_COTATION.md`.
</rule>
</rules>

## ⚠️ R12 — Mesurer avant d'affirmer

> Ajoutée le 25/09/2026, à la demande d'Abd Moutalib : « tu te trompes souvent,
> et c'est un métier où on n'a pas droit à l'erreur ».

**Aucun chiffre affirmé qui n'ait été mesuré dans la session.**
Si la mesure est impossible, la réponse est « je ne sais pas » — jamais une
estimation présentée comme un constat.

**Un échantillon dont la taille n'a pas été vérifiée n'est pas une mesure.**

### Le corollaire, qui coûte le plus cher

**Quand une critique vise le code — la vôtre, celle d'un test, celle d'un outil
extérieur — mesurer AVANT de répondre.** Un test qui échoue a une cause : tant
qu'elle n'est pas établie, aucune correction n'est écrite.

### Ce que cette règle aurait évité, en une seule session

| ce qui a été affirmé | ce qui était vrai | comment l'erreur est venue |
|---|---|---|
| « le runner GitHub a une base de fuseaux périmée » | le Maroc était passé à UTC+0 | deux tests échouaient à 1 h d'écart, j'ai accusé l'outil |
| « GitHub honore ~4 runs quelle que soit la densité » | 27 crons donnaient 27 runs | échantillon de 60 runs, jours anciens tronqués |
| « cette critique se trompe, c'est le mode simulation » | elle l'avait vu et l'avait écrit | jugé sur un résumé qui avait coupé ses réserves |
| « CMT est mal traité par le plafond de liquidité » | c'était `reprise_trop_recente`, et il a raison | deux corrections écrites pour rien |

⚠️ **Les trois premières n'ont été trouvées que parce qu'Abd Moutalib a
insisté.** Sur le cron, il a fallu trois échanges. Les tests, eux, ont attrapé
les autres — un cache repris à l'envers, une garde branchée trop tôt, un point
d'appel oublié, `node_modules` commité.

**Le dispositif fonctionne ; c'est en amont de lui que le défaut se produit.**

### La forme que prend cette règle dans le travail

1. **Avant d'affirmer un chiffre** — le calculer, et dire sur quel échantillon.
2. **Avant de corriger** — établir la cause, pas la supposer. Si une correction
   ne change rien au symptôme, elle visait le mauvais endroit : la retirer.
3. **Avant de contredire** — lire la source entière, pas un résumé. Un résumé
   garde les conclusions et jette les réserves, et c'est dans les réserves que
   se voit la qualité d'un raisonnement.
4. **Un chantier à la fois**, fini avant le suivant.

## Méthode de Travail d'Abd Moutalib (À Respecter)

<workflow>
1. **Explorer d'abord** — Toujours lire les fichiers concernés avant de modifier quoi que ce soit
2. **Planifier ensuite** — Décrire le plan en français avant d'écrire du code
3. **Implémenter petit** — Commits atomiques, un seul objectif par commit
4. **Vérifier toujours** — Tester manuellement, vérifier les données, relire le diff
5. **Documenter** — Mettre à jour LEARNINGS.md si nécessaire
6. **Ne jamais supprimer** — Archiver plutôt que supprimer (dossier `archive/`)
</workflow>

## Anti-Patterns Identifiés (À Éviter à Tout Prix)

<antipatterns>
- **Monolithiser le frontend** — Le plafond de 1 800 lignes pour index.html est
  **déjà franchi : 2 547 au 25/08**. Ce n'est donc plus une limite à respecter
  mais une dette constatée. Toute fonctionnalité substantielle devrait sortir
  du fichier plutôt que s'y ajouter ; à défaut, l'écart se creuse.
- **Données hardcodées** — Ne PAS ajouter de nouvelles valeurs statiques dans le tableau STATIC. Utiliser le pipeline pour les générer dynamiquement.
- **Imports sauvages** — Ne PAS utiliser `from module import *`. Toujours importer explicitement.
- **Subprocess pip install** — Le `subprocess.run(["pip", "install", ...])` est une dette. Ne pas répliquer.
- **CORS proxies publics** — Hack temporaire. Travailler sur un proxy backend propre.
- **Duplication de config** — La config existe dans bvc_config.py. Ne pas créer de nouveaux fichiers dispersés.
- **Noms MSA/MUT** — MSA = Marsa Maroc, MUT = Mutandis SCA. Ne jamais les confondre.
- **Boucle entre workflows** — Ne PAS faire se déclencher deux workflows l'un l'autre par `workflow_run`. `update_bvc` et `fetch_news` le faisaient : cycle de 3 à 5 min pendant toute la séance, 112 commits par jour pour un quota Pages d'environ 10 reconstructions par heure. Rompu le 18/08.
- **Multiplier les crons** — Le produit est J+1. Vingt-sept passages quotidiens ne servaient aucune promesse tenue. Quatre suffisent, et chaque commit consomme le quota de publication dont dépend le bulletin matinal.
- **Score sans confidence** — Ne pas mettre en avant un score si `confidence ≤ 1`. Afficher "Données insuffisantes". Un score calculé sur données stale ou 100% fallback est trompeur.
- **Mot d'action** — Aucun ACHETER / ÉVITER / SURVEILLER nulle part (terminal, courriel, briefing) : le produit décrit, il ne recommande pas (Vision produit, retrait de la v5.3 le 06/11/2026).
- **`_meta` absent de data.json** — Tout objet ticker généré par le pipeline doit porter un bloc `_meta`. Son absence masque les données stale au frontend.
</antipatterns>

## Contexte Technique Clé

<tech-context>
- **Langages** : Python (backend, pipeline), HTML/JS/React (frontend), YAML (CI/CD)
- **Tickers MASI 1 (19)** : ADH, ADI, AKD, CASH, CFGB, CMGP, CMT, CSR, MNG, MSA, RDS, RIS, SGTM, SMI, SNA, SOT, SRM, TGCC, VCNE
- **Tickers total (77)** : Voir bvc_config.py TICKERS_ALL
- **APIs externes** : IDBourse (API JSON), Médias24 (API + scraping), BVCscrap (package Python)
- **Horloge BVC** : Ouverture 9h30, clôture 15h30 (UTC+1 = heure Casablanca), lundi-vendredi
- **GitHub Actions** : Crons explicites toutes les 15 min de 9h30 à 16h00 Casablanca
- **Frontend** : React 18 via CDN UMD, ApexCharts 3.45, Babel standalone (compilation JSX à la volée)
- **Hébergement** : GitHub Pages (frontend), branche main
</tech-context>

## Score de confiance (0–5) — EN PLACE

> ✅ Implémenté le 10/08/2026 dans `update_data.py` (`_meta_ticker()`) et
> `index.html` (composant `Confiance`). ⚠️ `pipeline/collect_financial_data.py`
> ne l'émet pas encore : les deux pipelines écrivent `data.json`, celui-ci
> produirait des tickers sans `_meta`.

Chaque ticker expose un entier `confidence` (0–5), un point par garantie :
- +1 prix de la dernière séance cotée — ni périmé, ni statique
- +1 fondamentaux réels — présents dans `fondamentaux.json`, pas la table figée
- +1 RSI calculable — au moins 15 séances échangées
- +1 comptes déposés — BPA lu dans un dépôt AMMC (source officielle dans `bpa.json`)
- +1 liquidité — au moins 100 000 DH échangés par séance (médiane 20)

⚠️ **Grille changée le 06/10/2026** : les points 4 et 5 lisaient le corpus
WhatsApp gelé (« plus de 10 mentions », « `win` renseigné ») et bloquaient 32
titres à 2/5. **Rupture de série** : toute mesure filtrée sur la confiance
(backtest `confiance_min`, `bulletin_mail`, `mesure_neutralisation_tech`)
mélange deux grilles de part et d'autre de cette date. Mesure de l'effet, main
contre branche le même jour : `{0:2, 1:1, 2:32, 3:16, 5:29}` →
`{0:2, 1:2, 2:30, 4:2, 5:44}` ; aucune note changée, un signal (IBM).

Une société qui cote sans publier de comptes est inscrite dans
`bvc_config.SANS_COMPTES` (IBM : rien depuis 2023, redressement judiciaire) :
confiance ≤ 1, mention « Données insuffisantes », `_meta.comptes_absents`.

**Règle d'affichage** : si `confidence ≤ 1`, le terminal affiche « Données
insuffisantes », en gris, dans le classement ET sur la fiche ; le Score BVC
reste affiché mais passe en gris — il ne doit pas se lire comme une
conclusion. Le courriel ne met pas ces titres en avant (`CONFIANCE_MIN` = 2).
Depuis le 06/11/2026 il n'y a plus de signal : la règle vit à l'écran, pas
dans un champ `sig`.

**UI** : indicateur ●●●○○ sous le Score BVC, jamais caché. Couleur graduée —
rouge ≤1, orange 2, jaune 3, vert ≥4.

Relevé du 10/08 sur 81 titres : `{0: 1, 1: 4, 2: 5, 3: 37, 4: 2, 5: 32}`.
Le palier 3 domine parce que les fondamentaux viennent encore de la table
figée pour la majorité — c'est le chantier ouvert depuis le 29/06.

## Bloc `_meta` dans `data.json` — EN PLACE

> ✅ Émis par `update_data.py` depuis le 10/08/2026, pour les 81 tickers.

```json
"_meta": {
  "source_prix":  "idbourse",          // voir la liste ci-dessous
  "source_fond":  "fondamentaux_json | table_statique",
  "prix_asof":    "2026-08-10",        // séance du cours retenu, null si inconnue
  "stale":        false,
  "confidence":   5,
  "n_candles":    781,
  "generated_at": "2026-08-10T16:18:48+01:00"
}
```

`source_prix`, par ordre de préséance dans la chaîne de repli :
`idbourse` → `medias24` → `candles` → `idbourse_perime` → `historical` →
`data_json_precedent` → `financial` → `static`.

**Règle (extension R9)** : `stale: true` → le frontend affiche un badge
⚠️ portant la date réelle du cours (« ⚠ 05/08 »), pas un simple « J-1 ».
Sans `_meta`, le frontend suppose `stale: true` et `confidence: 0`.

Est `stale` tout cours dont la séance est antérieure à la dernière séance
cotée, **ainsi que** tout cours issu d'une source sans date propre —
`static`, `financial`, `data_json_precedent`. Ces dernières recopient un run
antérieur et se reconduiraient indéfiniment sans jamais le signaler.

⚠️ **Ne jamais écrire de chandelle depuis un prix `stale`.** L'étape 6c le
refuse désormais. Sans cette garde, un titre non rafraîchi par la source se
confirmait lui-même : le prix retombait sur la dernière chandelle, qu'on
réécrivait ensuite à la date du jour. Holcim s'est ainsi vu attribuer une
clôture au 10/08 alors qu'IDBourse ne l'avait plus coté depuis le 05/08.

## Mémoire des Erreurs et Apprentissages

> ⚠️ Ces deux fichiers étaient réclamés ici depuis le début du projet **mais
> n'avaient jamais été créés**. Ouverts le 28/08/2026 et remplis à partir du
> journal des décisions. La mémoire que le projet croyait avoir n'existait pas.

- Lire `.claude/memory/ERRORS.md` à chaque session pour ne pas répéter les erreurs passées
- **`.claude/memory/INCIDENT_VIE_PRIVEE.md`** — les noms et numéros de
  2 092 personnes sont restés publics du 05/06 au 03/09/2026. À lire avant
  toute manipulation touchant le corpus WhatsApp, les sorties NLP ou
  l'historique git. Contient cinq pièges rencontrés pour de vrai.
- Lire `.claude/memory/LEARNINGS.md` pour les apprentissages et découvertes du projet
- **Lire `.claude/memory/EN_COURS.md` EN PREMIER** : ce qui est attendu, ce qui
  est incertain, et l'ordre de la feuille de route. Fichier court, tenu à jour.
- **Lire `docs/METHODE_DE_TRAVAIL.md` et `.claude/memory/DECISIONS.md`** : le
  cycle d'un lot commun à toute l'équipe, et les décisions d'Abd Moutalib une
  ligne chacune. Y consigner toute décision nouvelle (accord du 20/12/2026).
- **Y écrire** dès qu'un incident nouveau survient : cause + signal pour ERRORS,
  fait durable pour LEARNINGS. Un incident non écrit sera refait — le piège
  `IDB_TICKER_MAP` était documenté et on est quand même retombé dedans.

## L'équipe d'agents permanents

> Recrutée le 28/08/2026. Définitions dans `.claude/agents/`, règles de
> coopération dans `.claude/agents/README.md`.

| Agent | Périmètre exclusif |
|---|---|
| `gardien-donnees` | publier ou refuser un jeu de données (R1, R9, R10) |
| `veilleur-sources` | santé et contrat des sources CDG / BMCE / IDBourse |
| `relecteur-pipeline` | conformité d'un diff aux règles R1–R11, avant commit |
| `ingenieur-tests` | ce qui est vérifié automatiquement (priorité n°1) |
| `quant-backtest` | mesurer et publier la performance historique |
| `lecteur-comptes` | lire les dépôts AMMC et préparer leur intégration (PR, jamais de fusion) |
| `verificateur-finance` | contre-vérifier chaque chiffre et ratio fondamental — relevé, calcul, pertinence pour le métier (recruté le 02/10/2026) |

**Séquence pour tout changement de code :**
`relecteur-pipeline` → `ingenieur-tests` → `gardien-donnees` → commit.

**Séquence en cas d'incident :** `veilleur-sources` (est-ce la source ?) →
`gardien-donnees` (qu'est-ce qui a bougé ?) → `relecteur-pipeline` (est-ce nous ?).
Toujours dans cet ordre : la cause la plus fréquente est extérieure.

## Format de Réponse Attendu

Quand tu proposes du code :
1. Montre le diff (avant → après) ou le fichier complet si nouveau
2. Explique POURQUOI cette approche (pas seulement le quoi)
3. Mentionne les risques ou edge cases
4. Indique si des tests sont nécessaires

Quand tu réponds à une question :
1. Sois direct et technique — pas de langage marketing
2. Si tu n'es pas sûr, dis-le explicitement
3. Propose toujours une alternative si tu refuses une approche
4. Réponds en français (langue de travail du projet)

## Roadmap & Critères de succès

### Critère de succès principal

**Run J+1 réussi chaque soir à 18h30, publié avant 8h00, 30 jours consécutifs sans échec.**
Métrique pivot : le bulletin doit être disponible avant l'ouverture (9h30 Casablanca) avec la dernière clôture fiable. Jamais de données intraday avant condition validée.

### Monitoring — EN PLACE

> ✅ Implémenté le 25/08/2026 : `pipeline/verifier_seance.py`, déclenché par
> `.github/workflows/verifier_seance.yml` chaque jour ouvré à 19h32 Casablanca.

Dix contrôles sur la **dernière séance échue** : data.json lisible, horodatage
du jour, ≥50 titres au prix de la séance, sources réelles et non des replis
muets, les 19 MASI 1 avec un prix, Score BVC dans [0, 100] et publié sur ≥ 50
titres (depuis le 06/11/2026), aucune variation > ±10 %
(R10), `_meta` sur chaque titre, MASI daté et non périmé, ≥50 bougies écrites.

**L'alerte est l'échec du workflow** : GitHub envoie alors un courriel au
propriétaire du dépôt. Pas de service tiers, pas de secret à gérer.

⚠️ **Le contrôle ne commite rien.** Le quota de publication de Pages est la
ressource rare du projet ; un contrôle qui produirait un commit par jour
consommerait ce qu'il protège. Le détail va dans le résumé du workflow.

⚠️ Il vise la dernière séance **échue**, jamais la date du jour — sinon il
échouerait chaque matin sur une séance qui n'a pas encore eu lieu. Seuil à
17h, parce que **GitHub décale ses tâches programmées de 30 à 50 minutes**
(mesuré trois fois le 24/08 : 34, 49 et 39 min). Un jour sans séance —
week-end ou férié à date fixe — sort en silence.

- Pas d'alerte sur fréquence intraday — le produit est J+1, pas temps réel.

### Phase 4 — Données intraday (conditionnel)

> ⚠️ **Condition stricte** : uniquement si partenariat data institutionnel ou 500+ utilisateurs payants.
> Usage interne (backtesting) seulement, jamais publié tant que la condition n'est pas remplie.
> Ne pas développer ni anticiper avant validation du critère.

## Checklist de validation produit (Run J+1)

Avant publication matinale (objectif : < 8h00 Casablanca) :

- [ ] `data.json` : timestamp `generated_at` compris entre 18h00 et 20h30 (UTC+1)
- [ ] 19 tickers MASI1 présents, prix non-nuls sur chacun (règle R1)
- [ ] Score BVC dans `[0, 100]` pour chaque titre qui a une valeur ; bloc `score_bvc` sur ≥ 50 titres
- [ ] Aucune variation > ±10% sans vérification manuelle (règle R10)
- [ ] `stale: false` sur les 19 MASI1 (quand `_meta` implémenté — cf. section dédiée)
- [ ] 1 ticker vérifié manuellement dans le frontend (prix + score cohérents)
- [ ] GitHub Actions deploy passé vert (log Actions)

## Éléments à vérifier / Non confirmés (v6.5)

Les points suivants figuraient dans des propositions d'architecture. Ils sont **non confirmés** — ne pas les traiter comme des faits établis ni les documenter comme acquis.

> ⚠️ **Drahmi API** — existence non confirmée comme source de fondamentaux. Ne pas intégrer dans le pipeline tant que la disponibilité n'est pas vérifiée manuellement (endpoint, authentification, couverture des 81 tickers).

> ⚠️ **Légalité T+1 "par analogie"** — l'argument selon lequel la publication J+1 serait légalement couverte par analogie avec les délais réglementaires BVC est une hypothèse juridique, pas un avis AMMC. Consulter avant toute commercialisation.

> ⚠️ **P4 — Monétisation B2B** — les implications d'un agrément d'analyse financière (AMMC) et du traitement de données personnelles (CNDP) pour une offre B2B ne sont pas tranchées. Ne pas présenter comme acquis dans des communications externes ou négociations de partenariat.

## État des données — Référence post-corrections (LOI N°3)

> Mis à jour : **02/07/2026**. Ces valeurs sont les ancres de validation.
> Un prix ou cap s'écartant de >20% sans justification = erreur de données à corriger.
> Source ISIN : `api.casablanca-bourse.com` (80 actions, référentiel officiel BVC).

### ISIN_MAP — 14 corrections cumulées (état validé 02/07/2026)

| Ticker | Société | ISIN validé | Commit |
|--------|---------|-------------|--------|
| RIS | Risma | MA0000011462 | a43d09e |
| RDS | Résidences Dar Saada | MA0000012239 | a43d09e |
| SMI | SMI | MA0000010068 | a43d09e |
| SRM | Réalisations Mécaniques | MA0000011595 | a43d09e |
| STR | STROC Industrie | MA0000012056 | 09401f5 |
| SAF | Sanlam Maroc | MA0000012007 | session parallèle |
| SLM | Salafin | MA0000011744 | session parallèle |
| NEJ | Auto Nejma | MA0000011009 | eff13fa |
| S2M | S.M Monétique | MA0000012106 | eff13fa |
| SNP | SNEP | MA0000011728 | eff13fa |
| TMA | TotalEnergies Marketing Maroc | MA0000012262 | eff13fa |
| TQA | Taqa Morocco | MA0000012205 | cb3c7e3 |
| ZLD | Zellidja S.A | MA0000010571 | cb3c7e3 |
| STK | Stokvis Nord Afrique | MA0000012700 | cb3c7e3 |
| MRL | Maroc Leasing | MA0000010035 | 01/09/2026 |

**ISIN non résolus (à investiguer) :**
- `TIM` MA0000011686 — absent du référentiel BVC officiel. Probablement radié ou alias.

> ✅ **`MRL` résolu le 01/09/2026.** Il portait MA0000012270, signalé « absent du
> référentiel BVC officiel » depuis le 02/07 sans qu'on sache par quoi le
> remplacer. La fiche société de CDG Capital Bourse donne
> **MA0000010035** pour « MLE · MAROC LEASING ».
> **Ce n'est pas le code qui a tranché, c'est l'arithmétique** : capital social
> 277 676 800 ÷ valeur nominale 100 = 2 776 768 titres, et la capitalisation de
> la fiche (1 081 689 974,40) divisée par ce nombre redonne 389,55 — au centime
> le cours que nous publions. Deux sources qui citent le même code peuvent se
> tromper ensemble ; une identité qui se recoupe par le calcul, non.

**Rappel :** `collect_history_bvcscrap.py` identifie par NOM société (MANUAL_MAP), **jamais par ISIN**. L'historique n'est pas affecté par les corrections ISIN.

### Prix de référence MASI1 — `fallback_data.json` (juillet 2026)

| Ticker | Société | Prix réf. (DH) | Cap (MDHS) | PE | Statut |
|--------|---------|:--------------:|:----------:|:--:|--------|
| ADH | Douja Prom Addoha | 33.4 | 2 950 | 12.5 | ✅ |
| ADI | Alliances | 390.0 | 5 460 | 9.8 | ✅ |
| AKD | Akdital | 1 172.0 | 15 500 | — | PE/PB nullifiés (gap >80% — split?) |
| CASH | Cash Plus | 277.05 | 6 870 | 28.4 | IPO récent, partiel |
| CFGB | CFG Bank | 208.0 | 3 120 | 14.2 | ✅ |
| CMGP | CMGP Group | 358.0 | 2 680 | 11.8 | ✅ |
| CMT | Minière Touissit | 5 330.0 | 10 980 | 18.5 | ✅ |
| CSR | Cosumar | 212.90 | 19 970 | 24.2 | ✅ |
| MNG | Managem | 1 319.0 | 156 495 | 52.1 | ⚠️ Split 10:1 le 27/07/2026 (VN10). Clôture off. CDG 31/07. Le split ne change ni PE ni cap ; ici PE 58.7→52.1 car le cours a baissé depuis. cap = prix×118 646 760. Toute val. >2000 = pré-split |
| MSA | Sodep-Marsa Maroc | 822.60 | 60 380 | 38.0 | ✅ |
| RDS | Résidences Dar Saada | 169.7 | 3 740 | 8.5 | ISIN corrigé 01/07 |
| RIS | Risma | 331.0 | 4 790 | 17.7 | ISIN corrigé 01/07 |
| SGTM | SGTM | 732.0 | 5 490 | 15.0 | IPO récent, partiel |
| SMI | SMI | 6 149.0 | 17 100 | 24.3 | ISIN corrigé 01/07 |
| SNA | Sonasid | 1 984.0 | — | — | Ratios nullifiés (opération sur titres) |
| SOT | Sothema | 369–380 | ~14 500 | 16.8 | 38 309 500 titres. Toute val. >500 ou <300 = artefact |
| SRM | Réalisations Mécaniques | 442.0 | 1 330 | 8.2 | ISIN corrigé 01/07 |
| TGCC | TGCC | 767.0 | 7 670 | 14.5 | ✅ |
| VCNE | Vicenne | 390.0 | 3 120 | — | IPO récent, partiel |

### Caps de référence non-MASI1 corrigées — `static_fallback.json` (02/07/2026)

Caps recalculées via `prix × nb_titres officiels BVC` après corrections ISIN :

| Ticker | Société | Prix (DH) | Cap (MDHS) | Nb titres BVC officiel |
|--------|---------|:---------:|:----------:|:---------------------:|
| NEJ | Auto Nejma | 4 834 | 4 946.5 | 1 023 264 |
| SNP | SNEP | 325 | 780.0 | 2 400 000 |
| TMA | TotalEnergies Mkg Maroc | 1 525 | 13 664.0 | 8 960 000 |
| TQA | Taqa Morocco | 1 750 | 41 280.0 | 23 588 542 |
| ZLD | Zellidja S.A | 201.2 | 115.3 | 572 849 |
| STK | Stokvis Nord Afrique | 74.2 | 1 313.0 | 17 695 150 |

### Règles d'application LOI N°3

1. **Prix** : écart >20% vs référence → vérifier source. Si origine incertaine → nullifier ratios, ne pas inventer.
2. **Cap** : valider via `prix × nb_titres` (source : `api.casablanca-bourse.com`). La cap dans data.json doit être cohérente avec ce calcul.
3. **ISIN** : tout ISIN non listé dans les 14 corrections ci-dessus est supposé correct. Avant toute correction ISIN → audit croisé BVC officiel obligatoire.
4. **SAM (SAMIR)** : radiée/suspendue — exclure de toute analyse, ne pas intégrer.

## Journal des décisions

### 2026-11-06

- **Le Score BVC remplace la note v5.3, qui est retirée** (voir R8). Terminal
  (#325), lecteurs — courriel, contrôle du soir, journal, audits (#326) —,
  puis producteur (lot 2). Le courriel ne sélectionne plus « ACHETER » : il
  présente les dix Scores BVC les plus élevés, par tranche, avec leur mesure.
- **⚠️ Jour férié : une date fictive gagnait l'arbitrage des sources** (#327).
  Le 06/11 (Marche Verte), IDBourse a daté du 06 la clôture du 05, que CDG
  datait justement du 05. L'arbitrage par la date (R3) a préféré IDBourse sur
  64 titres, et le détecteur de séance fantôme, appelé APRÈS la fusion, n'a
  corrigé que la date : les montants échangés d'IDBourse ne recoupaient plus
  le volume CDG, et quatre passages du soir ont été refusés. Le détecteur
  passe désormais AVANT la fusion. **Une date fictive ne doit jamais
  participer à un arbitrage.**
- **Le courriel partait sans sa « lecture de séance »** depuis son lancement
  par le workflow : l'import de `pipeline.briefing` échouait et l'exception
  était avalée. Corrigé, et la panne s'écrit désormais sur stderr (R5).

### 2026-09-16

- **Une OPA obligatoire remet la référence de cours, et c'est la loi.** Minière
  Touissit a repris sa cotation à 2 438 DH (+9,97 %) après deux mois de
  suspension, sur une référence de **2 217 DH** au lieu des 4 501 d'avant. Ce
  prix n'est pas une prime : c'est la moyenne à parts égales du cours moyen
  pondéré sur 12 mois (2 523) et d'une transaction de référence hors marché
  (1 910), analyse multicritère examinée par l'AMMC au titre de la loi 26-03.
  - **Le déclencheur n'est pas une décision d'acheter** : un pacte
    d'actionnaires portant AYRAD et la CIMR au-delà de 40 % des droits de vote
    a rendu l'offre obligatoire (art. 18), et l'AMMC a fait suspendre la
    cotation (art. 30).
  - ⚠️ **Ce n'est pas un split, l'historique n'est pas ajusté.** Le nombre
    d'actions est inchangé — 1 681 233, confirmé par l'avis AMMC comme par
    notre référentiel. La perte des porteurs est réelle ; la réécrire
    l'effacerait.
  - **La date de reprise était publique la veille**, dans la décision de
    recevabilité du 15/09. Les avis AMMC sont accessibles en automatique.
  - Nouvelle règle **R11**, seconde précision à **R10**, cas d'école dans
    `docs/CAS_ECOLE_OPA_ET_REPRISE_DE_COTATION.md`, pièces dans
    `datasets/pieces_ammc/`, famille 12 d'`ERRORS.md`.

### 2026-08-28

- **⚠️ Une source peut RECULER, et l'arbitrage par la date ne le voit pas.**
  À 15h59, sept minutes après un run parfait, `data.json` est passé de 73 titres
  à la séance du 28 à **zéro** : les 79 titres se sont retrouvés datés du 27, et
  Addoha affichait 36,95 — la clôture de la veille — au lieu de 36,05.
  - Cause : CDG a servi, pendant une fenêtre transitoire juste après la clôture,
    la séance **précédente**. Son champ `Cours` valait le `CoursDeReferance` du
    27 et `DateDernierCours` portait le 27. À 16h00 elle était revenue au 28
    avec le bon cours. La fenêtre a duré quelques minutes.
  - **R3 ne pouvait pas l'attraper** : l'arbitrage compare les sources ENTRE
    ELLES, et IDBourse était elle aussi au 27 ce jour-là. Les deux ont reculé
    ensemble, plus rien ne contredisait la date. Ce qui manquait n'était pas un
    arbitre de plus, mais **la comparaison avec ce qu'on savait déjà**.
  - Les chandelles sont restées justes : le garde-fou de l'étape 6c avait refusé
    d'y écrire un prix daté du 27. La protection existait pour les bougies, pas
    pour `data.json`.
  - Correctif : **`_cliquet_seance()`** — toute ligne antérieure à la dernière
    séance enregistrée est écartée, et la chaîne de repli reprend la main. Six
    cas testés, dont les trois où le cliquet ne doit PAS jouer.
  - ⚠️ **Ne pas déclencher de run juste après 15h30.** L'incident a été provoqué
    par un run manuel non nécessaire tombé dans cette fenêtre. Le run de 15h45
    et le filet de 18h suffisent.

- **Le MASI était resté sur IDBourse alors que les prix étaient passés à CDG.**
  73 titres cotés au 28, mais un indice daté du 27. La preuve tenait dans la
  charge utile : le `CoursVeille` de CDG valait 19046.9191, exactement ce
  qu'IDBourse donnait comme valeur « du jour ». Migré sur `INDICE-SYNTHESE`
  (même API, `Indice_=MASI`), avec le même arbitrage par la date.
  - L'endpoint livre en prime la **largeur de marché** — hausses, baisses,
    inchangés, nombre de valeurs — non exploitée pour l'instant.
  - ⚠️ `DateCotation` porte une heure (08:03) qui n'est pas celle de la clôture.
    N'en retenir que la date.

- **BMCE a comblé 10 titres à la clôture**, dont **SRM (MASI 1)** — qui serait
  sinon retombé sur les chandelles, daté du 27. Les six affichant `chg=0`
  avaient tous un volume non nul (1 à 37 titres) : ils ont coté à prix inchangé,
  R9 est satisfaite. ⚠️ Le run suivant n'en a servi aucun, cause non établie.

- **⚠️ Le cron `schedule` n'est plus fiable du tout** : trois jours consécutifs
  sans déclenchement de la clôture. Le 28, à 15h50, rien n'était même en file
  d'attente — ce n'est plus le décalage de 30 à 50 min constaté le 24/08, c'est
  une absence. **C'est aujourd'hui le premier risque sur la promesse « bulletin
  avant 8h00 »**, devant toute dette de code.

### 2026-08-25

- **Le critère de succès devient mesurable.** « Trente jours consécutifs sans
  échec » ne l'était pas : rien ne prévenait quand un run manquait, il fallait
  que quelqu'un regarde. `verifier_seance.py` regarde désormais chaque jour
  ouvré à 19h32, et l'échec du workflow déclenche le courriel de GitHub.
  - **L'alerte passe par le canal déjà en place.** Aucun service tiers, aucun
    secret : un code de sortie non nul suffit.
  - **Aucun commit produit.** Un contrôle quotidien qui commiterait
    consommerait le quota de publication qu'il est censé protéger.

- **⚠️ GitHub décale ses tâches programmées de 30 à 50 minutes.** Mesuré trois
  fois le 24/08 : 34, 49 et 39 minutes. L'heure inscrite dans un cron est une
  intention, pas un rendez-vous. Deux conséquences : le contrôle vise la
  dernière séance **échue** et non la date du jour, et **le run de 15h45 est
  un point unique de défaillance** depuis la réduction à quatre crons — s'il
  est sauté, seul le filet de 18h rattrape la séance.

- **Séance du 19/08 recoupée au bulletin CDG : 68 cours exacts sur 70.** Les
  deux écarts sont STR et LHM, que **IDBourse ne sert plus depuis le 10/08**.
  Le bulletin les cote pourtant — STROC 184,95 pour 514 titres, Holcim 1 800
  pour 1 939 titres. Réparés à la main ; leur série garde un trou du 11 au 18.
  - ⚠️ Comparer le bulletin à nos chandelles **exige** de passer par
    `IDB_TICKER_MAP` : le `SNA` du bulletin est Stokvis, pas Sonasid. Sans
    traduction, l'écart affiché est de 96 %.

- **Le pipeline v9 faisait reculer les cours.** Il lit `data.json` au démarrage,
  calcule une demi-heure, puis commite par-dessus le run d'`update_bvc` parti
  après lui. Mesuré le 19/08 : 57 cours ramenés à ceux de 11h31. `data.json`
  n'a plus qu'un propriétaire, `update_bvc` ; v9 n'écrit que
  `financial_data.json`, et les deux partagent un groupe de concurrence.

- **⚠️ Le champ `updated` retardait d'une heure en permanence.**
  `datetime.now().strftime("...+01:00")` écrit l'heure UTC du runner en
  l'étiquetant Casablanca. Le message de commit, lui, utilisait la vraie
  horloge — d'où un data.json marqué 11h31 dans un commit intitulé 12h31.

- **Les proxys CORS du terminal sont hors d'usage, et irréparables.**
  corsproxy.io fonctionne encore (gratuit pour `github.io`) mais IDBourse
  exige un `Referer` depuis le 05/08, et **un navigateur n'a pas le droit de
  choisir cet en-tête** — il est « interdit » au sens de la norme. Aucun proxy
  public ne rétablira la couche live ; seul un intermédiaire qu'on contrôle le
  peut. Sans objet tant que la condition intraday de la Phase 4 n'est pas
  remplie.

### 2026-08-18

- **Le blocage d'IP par IDBourse n'existe pas — le constat du 29/06 était
  périmé.** Mesure sur cinq runs consécutifs d'`update_bvc` (tous depuis
  GitHub Actions, l'identité git `BVC Bot` étant posée par le workflow) :
  `idbourse=77, medias24=0, static=0` à chaque fois. La collecte depuis Actions
  fonctionne, et le projet de migration vers le Mac local est **abandonné**.
  - Le HTTP 403 obtenu par un `curl` nu depuis le Mac ne prouvait rien : depuis
    le 05/08, `/api/proxy/*` exige un `Referer`, et le refus est identique
    depuis n'importe quelle machine. `idb_get()` l'envoie déjà.
  - ⚠️ `medias24=0` ne signifie pas que Médias24 échoue : IDBourse couvrant
    tout, le repli n'est jamais atteint. Vérifié sur trente runs — jamais
    utilisé. Son accès depuis Actions reste donc **non testé**.

- **Boucle entre workflows rompue — cause réelle des 112 commits/jour.**
  `update_bvc` se déclenchait à la fin de `fetch_news`, qui se déclenchait à la
  fin d'`update_bvc`. Le commentaire du fichier l'assumait : « cycle BVC → news
  → BVC → news pendant toute la session (≈3-5 min/cycle) ». Sur six heures de
  séance, quatre-vingt-dix à cent vingt runs à soi seul.
  - Coupé **des deux côtés** : une seule coupure laisserait le cycle repartir.
  - Le déclenchement après le pipeline v9 est conservé — v9 écrit `data.json`
    sans émettre `_meta`, un run derrière lui les rétablit.
  - `update_bvc` passe de 27 crons à 4 : ouverture, mi-séance, 15h45 (quinze
    minutes après la clôture, c'est celui qui fixe le cours définitif) et 18h.
  - Attendu : au plus 28 runs/jour contre plus de 140, et seuls ceux qui
    modifient un fichier commitent.

- **Fondamentaux prévisionnels DATA+ publiés** dans un espace de noms `fwd`,
  jamais fondu dans `pe`/`pb`/`div`. DATA+ donne du prévisionnel, ces champs du
  réalisé — Managem à 7,5 réalisé et 29,0 attendu ne se contredisent pas, ils
  disent que le bénéfice est prévu en baisse. Le score v5.3 n'y touche pas (R8).
  - Seuil d'aberration déduit de la distribution : médiane 18, Q3 23, puis 40,
    46, 50 — et un saut à 102, 204, 404. Le seuil de 100 tombe dans ce vide et
    n'écarte que Lesieur et Unimer. Un PER ou un price-to-book négatif est
    écarté de même. Cinq valeurs nullifiées, journalisées à chaque run.
  - Les autres champs de ces sociétés sont conservés : le ROE de 0,5 % de
    Lesieur explique précisément pourquoi son PER n'avait aucun sens.
  - ⚠️ L'export se rafraîchit **à la main** et vieillit — celui-ci date du
    01/07. La fiche affiche la date complète pour que ça se voie.

- **⚠️ Le drapeau `stale` d'IDBourse ne veut pas dire « périmé » mais « pas en
  direct ».** Il passe à vrai dès la clôture. Le correctif MASI du 14/08 s'y
  fiait et allumait donc l'alerte en permanence hors séance — c'est-à-dire en
  permanence pour un bulletin publié avant l'ouverture. Une alerte toujours
  allumée n'alerte plus. Seule la date de la charge utile fait foi désormais,
  et elle suffisait : au 14/08 la valeur était datée du 10.

### 2026-08-14

- **⚠️ Séance fantôme un jour férié — 114 bougies écrites pour un jour sans
  cotation.** Le 14/08 est férié au Maroc, la Bourse n'a pas ouvert. IDBourse
  et Médias24 ont l'une et l'autre rediffusé la clôture du 13/08 en
  l'estampillant du 14. `updated_at` étant notre seule autorité sur la date de
  séance, **les trois écrivains de chandelles ont suivi** : 71 bougies par
  l'étape 6c de `update_data.py`, 43 de plus par `generate_candles.py`,
  143 occurrences dans `historical_data.json` par `collect_history_bvcscrap.py`,
  et 77 tickers étiquetés d'une séance fictive dans `_meta.prix_asof`.
  - **La règle R9 ne détecte pas ce cas.** Les sources rediffusent aussi la
    variation de la veille : 67 titres sur 77 portaient un `chg` non nul, donc
    le test `chg=0 ET vol=0` ne voyait rien. Le signal n'existe **qu'à l'échelle
    du marché** — une séance réelle ne reproduit jamais toutes les clôtures au
    centime près. Mesuré sur les deux cas : **71/71 clôtures identiques le
    14/08** (férié), **6/44 le 13/08** (séance cotée). La marge est telle qu'un
    seuil à 95 % ne peut pas se tromper de côté.
  - **Aucun calendrier de jours fériés n'a été introduit** — le test se déduit
    des données. C'est ce qui le rend fiable : les fériés marocains suivent en
    partie le calendrier lunaire et cette liste ne serait pas maintenue.
  - **Deux points d'application**, parce que les deux problèmes sont distincts :
    `_recaler_seance_fantome()` dans `update_data.py` ramène `IDB_ASOF` et la
    date de chaque ligne à la séance réelle dès la sortie de la source — c'est
    ce qui corrige `_meta.prix_asof` ; et `pipeline/seance.py`, balayage
    **après écriture** appelé par les trois écrivains. Les sources livrent
    ticker par ticker et aucune n'a la vue d'ensemble au moment d'écrire : le
    contrôle ne peut être que global et postérieur. C'est aussi la seule forme
    qui répare l'existant, y compris ce qu'un autre pipeline vient de déposer.
  - Les prix n'ont jamais été faux : ils étaient et restent la clôture du
    13/08, exacte. **Seule la date annoncée était une fiction.**
  - ⚠️ **`n_candles` compte la série source, pas la liste stockée** (tronquée à
    250 points). `compute_indicators()` renvoie `candles`, `last_close`,
    `last_date` et `n_candles` décrivant *sa* série tronquée : les recopier en
    bloc fait retomber `n_candles` de 784 à 249. D'où `_CHAMPS_SERIE`.

- **Séance du 13/08 vérifiée exacte** — bulletin CDG (« Indices du vendredi
  14 août », qui contient la séance du 13) : **0 écart > 0,1 % sur les 69 titres
  cotés**. Aucune réparation nécessaire.

- **MASI : l'indice affiché datait du 10/08 sans le dire.** La charge utile
  porte `date`, `status.message` et `stale`, dont nous ne lisions ni l'un ni
  l'autre — seuls `value` et `variation`. Les trois sont désormais lus et
  propagés.

### 2026-08-10

- **⚠️ La bougie du jour se figeait sur le premier run de la journée.** L'étape
  6c passait son tour dès qu'un point du jour existait (`if existing[-1].d ==
  today_str: continue`). Le premier run — souvent en pleine séance — gravait
  donc un cours de milieu de séance comme clôture définitive, et aucun run
  ultérieur ne le corrigeait. Relevé sur la séance du 10/08 : **57 bougies
  fausses sur 72 cotées**, la bougie disant IAM 100,70 et Managem 1 660 là où
  la clôture réelle valait 99,85 et 1 624.
  - `data.json`, lui, était juste : il se régénère intégralement à chaque run.
    L'écart ne se voyait donc que sur les graphiques et les indicateurs.
  - Corrigé : la bougie du jour se **rafraîchit** à chaque run. L'ouverture
    reste celle du premier point, les extrêmes s'étendent, la clôture suit le
    dernier cours connu. Le dernier run après 15h30 fixe la clôture.
  - Séance du 10/08 recalée depuis le bulletin CDG : 0 écart > 0,1 % sur les
    72 titres cotés.


- **Bulletin « Indices » de CDG Capital Bourse retenu comme source d'arbitrage.**
  Le PDF publie par instrument : cours, variation, ouverture, quantité échangée,
  plus-haut, plus-bas et heure du dernier échange. Recoupé avec le champ
  `previous_close` de casabourse.app, **concordance 67/67** sur la clôture de la
  veille. C'est aujourd'hui notre meilleur juge de paix quand IDBourse est muet
  ou périmé sur un titre.
  - ⚠️ **La date du titre ne dit pas quelle séance le bulletin contient.**
    « Indices du lundi 10 août » contenait la séance du vendredi 07/08 ; mais
    « Indices du mercredi 23 septembre » contient bien celle du 23 — établi
    contre l'export de l'opérateur, 22 titres sur 27 en désaccord avec le 22.
    **Dater chaque bulletin sur son CONTENU** : `parse_cdg_bulletin.py
    --verifier <date>` sur les deux dates candidates, et retenir celle qui
    concorde. Une règle tirée d'un seul bulletin n'est pas une règle.
  - Les codes y sont les tickers **officiels BVC** (`SID`=Sonasid, `SNA`=Stokvis,
    `ZDJ`=Zellidja) : passer par `IDB_TICKER_MAP` avant toute comparaison.
  - Parsing : les montants portent deux décimales et groupent les milliers par
    espaces, la quantité échangée est un entier sans séparateur. Sans cette
    distinction `3 652.00 546 2 009 253.00` se recolle et les colonnes glissent.

- **Attribution des cotations IDBourse réparée** (commit `c82e2ca`). Le code de
  l'URL `/instruments/XXX` est le ticker officiel BVC, pas le nôtre ; il était
  cherché tel quel dans `ISIN_MAP`. Conséquences : 29 titres rejetés en silence,
  et Sonasid qui héritait des valeurs de Stokvis (74 DH au lieu de 2000, avec
  `chg` et `vol` de Stokvis à l'identique). Ingestion passée de 47 à 76 tickers,
  et de 6 à 76 côté pipeline v9. **`IDB_TICKER_MAP` n'est plus de la
  documentation : c'est du code chargé.**

- **Règle : une ligne IDBourse antérieure à la séance de référence est rejetée.**
  La source garde des reliquats non rafraîchis (Holcim au 05/08, Stroc au 05/08).
  Les laisser passer affichait un cours périmé comme dernier connu.

- **Repli prix : les chandelles avant `historical_data.json`.** Ce dernier n'est
  qu'un instantané dérivé, régénéré moins souvent ; son `last_close` retenait
  Holcim à 1736 alors que la clôture valait 1800.

- **Séances du 05 et 06 août réparées.** Pendant la panne IDBourse, le pipeline
  a réécrit la clôture du 04/08 à l'identique les deux jours suivants (`1133 ×3`
  pour AKD, `5350 ×3` pour WAF, `295 ×3` pour FNB). Le **04/08 lui-même est
  sain** — c'est ce qu'établit l'ancrage à deux bornes ci-dessous.
  - Source : colonne `DataChart` de la variante « graphique » du bulletin CDG,
    qui publie 30 clôtures par instrument. 60 de nos titres y figurent.
  - **Méthode d'ancrage** : une série n'est retenue pour un titre que si ses deux
    bornes tombent juste — `series[-4]` = notre 04/08 ET `series[-1]` = notre
    07/08. Les deux encadrent `[-3]` et `[-2]`, donc les 05 et 06 août, sans
    supposer aucun calendrier de séances (jours fériés compris). 51 titres ont
    passé l'ancrage.
  - Le 06/08 est recoupé une seconde fois avec le `previous_close` de
    casabourse : 60/61. Le seul désaccord, TGCC, venait de la série (788 contre
    773) — le contrôle croisé l'a écarté, et le titre a été traité par l'autre
    voie.
  - Pour les 5 titres cotés sans série (CASH, CMGP, MNG, SGTM, SOT), le 06/08
    est déduit du bulletin lui-même (`cours ÷ (1 + variation)`) et confirmé par
    casabourse. **Leur 05/08 reste non vérifié** : aucune source ne le donne.
  - Seule la clôture est publiée. Pour les séances réparées on écrit
    `o = h = l = c` et `v = 0`, plutôt que de conserver des extrêmes et des
    volumes qui sont des copies fabriquées du 04/08.
  - Résultat : **65/65 prix et 61/65 variations** conformes au bulletin. Les 4
    restants (ARD, IBM, IMI, RDS) sont des écarts inférieurs à 0,2 % où le
    bulletin se contredit lui-même — sa colonne `variation` et sa série
    `DataChart` ne donnent pas la même clôture de veille.

- **⚠️ Reste faux : les séances antérieures au 04/08.** Les séries CDG montrent
  que nos clôtures des 31/07 et 03/08 divergent aussi (STK à 74,2 au lieu de
  66,16 — la fuite de `static_fallback.json` dans les chandelles, déjà repérée
  le 01/08). Non traité : réparer plus loin demande un ancrage sur des séances
  dont nous n'avons pas la liste exacte. Les 10 ruptures signalées par
  `validate_candles()` restent ouvertes.

- **Outil : `pipeline/parse_cdg_bulletin.py`.** Lit les deux variantes du
  bulletin, traduit les codes officiels BVC via `IDB_TICKER_MAP`, et compare à
  nos chandelles (`--verifier AAAA-MM-JJ`). Dépendance `pdfplumber`, déjà
  déclarée dans `requirements.txt`.


### 2026-08-01

- **MNG recalé sur la clôture officielle : 1 319 DH** (source CDG Capital Bourse,
  séance 31/07/2026). Trois défauts de l'ajustement split de la veille corrigés :
  - **Prix 1 485 → 1 319**. Le 1 485 venait de `fallback_data` (14 850 pré-split ÷10),
    une valeur périmée jamais recalée sur le marché réel. Ratios recalculés :
    PE 52.13, PE26e 44.11, PB 14.64, yield 0.42 %. Cap **156 495 MDHS**
    (= 1319 × 118 646 760, conforme au chiffre officiel CDG 156 495 076 440 DH).
  - **Clôture 27/07 : 1 369 → 1 364**. Le 1 369 était le *plus-haut intraday*
    relayé par la presse, jamais une clôture. ⚠️ Ne pas prendre un cours de presse
    en séance pour une clôture.
  - **Volumes** : le ×10 appliqué la veille était erroné (un split ne change pas
    le volume échangé) → annulé.
- **CAUSE RACINE identifiée — l'ajustement split ne tenait qu'un run.** Le run du
  31/07 avait re-téléchargé l'historique depuis la source (identification par NOM)
  et écrasé 531 candles avec des cours pré-split. Discontinuité mesurée :
  2026-06-05 c=16501 → 2026-06-08 c=1668 (ratio 0.101).
- **Correctif durable (commit `260c267`)** :
  - **Registre `SPLITS`** dans `bvc_config.py` (date d'effet + ratio) + helper
    `adjust_splits()`. MNG 27/07/2026 1:10 déclaré.
  - Ajustement appliqué **aux données fraîchement téléchargées uniquement**, avant
    fusion avec les candles stockées (déjà ajustées) — sinon double ÷10.
    Branché dans `collect_history_bvcscrap.py` et `generate_candles.py` (XLSX + Médias24).
  - **`validate.py` : `validate_candles()`** signale toute rupture > ±50 % entre deux
    séances (R10 : la BVC plafonne à ±10 %/jour, donc un tel saut est toujours une
    opération sur titres non déclarée ou un double ajustement). Non bloquant.
  - **Procédure pour un futur split** : ajouter l'entrée dans `SPLITS`, mettre à jour
    `ISIN_MAP` (l'ISIN change !), ajuster les candles stockées une fois à la main.
- **⚠️ 10 ruptures préexistantes révélées par le validateur** (à traiter séparément) :
  - `HPS` 2023-10-06 6400 → 2023-10-09 658 (ratio 0.103) — **ressemble à un vrai
    split 1:10 d'octobre 2023 jamais déclaré**. À vérifier puis ajouter à `SPLITS`.
  - `CFGB`, `MSA`, `STK`, `DAR`, `CIM`, `MRL` — sauts aller-retour sur quelques
    séances : ce ne sont pas des splits mais des **valeurs erronées injectées dans
    l'historique**. Plusieurs correspondent aux anciens prix faux de
    `static_fallback.json` (STK 490, MRL 235) → **le fallback statique a fui dans les
    candles**. Corrigé à la source le 02/07, mais l'historique pollué reste à nettoyer.

### 2026-07-27

- **Split 10:1 Managem (MNG)** — effectif ce jour (VN 100 → VN 10).
  Source : boursenews.ma / BVC officiel. Nouvelles actions : **118 646 760** (×10),
  ticker inchangé (MNG), **nouvel ISIN `MA0000012866`** (ancien `MA0000011058` radié).
  - **ISIN_MAP mis à jour** — critique : sans ça la source live pointe sur le titre radié.
  - **Ajustement split sur toutes les couches** (prix ÷10, volumes ×10, ratios/RSI/stoch et
    capitalisation INCHANGÉS) : `candles/MNG.json` (771), `historical_data.json` (indicateurs +
    candles), `fallback_data.json` (price/eps/dps ÷10, PE/cap inchangés), `static_fallback.json`
    (13060→1306), `data.json` (scores bvc/v53 et ratios INTACTS — R8), `fondamentaux.json`
    (bpa_2026 822.2→82.22, dps_2026 30→3.0). `idbourse_dataplus.json` non touché (ratios invariants).
  - Le run pipeline du 27/07 avait raté le split (ancien ISIN → prix 12500 pré-split). Valeurs du jour
    recalées sur le réel post-split ~**1369 DH** (+9,5% en séance) ; candle 27/07 o=1250/c=1369.
  - Nom d'affichage gardé "**Managem**" (règle IDBourse, cf. Sothema VN10 retiré).
  - **⚠️ Après 1er run sur le nouvel ISIN** : vérifier que le live renvoie ~1369 et que le pipeline
    ne re-télécharge pas des candles déjà split-ajustées (risque double ÷10 — historique bvcscrap par NOM).

### 2026-06-29

- **Étape 4 (`fetch_financials`) désactivée** dans `pipeline/collect_financial_data.py`.
  Cause : scraping d'articles Médias24 (jusqu'à 20 req/ticker, ~400s pire cas) → timeout
  GitHub Actions 20 min systématique. La fonction n'avait jamais retourné de données
  (CA={}, RN={} sur 19/19 tickers) et n'est consommée ni par `to_legacy_format()` ni par
  `fond_score.py`. Résultat : pipeline passe en **3 min 29** ✅

- **CONSTAT — scrapers fondamentaux** : Médias24 API et casabourse.ma échouent
  systématiquement depuis l'IP GitHub Actions. Toutes les valeurs PE/BPA/DIV viennent
  de `fallback_data.json` (données statiques historiques, cohérentes mais non fraîches).
  **Prochain chantier prioritaire** : fiabiliser les sources fondamentales
  (proxy dédié ? autre IP ? source structurée type API officielle BVC/AMMC ?).

- **Crash rendu corrigé** (`toFixed` sur undefined) : `to_legacy_format()` n'émettait pas
  `delta`, utilisait `volume` au lieu de `vol` et `win_rate` au lieu de `win`. `mergeLive`
  écrasait les valeurs STATIC avec `undefined`. Trois corrections : pipeline émet `delta/vol/win`,
  `mergeLive` filtre les `undefined` avant spread, composant `Delta` null-safe. Terminal
  s'affiche correctement ✅

- **Reste à faire** :
  - 5 titres stale (RDS, RIS, SMI, SOT, SRM) — IDBourse + Médias24 ne les retournent
    pas depuis GitHub Actions, cause inconnue (nom différent dans le batch ? ISIN filtré ?)
  - Expansion 77 titres — à traiter dans une session dédiée avec refonte du timeout
    (découpage par batch ou parallélisme ProcessPool)

### 2026-07-02

- **IDBourse fait autorité pour noms + mapping tickers** (décision Abd Moutalib).
  En cas d'anomalie nom/ticker entre notre moteur historique et IDBourse, **IDBourse prime**.
  - **Nouveau `IDB_TICKER_MAP`** dans `bvc_config.py` : table officielle NOTRE ticker → ticker IDBourse
    (73 valeurs, depuis l'export DATA+). Inversions critiques figées : IDB `SNA`=Stokvis→notre `STK`,
    IDB `SID`=Sonasid→notre `SNA`, IDB `SBM`=Bs.Maroc→notre `SBS`.
  - **19 noms `COMPANY_NAMES` corrigés** sur les noms officiels IDBourse. Principaux :
    CMT→Minière Touissit, SBS→Société des Boissons du Maroc (résout l'ambiguïté SBM/Super Céréales),
    SRM→Réalisations Mécaniques, STK Stockvis→**Stokvis** (orthographe IDBourse), SOT→Sothema (drop VN10),
    MSA→Sodep-Marsa Maroc, ADH→Douja Prom Addoha, TMA→TotalEnergies Marketing Maroc, S2M→S.M Monétique.
  - **2 exceptions conservées** (troncatures du screener, pas des anomalies) : CDM=Crédit du Maroc,
    EQD=Crédit Eqdom (IDBourse affiche juste "CDM"/"EQDOM").
  - **On ne renomme PAS les symboles internes** (AKD, ALU, HAL, SNA…) : casserait ISIN_MAP (R2),
    data.json, frontend, CI et corpus WhatsApp (R1). Le mapping suffit à croiser avec IDBourse.
  - Data source : `pipeline/idbourse_dataplus.json` (fondamentaux forward : PER 26e/27e, D/Y, ROE/ROA, P/B, marge nette).
  - **Validation croisée page publique `idbourse.com/masi`** (PDF 02/07/2026) : les 19 noms confirmés
    à 100 %, dont `S2M`="S.M Monétique" (était incertain → confirmé). Cette page est **publique**
    (contrairement à DATA+) → piste de source de données pour le pipeline (prix live + noms officiels).
  - **BAL, REB, ZLD sans ticker IDBourse** (colonne "-" sur /masi), **TIM absente** du listing →
    laissées telles quelles, jamais de ticker IDBourse forcé. Règle : société sans abréviation IDBourse = inchangée.

- **Swap ISIN SAF/SLM corrigé** (source BVC officiel, fiches instruments) :
  - `SAF` (Sanlam Maroc) pointait sur `MA0000011744` = ISIN de **Salafin** → affichait 430 DH
    (prix Salafin) au lieu de ~2990 DH. Corrigé → `MA0000012007` (Sanlam, 4 116 874 actions, IPO 21/11/2010).
  - `SLM` (Salafin) : `MA0000011611` (introuvable sur BVC) → `MA0000011744` (Salafin officiel, IPO 16/12/2007).
- **static_fallback.json réaligné** sur prix officiels MASI 02/07 (70/79 étaient faux, jusqu'à +2366 %).
  Les fiches `casablanca-bourse.com/en/live-market/instruments/<IDB_TICKER>` sont **publiques et scrapables**
  (ISIN + prix + capitalisation officiels) → source idéale pour un ré-audit ISIN complet des 77.

### 2026-07-01

- **Terminal blindé — helper `fmt()` null-safe** : ajout de `const fmt=(n,d=2)=>n==null||!isFinite(n)?"—":(+n).toFixed(d)`
  dans les ATOMS (index.html:562). Appliqué à 9 appels `.toFixed()` non gardés :
  `r.bvc`, `r.v53`, `displayScore` (screener + detail), `masi.chg` (header), plus
  les affichages `r.win` et `r.alpha` convertis en ternaires null-safe (→ "—" si absent).
  Couvre : null, undefined, NaN, Infinity. Commit : `316b02a`.

- **À investiguer** : `win` et `alpha` affichent souvent "—" pour certains tickers →
  `sm.get("win_rate_6m")` et `sm.get("alpha_12m")` retournent None depuis GitHub Actions.
  Cause liée au chantier sources Smart Money (même IP bloquée que pour les fondamentaux).
  À traiter dans la session dédiée aux sources GitHub Actions.

- **Audit ISIN complet (77 tickers) + 4 corrections MASI1** (commit `a43d09e`) :
  - **Cause des ISIN faux** : saisie manuelle sans validation croisée. Les ISINs erronés
    ressemblent à des instruments temporaires (DPS/BSA lors d'augmentations de capital)
    copiés à la place de l'ISIN de l'action permanente.
  - **4 ISIN corrigés** (validés Médias24 ✅) :
    - RIS `MA0000011140` → `MA0000011462` (Risma P, 334.60 DH)
    - RDS `MA0000012130` → `MA0000012239` (Res.Dar Saada, 173.00 DH)
    - SMI `MA0000011041` → `MA0000010068` (SMI P, 6149.00 DH — fallback était 9372, erreur +52%)
    - SRM `MA0000011538` → `MA0000011595` (SRM P, 466.95 DH)
  - **3 fallback critiques mis à jour** (`pipeline/fallback_data.json`) :
    - SMI : 9372→6149 DH (ratios recalculés, EPS 253 inchangé)
    - AKD : 628→1172 DH (+87% — pe/pb nullifiés, vérifier si split ou appréciation)
    - SNA : 568→1984 DH (+249% — tous ratios nullifiés, probablement opération sur titres)
  - **⚠️ STR ISIN dupliqué** : `MA0000011942` est l'ISIN d'Ennakl (ENK). STR affiche
    silencieusement le prix d'Ennakl (~54 DH) au lieu de STROC Industrie. ISIN correct
    de STROC à chercher (probablement `MA0000012056` dans Médias24). À corriger séparément.
  - **SOT absent Médias24** : `MA0000012833` introuvable dans le référentiel Médias24 (75 stocks).
    Piste : `yfinance SOT.CS`. À investiguer.
  - **ZLD ISIN inconnu** : `MA0000011124` absent Médias24 ; Zellidja P → `MA0000010571`.
    Non prioritaire (ZLD hors TICKERS_ACTIFS).
