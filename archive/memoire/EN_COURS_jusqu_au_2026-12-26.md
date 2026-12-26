# En cours

## ⚠️ EN ATTENTE — ne pas oublier

**Demande à GitHub Support** : purger `refs/pull/8/head` et
`refs/pull/9/head`, qui exposent encore 2 013 personnes et 588 numéros de
téléphone (catégorie « Removing sensitive data »). Tout le reste est
nettoyé. Détail : `.claude/memory/INCIDENT_VIE_PRIVEE.md`.

⚠️ **Ne pas rouvrir de pull request depuis une branche portant l'ancien
historique** — cela recréerait une référence exposée.

# En cours — à lire au démarrage de chaque session

## ▶ 26/12/2026 — Réparations d'après l'audit indépendant (une PR par lot)

Rapport lu en entier ; il n'est pas à relire, chaque anomalie est ci-dessous.

| Anomalie du rapport | PR | État | Test d'acceptation |
|---|---|---|---|
| M1 score en retard d'une semaine, anciens cours à l'accueil | #484, #485 | fait | vendredi 22 h : semaine = ce vendredi |
| M2 dettes sans date dans les alertes | #487 | fait | `test_dette_recente.py` |
| M3, Mi5 actualités mal rattachées, caractères codés | #486 | fait | `test_rattachement_actualites.py` |
| Mo2 MASI et ratios recoupés | #488 | fait | `test_recoupements.py` |
| Mo2 83 clôtures contre le site de la Bourse chaque soir | — | **à faire** (site en panne 502 le 26/12) | alerte au-delà de 3 écarts |
| Mo3 versions figées | #487, #488, #490 | fait | `test_complements_audit_2612.py` |
| Mo4 liens par titre, adresse changée à la main | #485, #490 | fait | idem |
| Mo5 5/5 sans PER ni P/B (STK, NRJ, LPH) | #490 | fait, ratios à calculer | 5/5 exige un PER ou un P/B |
| Mo6 réserves périmées (BCP, Bank of Africa) | #489 | fait | `test_reserves_perimees_2612.py` |
| Mo7, Mo8 peu échangé, séance manquante | #487 | fait | `test_ecran_lot4_2612.py` |
| Mi3 cours qui bouge sans volume | #490, #492 | 26 cas sur 36 = dividendes détachés, contrôle corrigé ; **10 séances de Zellidja à vérifier** (site de la Bourse) | `test_erreurs_visibles.py` |
| Mi4 période du graphique MASI | #490 | fait | `test_complements_audit_2612.py` |
| Mi9 libellé d'assureur | #485 | fait | — |
| Mi12 parenthèses du coût du risque | #490 | fait | `test_recoupements.py` |
| Mi2 période réelle de la MA20, Mi6 réserve sur le PER d'IAM, Mi7 textes de 11 px au moins, Mi8 bloc MASI replié hors accueil | #491 | fait | `test_lisibilite_2612.py` |
| Mi10 erreurs avalées | #492 | fait pour `except Exception` + `pass`/`continue` (29 cas) | `test_erreurs_visibles.py` |
| Mi11 module temps réel | — | laissé en place, coupé (décision du 11/10/2026) ; README et source : faits | — |
| Mo1 stabilité du score | — | lot 6, réservé (R8) : étude et mesure faites, `docs/ETUDE_STABILITE_SCORE_2612.md` | ≤ 5 titres à ±10 points pour ±1 % |
| Mi1 PER et rang au capital actuel, prévisions de juillet | #493 | PR à montrer avant mise en ligne | `test_per_capital_actuel.py`, `test_audit_arithmetique.py` |
| Mi1 ROE d'Ennakl dans le score | — | réservé à Abd Moutalib : effet à mesurer | — |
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

## ▶ 01/12/2026 — Label'Vie (LBV) → Label Vie Groupe (LBG), calendrier daté

Avis AV-2026-147, prospectus VI/EM/035/2026 (pièces : `datasets/pieces/LBV/`).
- **04/12** : suspension de LBV (`SUSPENSIONS`, branche `registre/lbv-suspension`).
  ✅ Fait le 04/12 : cours d'admission 5 019,00 MAD (avis AV-2026-149, et non
  5 018,75 = 3 650 × 11/8) → `INTRODUCTIONS["LBG"]["prix"]` (#397) ; clôture du
  03/12, 3 650 pour 1 317 titres, recoupée au bulletin de la cote n° 224 →
  `dernier_cours_cote` (#400).
- **15/12** : radiation de LBV, première cotation de LBG (ISIN MA0000012908) —
  bascule PAR LA DATE (`CONVERSIONS`, `univers_au`), branche
  `registre/lbv-vers-label-vie-groupe`. Ce jour-là : vérifier le code de LBG
  dans la charge utile CDG (et IDBourse), le nombre de titres retenu par la
  Bourse (2 225 131 au capital, 1 056 736 admis), puis régénérer les figures
  publiées. Historique de LBV NON rattaché à LBG (R11/R8, décision à Abd).
- ▶ **ACTION DU MARDI 15/12** (relecture de #397, 08/12) — les codes de LBG
  chez CDG et chez IDBourse ne sont PAS vérifiés (`IDB_TICKER_MAP["LBG"] =
  "LBG"` est le ticker de l'avis, pas un relevé de charge utile) :
  1. au premier passage du moteur du 15/12, relever le code de LBG dans la
     charge utile CDG et dans celle d'IDBourse ; si l'un diffère de « LBG »,
     corriger `IDB_TICKER_MAP` (PR, R2 non concernée) ;
  2. régénérer `datasets/figures_publiees.json` (`pipeline/figures_publiees.py`) ;
  3. ajouter LBG à `pipeline/ticker_aliases.py` (alias d'actualités : « label
     vie groupe », à côté de ceux de LBV).
  ✅ **15/12, bilan** : les passages du jour ont TOUS été refusés par la garde
  (12h11 → 18h55) — six tests relisaient l'univers d'avant la bascule (table
  STATIC du front, archives T3 et prévisions de LBV, pilote du test de bascule
  servant LBG depuis data.json, test interdisant toute série LBG). Corrigé
  (branche `fix/bascule-lbg-15-12`) : un titre RADIÉ garde ses archives
  (`VALEURS_RADIEES`) ; la série LBG est admise si elle commence le 15/12 ;
  LBG a son entrée de prévisions, relevée sur le prospectus de fusion
  (p. 611-613, business plan 2030BP) — celles de Label'Vie restent sous LBV.
  CDG sert LBG sous le code « LBG » — établi indirectement : une bougie LBG a
  été écrite le 15/12, ce que seule une ligne CDG (ou BMCE appariée sur la
  table CDG) permet ; charge utile non relue. Restent : le code
  IDBourse (non observé), les alias d'actualités (générateur à relancer).
  Rappels : plafond ±20 % du mardi 15 au LUNDI 21/12 (5 séances), ±10 % à
  partir du 22/12 ; variation du 15/12 calculée sur le cours d'admission
  5 019 (`reference_d_admission`) ; Score BVC NON_CALCULABLE le 15/12 (semaine
  close au 11/12, aucune séance de LBG) — comportement attendu, pas une panne.

## ▶ ÉTAT AU 11/11/2026, 13h45 — LIRE EN PREMIER

**Fusionné du 09 au 11/11** : #333 (test des gaps : deux passages du soir
refusés le 09/11), #334 (fiche : cartes « Dernier semestre » et « À savoir »),
#335 (états financiers sur 10 ans, lot 1 : ATW, IAM, ADI, LHM, MNG — données
seulement, `datasets/etats_financiers/`), #336 (BPA et nombre d'actions
corrigés sur pièce : T2S, HAL, RIS, BOA, arrondis).

**En cours** :
- carte « États financiers » de la fiche, branche `vitrine/fiche-etats-financiers`
  (fichiers compacts `datasets/etats_publies/`, chargés à l'ouverture de la fiche) ;
- états financiers des 14 autres valeurs du MASI 1, au format du lot 1 — par
  la méthode du skill `releve-etats-financiers`, PAS en partant d'un screener.

**À faire, dans l'ordre** :
1. élargir `pipeline/file_attente_comptes.py` à tout type de publication
   (indicateurs trimestriels, semestriels, annuels) et aux fichiers
   `datasets/etats_financiers/` ; la file ne connaît aujourd'hui que le S1 2026
   (9 indicateurs du T3 déposés depuis le 15/10, non suivis) ;
2. tâche planifiée du soir : file non vide ⇒ lecture par `lecteur-comptes`,
   contre-vérification par `verificateur-finance`, PR ouverte, JAMAIS fusionnée
   sans relecture ;
3. BOA : rétro-ajustement de la série (bloc ci-dessous).

**Règles de conduite fixées le 11/11** (vidéo « Claude 2.0 » transmise par
Abd Moutalib, comparée à notre pratique) :
- chaque chantier confié à un agent porte une **définition de terminé**
  vérifiable (fichiers, tests, contrôle) écrite dans la consigne ;
- **deux chantiers en parallèle au plus**, jamais deux sur les mêmes fichiers ;
  un agent n'écrit jamais dans le dépôt principal, seulement dans son arbre ;
- **modèle selon la tâche** : relevé et extraction sur le modèle courant,
  contre-vérification et relecture sur le modèle le plus solide ; la limite
  d'usage a coupé les agents quatre fois entre le 09 et le 11/11 ;
- **toute erreur trouvée devient une consigne** : famille dans `ERRORS.md`,
  piège dans le skill concerné, le jour même.

## ▶ 10/11/2026 — BOA : série de cours à rétro-ajuster (lot à part)

Attribution gratuite d'1 action pour 43, droit détaché le **22/10/2026** (Bourse de
Casablanca, avis AV-2026-131 du 15/10 et AV-2026-136 du 29/10 ; sha256 dans
`datasets/pieces/BOA/index.json`). Fait le 09-10/11 (branche
`donnees/corrections-ms-screener`) : BPA 16,92 / 17,94, dividende 4,886, 225 404 715
actions. **Reste** : inscrire `SPLITS["BOA"]` (ratio 225 404 715 ÷ 220 281 881) ET
ajuster `pipeline/candles/BOA.json` ensemble, `montant_ajuste_split` de
`dividendes_bvc.json`, rafraîchir `datasets/bourse_emetteurs.json` (capitalisation
encore sur 220 281 881), puis régénérer les artefacts publiés touchés — mesuré :
RSI et Score BVC de BOA, figures publiées traversant le 22/10, comblement des gaps
(712 → 711 événements). Les avis de la Bourse se lisent avec Playwright
(`/marches-produits/avis-et-instructions/avis`), pas avec curl (TLS).
⚠️ L'attribution de 2025 (1 pour 48) n'est pas déclarée non plus : date de
détachement non lue.

## ▶ 28-29/10/2026 — le NLP est SUPPRIMÉ

Décision d'Abd Moutalib du 28/10 : « supprimer le corpus et tout ce qui est
NLP ». Fusionné : #312 (écran, `data.json`), #314 (moteur, smart money,
sentiment des actualités, `sync_sentiment.py`), #316 (`whatsapp_analysis/`,
`requirements_nlp.txt`, archives NLP). L'agent `analyste-nlp` est retiré. La
note publiée ne compte que deux piliers : base Fond 72,22 % · Tech 27,78 % à
toute heure depuis le 03/11 (PR #319 ; 65,28 / 34,72 en séance du 25/09 au
02/11), modulée par titre. Toute mention du
corpus, du pilier NLP ou de `whatsapp_analysis/` plus bas dans ce fichier
est de l'HISTOIRE.

## ▶ ÉTAT AU 07/10/2026, 10h50 — LIRE EN PREMIER

**Fait du 04 au 07/10** (PR #189 → #212, toutes fusionnées, aucune ouverte) :
- Comptes : CIH, JET, M2M, T2S intégrés ; BPA 2025 de JET rectifié (104,21 → 73,39) ;
  SOT, HPS, TQA corrigés sur pièce ; plus aucun BPA de source tierce ; IBM inscrit
  dans `bvc_config.SANS_COMPTES` (aucun compte depuis 2023).
- Confiance : les 2 points du corpus gelé remplacés par « comptes déposés » et
  « liquidité » (rupture de série au 06/10).
- Affichage : plus aucun mot d'action (couleurs selon la note), guide « Comment
  lire l'écran », onglet POIDS à jour, chiffres non vérifiés étiquetés, Fibonacci
  façon TradingView, 10 corrections design (agent `designer-vitrine`).
- Moteur : volume global = somme des fiches quand l'indice CDG retarde (#212) ;
  complétion du volume de la veille ; essai à blanc sans écriture.
- Statistiques : fréquences techniques avec IC de Wilson (source unique
  `datasets/frequences_publiees.json`), backtest reproductible en une commande.
- **Vision Produit** (CLAUDE.md, en tête) : pas de prédiction, des fréquences
  observées. Ne plus juger la note sur sa « prédictivité ».

**Reste ouvert, par ordre :**
1. Canal de retour des testeurs : attend le choix d'Abd (WhatsApp, formulaire ou email).
2. Design, lot 2 : CLS résiduel ~0,10, tableau +17 px à 360 px.
   (`localStorage` refusé → « Erreur de rendu » : corrigé le 07/10,
   `lsLire`/`lsEcrire`, garde-fou `tests/test_stockage_refuse.py`.)
3. Statistiques FONDAMENTALES (« titres à PER bas… : X % gagnants, n cas ») : exigent
   l'historique des bénéfices 2022-2025 avec dates de dépôt (lecteur-comptes,
   20 plus grosses capitalisations = 82,8 % du marché), puis le PER de la place
   point par point, recoupé avec l'AMMC (RSF 2025 : 21,7x fin 2024, 20x fin 2025,
   moyenne 5 ans 22,13x).
4. Décisions R8 en attente : `compute_fond_score` lit encore la saisie manuelle
   (ROIC, croissance) faute de ratio calculé ; P/B sur fonds propres du 30/06
   pour les 30 autres titres (fait pour TQA seulement).
5. cron-job.org lance un run par heure (« :55 ») : consomme le quota Pages ; réglage
   sur le compte d'Abd.

> Mis à jour le **31/08/2026, 20h00 Casablanca** (lundi soir, après clôture).
> Ce fichier est court par construction. Ce qui est terminé en sort et va dans
> le journal du CLAUDE.md ; ce qui est appris va dans LEARNINGS.md.

---

## ✅ TRANCHÉ LE 30/09/2026 (accord d'Abd Moutalib) — malus figés gelés, alertes expliquées

« Red flags » et « Upside négatif » ne pèsent plus sur la note. Les alertes
sont CALCULÉES (`detecter_alertes`, seuils du détecteur d'origine v5.1) et
affichées au clic avec raison, chiffre, seuil, source et date ; 38 titres
évaluables, 42 « non évaluables ». Plus aucun bonus/malus actif dans la
note. `SCORE_VERSION` = v5.3-sans-malus-figes-2026-09-30.
Effet (exécution à blanc) : MSA +0,20, ADH +0,30, SNA +0,30 (→ SURVEILLER),
SRM +0,60, RDS +0,60 (→ ÉVITER). Historique : les 90 observations pénalisées
avaient un alpha moyen de +0,87 % contre +0,84 % pour l'ensemble.
Reste : les objectifs bear/base/bull et l'upside AFFICHÉS viennent encore
de FOND_DATA — à recalculer ou retirer.

### (constat d'origine)

Les seuls bonus/malus encore actifs dans `compute_v53()` — « Red flags » et
« Upside négatif » — lisent `FOND_DATA`, une table d'objectifs et de
drapeaux ÉCRITE EN DUR : `upside` n'est jamais recalculé (MSA : −13, saisi),
et 25 objectifs « base » sur 60 sont sous le cours du 29/09. `_objectifs()`
écarte les plus absurdes (facteur 2) ; depuis le 30/09 la note lit l'upside
PUBLIÉ, donc filtré — SNA n'est plus pénalisé sur un objectif de 540 DH pour
un cours de 1 850. Mais le reste de la table est figé.
Options : recalculer les objectifs depuis les fondamentaux (BPA 12 mois ×
PER de référence), ou geler ces deux malus comme ceux du corpus. Mesurer,
puis demander l'accord (R8), puis changer `SCORE_VERSION`.

⚠️ Leçon (R12) : le contrôle historique de la PR #114 lisait l'upside PUBLIÉ,
le moteur l'upside BRUT. La mesure et le code ne regardaient pas la même
variable ; une exécution à blanc complète l'a montré. En faire une étape
systématique avant toute PR qui change une note.

## ✅ TRANCHÉ LE 29/09/2026 (accord d'Abd Moutalib) — la note figée ne compte plus

La condition de la pénalité lit désormais la note calculée avant bonus ;
`BVC_SCORES_BASE` est archivée, `SCORE_VERSION` = v5.3-sans-note-figee-2026-09-29.
Historique mesuré : 19 décisions différentes sur 164 (toutes RIS), 0 palier.
Ce qui suit est le constat d'origine, gardé pour la trace.

### (constat) la note figée entrait encore dans le calcul

Le score canonique est en place : `bvc`, `delta` et `sigBvc` ne sont plus ni
publiés ni affichés, `score_version` accompagne chaque note
(`bvc_config.SCORE_VERSION`) et chaque séance de `score_history.json`.

⚠️ **Il reste UN usage de la note figée du 03/06** (`BVC_SCORES_BASE`) : la
pénalité « Upside négatif −0,20 » de `compute_v53()` ne joue que si cette note
vaut ≥ 5,5. Mesuré le 29/09 : elle frappe MSA (upside −13 %) et épargne RIS
(−20 %), CSR (−15 %), RDS (−38 %), notés sous 5,5 en juin. Une table de juin
décide donc qui est pénalisé. La retirer change des notes : mesurer, puis
demander l'accord d'Abd Moutalib (R8), et changer `SCORE_VERSION`.

## ⚠️ EN ATTENTE — le jeton du déclencheur externe

**Date d'expiration à noter ici dès la création du jeton fine-grained**, avec
un rappel un mois avant.

Le jour où il expire, le déclenchement cesse **sans bruit** : cron-job.org
reçoit un `401`, GitHub ne lance rien, le bulletin porte la veille. C'est la
panne du 23/09 à nouveau, mais silencieuse.

Parade indispensable : activer les **notifications d'échec** de cron-job.org.
C'est la seule alerte qui vienne du bon côté — elle part même si GitHub ne
fait rien. Procédure complète : `docs/DECLENCHEUR_EXTERNE.md`.

  - [ ] jeton créé le ………, expire le ………
  - [ ] tâche « run de clôture » — `45 15 * * 1-5` UTC
  - [ ] tâche « contrôle de séance » — `30 18 * * 1-5` UTC
  - [ ] notifications d'échec activées
  - [ ] premier déclenchement vérifié dans l'onglet Actions

---

## ✅ EN PLACE LE 29/09/2026 — déclencheur externe via cron-job.org

Installé par Abd Moutalib depuis son téléphone, après échec de la voie
Cloudflare : l'éditeur de code du Worker **refuse le collage sur iPhone**.
cron-job.org n'a que des champs de formulaire, et le collage y fonctionne.

  - tâche **« BVC séance »** : `45 9-15,18 * * 1-5`, fuseau `Africa/Casablanca`
    → 9h45, 10h45 … 15h45 (le run de clôture) et **18h45** (filet) ;
  - `POST https://api.github.com/repos/abdmoutalib207-lang/-bvc-analyzer/actions/workflows/update_bvc.yml/dispatches`,
    corps `{"ref":"main"}`, en-têtes `Accept`, `Content-Type`, `Authorization` ;
  - **test de fonctionnement : 204**, run `workflow_dispatch` n° 3928 vu dans
    Actions à 13h35 UTC ;
  - la réponse GitHub donne l'expiration exacte : **2026-12-25 21:59:20 UTC**.

⚠️ **Le jeton est un jeton CLASSIQUE à portée `repo`** (en-tête
`X-OAuth-Scopes: repo`) : lecture et écriture sur tout le code. Au
renouvellement, le remplacer par un jeton fine-grained limité à ce dépôt,
permission Actions seule.

⚠️ **Pas d'alerte automatique** tant que « Notify on failure » n'est pas
coché dans cron-job.org — conseillé à Abd le 29/09, non vérifié.

Un Worker Cloudflare `bvc-declencheur` existe, resté en « Hello World » : il
ne fait rien, sans cron ni secret. Inoffensif ; à supprimer ou à finir depuis
un ordinateur.

### Ancienne consigne Cloudflare, conservée pour mémoire

**Date d'expiration à noter ici dès la création du jeton**, avec un rappel un
mois avant.

Le jour où il expire, tout s'arrête **sans bruit** : Cloudflare reçoit un
`401`, GitHub ne lance rien, et — c'est le pire — **l'alerte ne peut pas être
ouverte non plus, puisqu'elle passe par le même jeton**. La panne du 23/09
reviendrait, silencieuse.

Procédure complète : `declencheur/README.md`.

  - [x] **jeton créé par Abd Moutalib le 26/09/2026 à 22h, valable 90 jours
        → expire le 25/12/2026.** Rappel à lui faire vers le **25/11/2026**.
        (Une première version de cette ligne datait la création du 29/09 :
        supposée, pas demandée — corrigée sur sa parole.) ⚠️ La VALEUR ne transite jamais ici ni
        dans la conversation : il la pose lui-même dans Cloudflare.
  - [ ] secret `GITHUB_TOKEN` posé dans Cloudflare (type *Secret*, pas *Text*)
  - [ ] cron `45 15 * * 1-5` — déclenche le run de clôture
  - [ ] cron `50 15 * * 1-5` — vérifie qu'il est parti, alerte sinon
  - [ ] premier déclenchement vu dans l'onglet Actions

⚠️ **29/09 : aucun run d'`update_bvc` ce matin** — ni le cron de 09h40, ni
les rattrapages de :25/:55 (dernier run : 28/09 23h06 UTC). Lancé à la main
à 10h37. Le déclencheur Cloudflare ne couvre que la CLÔTURE : le matin repose
entièrement sur les crons GitHub.

⚠️ Les crons GitHub sont **gardés tels quels**, et ce n'est pas de la
négligence : peu fiables, mais indépendants du jeton et de Cloudflare. Deux
mécanismes qui ne tombent pas ensemble valent mieux qu'un seul, meilleur.

---

## ✅ TRANCHÉ LE 25/09/2026 — NLP ou AlphaBourse : la question était mal posée

**La réponse d'Abd Moutalib : redistribuer les 28 %, historiser, et faire le
briefing.** Les trois sont faits et poussés sur `fix/interface-moteur`.

### ⚠️ L'erreur de catégorie qu'il fallait lever d'abord

« Continuer avec le NLP ou switcher vers la logique d'AlphaBourse » suppose que
les deux sont interchangeables. **Ils ne le sont pas :**

  · le pilier NLP produit **une note PAR TITRE** — 80 valeurs par séance ;
  · la largeur de marché et le briefing produisent **une valeur pour le
    marché entier** — 1 par séance.

Mettre la seconde à la place de la première ne classerait rien : elle ne dit
pas que Cosumar est plus attractive que Managem, elle dit que la séance a été
mauvaise pour tout le monde. Ce sont deux étages, pas deux options.

### Ce que la mesure a établi

Le pilier NLP était **inerte**, et c'est mesuré, pas supposé :

    corpus arrêté au 02/07/2026 → SENTIMENT est une CONSTANTE par titre
    48 titres sur 80 à la valeur exactement neutre (5,00)
    amplitude 4,32 → 5,64, soit 0,37 POINT SUR 10 pour 28 % de poids
    le sentiment d'actualités ne déplace que 5 titres sur 80

    backtest, 13 jours, 194 observations à 5 séances :
      corrélation à l'alpha    +0,0774  →  +0,0752
      écart décile haut/bas     +3,22 %  →  +3,22 %   (identique)

**La redistribution n'améliore pas le score, elle le rend sincère.** C'est la
seule chose qu'on peut en dire, et c'est ce qui est écrit dans R8.

### ⚠️ Ce qui N'EST PAS réglé — ne pas le croire fait

1. **Les bonus NLP subsistaient** (retirés par le gel du 29/09, supprimés du
   code le 28-29/10). Relevé du 25/09 : seul « Conv baissière
   +0,15 » se déclenche, sur 35 titres — et `nlp_bull` n'y étant jamais vrai,
   il ne teste EN FAIT que le score BVC. Smart Money, Contrarian, Hype spike :
   **zéro occurrence sur 80 titres**. Et `conv` vaut « DIVERGE » sur **80/80**,
   une constante affichée comme une mesure. **Chantier suivant.**
2. **La largeur de marché n'est PAS évaluable.** Une séance d'historique au
   24/09. Le journal l'apparie désormais chaque jour ; la question « a-t-elle
   une valeur prédictive ? » devient mesurable **vers fin octobre**, pas avant.
   Ne pas la brancher dans le score d'ici là.

### Ce que le journal des scores change

`pipeline/score_history.py` — écrit chaque séance ce qu'une mesure future
réclamera. **Il ne sert à rien aujourd'hui, c'est sa raison d'être.**

⚠️ Le prix de son absence a été payé le jour même : la décision sur le pilier
NLP n'a pu s'appuyer que sur **13 jours** là où 87 jours de `v53` existaient,
parce que `score_fond` n'est publié que depuis le 12/09 et que le backtest ne
peut déterrer que ce qui avait été enterré.

### Effet visible sur la livraison

**6 signaux sur 80 changent de palier**, tous vers le haut : IAM, ATW, CIH,
LHM, GAZ (SURVEILLER → ACHETER) et IBM (ATTENDRE → SURVEILLER). Des dossiers à
fondamentaux solides que le pilier neutre à 5,0 diluait. Écart de note −0,49 à
+0,79 point, médiane 0,17. Les notes restent dans [0, 10].

---

## État au 23/09/2026 — ce qui vient d'être fait, et ce qui reste

> Objectif donné par Abd Moutalib : **un moteur stable, sans erreur dans le
> passé, et qu'on n'y revienne plus.** Traité par priorité.

### ✅ L'heure — le Maroc est passé à UTC+0 le 20/09 (PR #74, fusionnée)

Le cron « 15h45 » tombait à **14h45 locales, 45 min AVANT la clôture** : il
aurait figé la séance comme le 21/09. `DECALAGES_MAROC` dans `bvc_config.py`
porte désormais chaque décret avec sa source, entrées Ramadan comprises —
sans elles la même panne revient chaque année.

⚠️ **J'avais inscrit l'erreur moi-même la veille** : deux tests échouaient en
CI avec une heure d'écart, j'en ai conclu que le runner avait une base de
fuseaux périmée et j'ai forcé UTC+1 en dur. Le runner était à jour, moi non.

### ✅ Le volume n'était pas un volume (PR #75)

Trois défauts, pas un — voir ERRORS.md famille 18 :
13 636 volumes en dirhams · 3 019 volumes valant le COURS · **534 clôtures
fausses** (18/06→06/08, R1) · 842 séances absentes.

- **La cause est fermée** : `pipeline/volume_titres.py`, branché aux quatre
  points d'appel, dont un que mon relevé manuel avait oublié et que le test a
  trouvé.
- **18 séries reprises** sur l'export de l'opérateur (lots 1 et 2).

### ✅ Aussi fait le 23/09

- **Les 27 exports sont tous instruits** (#75, #76) : 39 titres sur 80 sourcés
  sur l'opérateur, 0 sur les quatre défauts.
- **Le run de clôture du 23/09 manquait** (#77) — réparé, recoupé au bulletin :
  **0 écart sur 66**, verdict CONCORDANCE, 13 contrôles sur 13.
- **La bougie fantôme du 30/07 a disparu des 34 titres** (#78, #79), registre
  `SEANCES_SANS_COTATION` + 36 instructions + garde armée.
- **Une PR de pures données ne lançait aucun test** (#76) — le garde-fou
  d'opération de masse ne s'armait pas sur une livraison de séries.

### ⏳ Ce qui reste, dans l'ordre

1. **41 exports à recevoir**, dont **16 MASI 1** — liste et codes de
   téléchargement dans
   `datasets/historiques_candidats/EXPORTS_27/RESTE_A_RECEVOIR.md`.
   ⚠️ Quatre demandent une décision AVANT import : **MNG** (split 10:1 —
   l'export est-il rétro-ajusté ?), **CMT** (reprise après OPA — R11 interdit
   le rétro-ajustement), **CMGP** et **CFGB** (corrections reçues qu'un
   `--complet` aveugle annulerait).
   ⚠️ **HPS** porte la rupture du 06/10/2023 (ratio 0,103) ouverte depuis le
   01/08 : l'export permettra de la constater sur pièce.
2. ⚠️ **Le créneau de 15h45 est un point unique de défaillance — démontré le
   23/09.** Il a sauté, et le terminal a publié des cours de 15h08 pendant une
   heure. Personne ne l'aurait su avant le contrôle de 19h32, soit quatre
   heures après. Aucun correctif de code n'y peut rien : il faut un
   déclencheur externe appelant l'API GitHub. **Décision à prendre.**
3. **655 bougies OHLC incohérentes dans le cache** — voir plus bas ; à
   reprendre à la lumière des séries réimportées, une partie peut avoir
   disparu.
4. **Fondamentaux** : 51/80 sans P/B, saisie manuelle de juin.

### ⚠️ Trois leçons de méthode du 23/09, à ne pas reperdre

- **On branche une garde quand le terrain est nettoyé.** Branchée au premier
  lot, elle purge tout au premier run et rend le découpage illusoire
  (ERRORS famille 20).
- **La suite locale ne lance pas `update_data.py`.** Certains défauts
  n'apparaissent qu'à l'étape CI qui le lance pour de vrai.
- **Un contrôle qui refuse dit souvent ce qu'il faut faire.** Deux fois ce
  jour-là : « écrire l'instruction qui manquait » plutôt qu'élargir
  l'exception, et découper la livraison plutôt que desserrer le seuil.

## 🔔 EN ATTENTE DE FUSION — PR #63, le moteur (19/09/2026)

- [ ] **`fix/bougie-rattrapage-seance-echue` — CI verte, non fusionnée.**
  Le moteur publie de nouveau `data.json` (séance du 18/09, 79 titres) depuis
  le 19/09 15h04, mais **les chandelles s'arrêtent au 16/09**. La PR ouvre la
  porte de rattrapage, crée l'entrée de cache manquante de T2S, et répare deux
  tests qui auraient rebloqué la publication lundi.
  - ⚠️ **Sans cette fusion, la séance du 18/09 reste sans bougie**, et le
    contrôle quotidien continue d'échouer chaque soir.
  - Mesuré : 65 tickers rattrapés, invariant OHLC intact, R10 respectée,
    second run idempotent au bit près, `verifier_seance.py` 12/12.

- [ ] **Recoupement du 18/09 au bulletin CDG — non fait.** Les bulletins sont
  déposés à la main ; le dernier sur disque est celui du 16/09. Les clôtures
  concordent avec les prix publiés, mais **le juge de paix externe n'a pas
  parlé**. Déposer le PDF dans `pipeline/bulletins/` puis
  `python pipeline/parse_cdg_bulletin.py <pdf> --verifier 2026-09-18`.

- [ ] **655 bougies OHLC incohérentes dans le cache, 11 titres, 8 MASI 1.**
  Les fichiers de chandelles sont sains ; c'est `historical_data.json` qui n'a
  jamais été re-dérivé après la réparation du 04/09. SGTM affiche un plus-bas
  52 semaines de 508,10 au lieu de 461,95.
  ⚠️ CFGB et CMGP portent des corrections réceptionnées — un `--complet`
  aveugle les annulerait (piège SOT). Passer par `gardien-donnees`.

- [ ] **PR #62 — sa prémisse est inversée.** Elle rattrapait `data.json` depuis
  les chandelles ; depuis le run du 19/09, c'est `data.json` qui est frais et
  les chandelles qui retardent. 81 fichiers, +5 118/−4 013 : la fusionner
  telle quelle ferait reculer `data.json`. À relire avant toute décision.

---

## ✅ MOTEUR REMIS EN MARCHE — 22/09/2026

- [x] **Séance du 21/09 réparée** depuis le bulletin CDG : 56 bougies
  complétées, 8 ajoutées, **68/68 conformes**. Le moteur republie (PR #66).
- [x] **T2S ne disparaîtra plus du cache** — `conserver_orphelins()` + un
  invariant du dépôt qui rouge si une série exploitable perd son entrée.
- [ ] ⚠️ **Le cron reste le premier risque.** Le 21/09 comme le 18/09, la
  séance a été perdue parce que les runs d'après-clôture ont échoué ET que
  personne ne regardait. Le rattrapage existe désormais (bougie manquante ET
  bougie figée), mais il faut toujours un bulletin déposé à la main.
- [ ] **655 bougies OHLC incohérentes dans le cache**, 11 titres dont 8 MASI 1
  — toujours ouvert, voir le bloc ci-dessous.

---

## 🔔 UNE DÉCISION À PRENDRE — reprise de cotation CMT (16/09/2026)

- [ ] **Le registre porte une référence CALCULÉE là où une SOURCÉE existe.**
  `SUSPENSIONS["CMT"][0]["reference_impliquee"]` vaut **2 216,97**, obtenu en
  divisant le cours de reprise du bulletin par sa variation (2 438 ÷ 1,0997).
  La décision AMMC du 15/09, désormais archivée dans `datasets/pieces_ammc/`,
  établit le prix de l'offre à **2 217 MAD exactement**.
  - **La variation publiée est identique** dans les deux cas : +9,97 %. Ce
    changement ne déplacerait aucun chiffre à l'écran.
  - Mais un nombre déduit d'un bulletin n'a pas le même statut qu'un nombre lu
    dans une décision du régulateur. C'est la différence entre « nous pensons »
    et « l'AMMC a fixé ».
  - ⚠️ **Non appliqué** : Abd Moutalib a demandé le 16/09 de ne pas toucher au
    moteur dans ce lot. La correction tient en une ligne de `bvc_config.py` et
    attend son accord.

---

## 🔔 UNE DÉCISION À PRENDRE — la séance fantôme du 30/07/2026

- [ ] **Soixante-sept titres portent une bougie un jour où la Bourse était
  fermée.** Le 30 juillet est la Fête du Trône, et `(7, 30)` figure dans
  `JOURS_FERIES_FIXES` depuis toujours. L'export 3 ans de l'opérateur le
  confirme sans ambiguïté : il liste TOUTES les séances réelles — Dari Couspate
  y figure 629 fois sans le moindre échange — et omet exactement les fériés
  (30/07, 14/08, 20/08, 21/08, 01/05, 11/01).
  - **Pourquoi le garde-fou ne l'a pas vu** : `purger_seance_fantome` juge sur
    une signature statistique — au moins 95 % de clôtures identiques à la
    veille. Seules 26 des 72 bougies du 30/07 recopiaient la veille. Le seuil
    n'a pas été atteint, et la liste de fériés que le projet POSSÈDE n'a jamais
    été confrontée aux chandelles écrites.
  - **Ce qui est déjà fait** : les 5 titres importés le 16/09 (AKD, HAL, MUT,
    TMA, TQA) en sont purgés — leur série est exactement celle de l'opérateur —
    et `tests/test_historiques_importes.py` interdit désormais toute bougie sur
    un férié à date fixe, pour ces cinq titres.
  - **Ce qui reste** : 67 séries. Les purger est une modification de données sur
    67 titres, hors du périmètre d'un import d'historique. ⚠️ **Non appliqué,
    en attente d'arbitrage.**
  - Le correctif durable serait de brancher `JOURS_FERIES_FIXES` sur le
    balayage de `pipeline/seance.py`, à côté de la signature statistique qui,
    elle, attrape les fériés lunaires.

---

## 🔴 LA SOURCE D'HISTORIQUE AUTOMATIQUE EST MORTE (constaté le 17/09/2026)

- [ ] **`BVCscrap` n'interroge pas la Bourse de Casablanca : il interroge
  `medias24.com`**, qui répond **HTTP 403 derrière Cloudflare**. Vérifié en
  direct : `getPriceHistory` et `getMasiHistory` renvoient tous deux la page
  « Just a moment… ».
  - **Conséquence** : seuls les titres pour lesquels Abd Moutalib fournit un
    export Excel ont un historique long. 44 en ont un ; **28 titres sont sous un
    an et 6 n'ont aucune bougie**.
  - **Ce n'est pas une perte** : l'historique git montre une progression
    monotone (CIM : 19 → 41 → 63 → 79). Ces séries sont NÉES courtes le
    10/06/2026 et grossissent d'une séance par jour.
  - ⚠️ **Le workflow `fetch_historical_data` tourne chaque jour ouvré et sortait
    VERT en ne rapatriant rien** — `except ImportError` journalisait
    « BVCscrap non disponible » et continuait. Depuis le 15/09 il échouait
    franchement sur `KeyError: 'refus'` (corrigé le 17/09).
  - **À trancher** : chercher une source d'historique qui tienne (API officielle
    BVC ? accord IDBourse ?), ou assumer que l'historique entre à la main.

---

## 🔔 DETTE CONNUE — anomalies sans source (17/09/2026)

- [ ] **Sept variations hors plafond restent dans les séries publiées**, sur des
  titres sans export Excel : FNB (04/08), IBM (16/07, 29/07, 30/07),
  REB (04/08), ZLD (03/08). Ce sont des bougies à volume nul dont la valeur
  saute. **Aucune source ne peut les corriger** — ni export, ni bulletin
  archivé (les bulletins ne remontent qu'à septembre).
  - ⚠️ **Ne pas les retirer à l'aveugle.** Contrairement à ATL et MRL, rien ne
    prouve qu'elles appartiennent à un autre émetteur : elles sont seulement
    invraisemblables. `datasets/seances_retirees/` exige la preuve, pas le
    soupçon.
  - Elles disparaîtront le jour où ces titres recevront un export 3 ans.

---

## 🔔 ATTENDU DE ABD MOUTALIB

- [ ] **Les trois secrets du bulletin par courriel — ⚠️ LE BULLETIN N'EST
  JAMAIS PARTI.** Relevé le 16/09 : **20 exécutions depuis le 02/09, 20 échecs,
  zéro envoi**. Le bulletin se compose parfaitement à chaque fois ; seul
  l'envoi manque, faute de configuration.
  - À poser dans **Settings → Secrets and variables → Actions → New repository
    secret** :
    `MAIL_TO` (l'adresse destinataire) · `MAIL_USERNAME` (l'adresse Gmail
    expéditrice) · `MAIL_PASSWORD` (un **mot de passe d'application** Google,
    pas le mot de passe du compte).
  - ⚠️ **Ne jamais demander ces valeurs ni les faire transiter par le fil de
    discussion.** Elles se posent directement dans GitHub.
  - Depuis le 16/09, l'absence de configuration ne fait PLUS échouer le
    workflow : elle produisait deux courriels d'alerte par matinée sans rien
    réparer, et noyait les vrais échecs. Le job se termine vert et l'explique
    dans son résumé. **Conséquence : plus rien ne le rappellera tout seul —
    c'est cette ligne-ci qui s'en charge.**

- [ ] **Les 31 exports Excel d'historique** — `data/historique/`. La
  profondeur de nos chandelles est exactement celle de ces exports : 31 titres
  en ont trois ans, 31 autres n'en ont aucun et commencent le jour où la
  collecte a démarré. Liste exacte : `python pipeline/profondeur_historique.py
  --manquants`. Les plus utiles d'abord : CIM, AKD, MUT, SNA, TQA, WAF, TMA,
  STK, DAR, STR.

- [x] ~~**Corpus WhatsApp à jour**~~ — **sans objet** : corpus et NLP
  supprimés les 28-29/10/2026 (décision d'Abd Moutalib, PR #312, #314, #316).
  Ne plus le réclamer. Ce qui suit est l'état au 28/08, conservé pour la trace.
  ⚠️ ÉCHÉANCE DÉPASSÉE à l'époque.
  Annoncé le 28/08 au soir pour « demain », soit le samedi 29/08. Non reçu à ce
  jour. **Le lui rappeler dès le premier échange**, sans insister : c'est un
  week-end, et rien ne bloque tant que l'étape 2 n'a pas commencé.
  - Destination : `whatsapp_analysis/` — les sorties actuelles datent du
    **04/08/2026**, soit 24 jours de retard.
  - Dès réception, passer la main à l'agent `analyste-nlp`.
  - ⚠️ **Pseudonymiser les participants avant tout traitement publié** (CNDP).
    Aucun nom, numéro ou identifiant direct ne doit atteindre un fichier du
    dépôt.
  - Il a aussi évoqué de produire des fenêtres glissantes **3 mois et 6 mois**
    en plus de l'historique complet.

---

## ⚠️ LE DÉCLENCHEMENT — le point faible du produit

- [x] **Le réveil externe se déclenche mais n'agit pas.** Constaté le 31/08 :
  la routine a bien démarré à 9h45, une session a été créée, et **rien ne s'est
  passé**. Cause : son message lui demandait d'utiliser les outils GitHub MCP,
  qu'elle n'a pas, tout en lui interdisant de commiter — elle n'avait donc ni
  moyen d'agir, ni droit d'agir autrement. Silence total, aucune notification.
  - **Correctif remis à Abd Moutalib** : un texte de remplacement à coller dans
    la routine (claude.ai → Routines → « BVC — réveil des robots »), qui ajoute
    une voie B autonome — faire tourner le pipeline soi-même et pousser, avec
    l'autorisation explicite de commiter dans ce cas.
  - ✅ **VÉRIFIÉ le 31/08 à 19h56**, la session déclenchée a rendu son rapport :
    elle a bien une copie du dépôt (clone git) mais **en LECTURE SEULE**.
    `GITHUB_TOKEN` répond 403 « GitHub access to this repository is not enabled
    for this session. Use add_repo to request access with push », aucun outil
    MCP GitHub n'est chargé, et `gh` n'est pas installé.
  - ⚠️ **Ma voie B était donc fausse elle aussi** : elle se terminait par un
    `git push` que la session ne peut pas faire. Le texte de remplacement doit
    commencer par un appel à **`add_repo` avec `access: "push"`**, sans quoi
    aucune des deux voies ne fonctionne.

- ✅ **La redondance du soir a fonctionné dès le premier soir.** Deux runs
  `schedule` le 31/08 — 16h22 et 17h57 UTC — après que les créneaux de 08h40 et
  14h45 aient été sautés. Résultat : **79 titres sur 81 à la séance du jour**,
  publiés sans intervention. La promesse J+1 est tenue pour demain matin.

- ⚠️ **Attention aux inférences causales sur les titres en retard.** Le réveil
  a rapporté « 16 titres bloqués au 28/08, correspond exactement aux 3 jours de
  panne du schedule ». C'était FAUX : ces titres attendaient simplement
  qu'IDBourse rattrape le week-end, comme `veilleur-sources` l'avait diagnostiqué
  à 17h33. IDBourse a rattrapé vers 18h et ils sont passés à 79/81. Un chiffre
  juste peut porter une explication fausse.

- [x] **Redondance du soir posée le 31/08** (dans `update_bvc.yml`).
  Trois créneaux — 18h, 20h, 22h — au lieu d'un. L'observation qui la justifie :
  pour un bulletin J+1, l'échéance est **8h du matin, pas 18h**. Un run qui
  aboutit à 1h du matin publie à temps. Le cron de vendredi 17h UTC est parti
  samedi à 00h47 : il a tenu la promesse malgré 7h de retard.
  Coût nul — un run sans changement de fichier ne commite pas.

- ⚠️ **Le décalage de GitHub n'est plus de 30–50 min mais de 2 à 8 HEURES**, et
  certains crons ne partent pas du tout (lundi 31/08, 08h40 UTC : jamais parti).
  Ne plus se fier à l'heure inscrite dans un cron.

- ⚠️ **La promesse J+1 a été TENUE lundi matin** malgré tout : à 8h, le terminal
  affichait la clôture de vendredi, correctement datée. Ce qui a manqué est le
  rafraîchissement intraday, qui est un confort. Ne pas confondre les deux —
  c'est une erreur d'appréciation commise le 31/08.

## 📋 FEUILLE DE ROUTE — 8 semaines vers un produit stable

L'ordre est délibéré. Ne pas le réordonner sans raison écrite.

1. ~~**Filet de tests**~~ — ✅ **fait le 30/08**. 69 tests, 7 fichiers, moins
   d'une seconde, CI verte au premier run. Trois défauts trouvés en l'écrivant,
   dont un vrai bug (`est_ferie_fixe(None)` levait TypeError).
   ⚠️ Reste découvert et écrit dans `tests/README.md` : la fusion des sources,
   cœur de R3, **n'est pas testable tant qu'elle vit dans `run()`**. C'est
   l'argument de l'étape 5.
2. ~~**Réveiller le NLP** (`analyste-nlp`) — 1 semaine.~~ **Abandonné** :
   pilier ramené à poids nul le 25/09, puis corpus et NLP supprimés les
   28-29/10/2026 (décision d'Abd Moutalib, PR #312, #314, #316).
   (À l'époque : 28 % du score ; 29 titres sur 81 avec un score non nul.)
3. ~~**Mentions légales**~~ — ✅ fait le 28/08 (composant `MentionLegale`).
   ⚠️ Reste à faire relire par un juriste connaissant l'AMMC.
4. **Publier le backtest** (`quant-backtest`) — 3 à 4 jours.
   (Il citait `phase11_backtest.py`, qui testait des stratégies NLP et non la
   note publiée ; supprimé avec `whatsapp_analysis/` le 29/10. Le backtest du
   produit est `pipeline/backtest_reproductible.py`.)
5. **Découper `run()`** — en cours, par tranches.
   ✅ Tranche 1 faite le 31/08 : `fusionner_cotations()` extraite, 12 tests,
   validée sur 4 779 champs sans aucun écart. run() : 768 → 738 lignes.
   🔜 Tranche 2 : la boucle par ticker — c'est elle qui porte les 8 niveaux
   d'imbrication et la chaîne de repli complète (R1 + R3 en même temps).
6. **Accessibilité et mobile** — 3 jours. 1 seul attribut `aria` dans tout le
   frontend (ajouté avec la mention légale).

## ✅ Refermé le 01/09

- **ISIN de Maroc Leasing** — MA0000012270 → **MA0000010035**, validé par
  recoupement arithmétique sur la fiche CDG. Question ouverte depuis le 02/07.
- **Séance du 31/08 recoupée au bulletin CDG** : 70 titres, zéro écart.

## 🧑‍💼 Recrutements humains prioritaires

Les agents couvrent l'exécution ; ces trois rôles couvrent ce qu'un agent ne
peut pas trancher :
- **Juriste AMMC / CNDP** — droit de publier, puis de monétiser.
- ~~**Data scientist NLP**~~ — sans objet depuis le retrait du NLP (28-29/10/2026).
- **Quant** — valider empiriquement la pondération (Fond 72,22 / Tech 27,78
  à toute heure depuis le 03/11 ; 25 / 47 / 28 avant le 25/09), jamais validée
  en elle-même.
