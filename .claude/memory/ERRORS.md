# Erreurs commises — et pourquoi elles se sont produites

> Ce fichier était réclamé par le `CLAUDE.md` depuis le début du projet mais
> n'avait jamais été créé. Il est ouvert le 28/08/2026 et rempli à partir du
> journal des décisions.
>
> **Règle d'usage : une erreur n'entre ici qu'avec sa CAUSE et son SIGNAL.**
> Une liste de bourdes ne sert à rien ; ce qui sert, c'est de reconnaître la
> forme d'une erreur avant de la refaire.

---

## Famille 1 — Croire une source sur parole

### La séance fantôme du 14/08 (jour férié)
IDBourse et Médias24 ont rediffusé la clôture du 13 en l'estampillant du 14.
Les trois écrivains de chandelles ont suivi : 71 + 43 + 143 occurrences d'une
séance qui n'a pas eu lieu.
**Cause** : `updated_at` de la source était notre seule autorité sur la date.
**Signal** : il n'existe qu'à l'échelle du marché — 71/71 clôtures identiques
un jour férié, contre 6/44 un jour coté. La règle R9 ne voyait rien parce que
la source rediffusait aussi les variations.
**Correctif** : `_recaler_seance_fantome()` + `pipeline/seance.py`.

### Le drapeau `stale` mal interprété (14/08)
Le `stale` d'IDBourse veut dire « pas en direct », pas « périmé ». Il vaut vrai
dès la clôture. S'y fier allumait l'alerte en permanence — donc en permanence
pour un produit publié avant l'ouverture.
**Leçon générale : une alarme toujours allumée n'alerte plus.**

### Une source qui RECULE (28/08)
CDG a servi la séance précédente pendant quelques minutes après la clôture.
IDBourse ayant reculé en même temps, l'arbitrage par la date (R3) n'a rien vu :
il compare les sources entre elles, et elles s'étaient trompées ensemble.
`data.json` est passé de 73 titres à la séance à zéro.
**Cause profonde** : il manquait la comparaison avec ce que nous savions déjà.
**Correctif** : `_cliquet_seance()`.

---

## Famille 2 — Comparer des identifiants sans les traduire

### Le bulletin CDG contre nos chandelles
Le `SNA` du bulletin est **Stokvis**, notre `SNA` est **Sonasid**. Comparés
directement, l'écart affiché atteint 96 % et l'on croit à une panne majeure.
**Le passage par `IDB_TICKER_MAP` est obligatoire.** Cette erreur est documentée
dans le CLAUDE.md — et a malgré tout été refaite en août 2026.

### L'attribution des cotations IDBourse (10/08)
Le code de l'URL `/instruments/XXX` est le ticker officiel BVC, cherché tel quel
dans `ISIN_MAP`. 29 titres rejetés en silence, et Sonasid héritant des valeurs
de Stokvis — 74 DH au lieu de 2 000.

### L'appariement par préfixe trop court (28/08)
À 6 caractères, Maghrebail s'appariait avec une autre société : 58 % d'écart.
**Une identité fausse est pire qu'une identité manquante (R2).** Seuil porté à
9 caractères, complété par la table d'alias du projet.

---

## Famille 3 — Deux écrivains pour un même fichier

### Le pipeline v9 faisant reculer 57 cours (19/08)
v9 lit `data.json` au démarrage, calcule trente minutes, puis commite par-dessus
le run parti après lui.
**Correctif** : `data.json` n'a plus qu'un propriétaire, `update_bvc` ; v9
n'écrit que `financial_data.json` ; groupe de concurrence partagé.

### La boucle entre workflows
`update_bvc` déclenchait `fetch_news` qui déclenchait `update_bvc`. 112 commits
par jour pour un quota Pages d'environ 10 reconstructions par heure.
**Correctif** : coupée des DEUX côtés — une seule coupure laisse le cycle
repartir.

---

## Famille 4 — L'alarme branchée sur le courant qu'elle surveille

### Le contrôle de séance muet pendant trois jours (26–28/08)
`verifier_seance.yml` dépendait du déclencheur `schedule` de GitHub — le même
qui ne partait plus. Les trois jours où la clôture a été manquée, le contrôle
censé le signaler n'est pas parti non plus. **Personne n'a été prévenu ; c'est
le fondateur qui a vu l'écran figé.**
**Correctif** : le contrôle est attaché au run des prix, donc indépendant du
calendrier.

---

## Famille 5 — Nos propres impatiences

### Le run manuel de trop (28/08, 15h59)
Un run déclenché sans nécessité, sept minutes après un run parfait, est tombé
dans la fenêtre où CDG bascule de séance. Le bug préexistait ; c'est
l'impatience qui l'a déclenché en production.
**Consigne : ne pas déclencher de run juste après 15h30.**

### La bougie du jour figée au premier run (10/08)
L'étape 6c passait son tour dès qu'un point du jour existait. Le premier run —
souvent en pleine séance — gravait un cours de milieu de séance comme clôture
définitive. 57 bougies fausses sur 72 cotées.

---

## Famille 6 — Un garde-fou écrit mais pas branché

### Le drapeau d'ISIN suspect jeté par son appelant (31/08)
`neutraliser_si_isin_suspect()` renvoyait bien un booléen `suspect`, et sa
docstring promettait que « le score de confiance retombera de lui-même ». Or
l'appelant le déballait dans un `_` : le drapeau mourait sur place.
**Conséquence** : un titre à l'ISIN croisé gardait 5 sur 5 — ses chandelles sont
nombreuses (celles de la mauvaise société), ses fondamentaux présents, son
corpus fourni. Le terminal affichait un ACHETER en couleur pleine sur une donnée
dont le moteur venait lui-même de journaliser l'incohérence.
**Trouvé par `relecteur-pipeline`**, pas par les tests : la validation par
comparaison de `data.json` ne pouvait pas le voir, aucun titre n'étant suspect
ce jour-là. **Une docstring qui affirme un comportement non implémenté est un
mensonge dans le code** — plus dangereux qu'un commentaire absent, parce qu'on
s'y fie.

## Famille 7 — Un objet composite qu'aucun test ne relit entier

### 3 238 bougies impossibles, depuis l'origine (trouvé le 04/09)
L'étape 6c d'`update_data.py` amorçait les extrêmes sur la seule clôture
(`"h": c_price, "l": c_price`) puis ne les étendait qu'avec les cours des runs
suivants. **L'ouverture, qui vient d'une autre source, n'entrait jamais dans la
fourchette.** Dès que `o ≠ c`, la bougie naissait impossible : plus haut sous
l'ouverture quand le titre baissait, plus bas au-dessus quand il montait.

    ADI 28/08   o=438,00  h=434,10   ← le plus haut sous l'ouverture
    ADI 24/08   o=430,00  l=436,20   ← le plus bas au-dessus

**Portée** : 3 238 bougies sur 32 677 (**9,9 %**), **73 tickers sur 74**.
**Cause** : les quatre champs d'une bougie sont écrits séparément et personne
ne relisait l'objet entier. Le projet vérifiait les **dates** des bougies
(séance fantôme, cliquet), leurs **ruptures** entre séances (`validate_candles`,
±50 %), leur **nombre** — jamais leur cohérence interne. Une bougie fausse mais
plausible ligne à ligne passe tous ces filtres.
**Signal** : un invariant arithmétique gratuit — `l ≤ min(o,c) ≤ max(o,c) ≤ h`.
Il ne demande aucune source extérieure et ne peut pas produire de faux positif.
**Trouvé** parce qu'Abd Moutalib a imprimé la page officielle de la BVC depuis
un poste marocain et l'a envoyée : les dates et les ouvertures concordaient
10/10, ce qui a mis l'œil sur des colonnes qu'on ne regardait jamais.
**Correctif** : source corrigée (l'ouverture entre dans la fourchette),
`seance.reparer_ohlc()` pour l'existant, contrôle dans `verifier_seance.py`,
7 tests.

**Leçon générale : ce qui n'est jamais relu comme un tout se casse comme un
tout.** Chercher les invariants internes des objets composites du projet —
il en reste (`_meta` contre le prix qu'il décrit, cap contre prix × titres).

## Famille 8 — Un nombre qui change de sens en traversant le code

### Le champ `win` : trois horizons pour une seule valeur (05/09)
La légende du classement l'appelait « probabilité de surperformance **1 mois** »,
la fiche détaillée « WIN RATE **6M** », et `update_data.py` y injectait
`p_outperform_**12m**`. Le même nombre portait trois horizons contradictoires.

**Pire** : ce n'était pas une probabilité. Le repli de `phase13_prediction.py`
calcule `composite / 100 * 0.7`, puis multiplie par 0,9 à chaque horizon.
Vérifié sur `final_rankings.csv` : **12 lignes sur 12** retrouvent la formule à
moins de 0,002 près. Aucune fréquence n'a jamais été observée — c'est le score
remis à l'échelle et rebaptisé.

**Cause** : trois écrivains différents (`update_data.py`, `sync_sentiment.py`,
le front) alimentaient et affichaient le même champ sans contrat commun.
`sync_sentiment.py` y met même `p_outperform_1m` quand `update_data.py` y met
`p_outperform_12m` : selon qui écrit en dernier, l'horizon change.
**Signal** : un champ écrit par plus d'un programme et lu sous plus d'un nom.
**Correctif** : libellé unique `SM~`, mention « heuristique, non calibré »,
suffixe `%` retiré, et deux tests qui échouent si le mot « probabilité »
revient.
**Suite (28-29/10/2026)** : `phase13_prediction.py`, `sync_sentiment.py` et le
champ `SM~` ont été supprimés avec le reste du NLP (PR #312, #314, #316). Le
défaut ne peut plus se reproduire par ce chemin ; le signal reste valable.

### Des chiffres de performance écrits en dur dans la page (05/09)
83 % de réussite, +38,3 % de rendement à 12 mois, inscrits dans `index.html`.
Le dépôt ne contient **ni jeu de données figé, ni commande, ni journal**
permettant de refaire le calcul.
**Leçon générale : un résultat qu'on ne peut pas reproduire n'est pas un
résultat, c'est une affirmation.** Elle est plus dangereuse qu'une donnée
manquante, parce qu'elle a l'air d'une mesure.

### Deux régimes de marché morts depuis l'origine (05/09)
`masi_ytd` recevait `masi["chg"]` — la variation de la **séance** — quand ses
deux seuils (-5 % et +10 %) décrivent une performance **annuelle**. Une
variation quotidienne vaut ±1 % et la BVC la plafonne à ±10 % par titre : le
mode défensif ne pouvait s'armer que le jour d'un krach de l'indice entier, et
le mode haussier jamais. Même famille : `"has_results": False` écrit en dur
faisait passer une absence d'information pour une décision.
**Cause** : le nom de la variable disait « ytd », rien ne le vérifiait.
**Signal** : une unité implicite. `chg`, `ytd`, `pct` — trois choses
différentes que le typage Python ne distingue pas.
**Et corriger l'appelant ne suffisait pas** : le projet ne conservait aucune
valeur passée de l'indice, donc il n'y avait rien à calculer. D'où
`pipeline/masi_history.py`.

**Trouvé par l'audit externe**, comme l'ADX ×14. Deux fois de suite, le défaut
structurant a été vu de l'extérieur — pas par les tests, pas par nous.

## Famille 9 — Combler une absence de donnée au lieu de la dire

### Le backtest fabriquait ses prix (corrigé le 05/09)
`load_or_generate_market_prices()` générait, faute de panel, une série
entièrement aléatoire : dérive de 8 % l'an, volatilité de 12 %, changements de
régime tirés au sort, **graine fixée à 42** pour que ce soit reproductible.
Le résultat était donc stable, plausible, et vide de sens.

**Ce qui rend ce défaut particulièrement dangereux : un backtest qui invente
ses prix produit TOUJOURS un résultat.** Rien dans la sortie ne signale que
l'entrée était fictive — au contraire, la reproductibilité de la graine lui
donne l'apparence du sérieux.

La phase 8 faisait de même pour la corrélation avance-retard : `rng.normal`
quand le panel manquait. Corréler le sentiment du groupe à des nombres tirés
au hasard ne mesure rien, mais produit un coefficient et un « décalage
optimal » que la phase 14 publie ensuite comme un résultat.

**Correctif** : `PrixIndisponibles` levée par défaut ; la génération reste
accessible pour éprouver le moteur, mais il faut la demander explicitement.
La phase 8 renvoie désormais une erreur plutôt qu'un chiffre.

### La référence n'était pas le MASI
Quand un panel existait, l'« indice » de comparaison était la moyenne
**équipondérée** des titres du panel, rebasée à 1000. Deux conséquences :
la référence se déforme avec l'univers testé, et une stratégie qui
surpondère les grandes valeurs « bat » mécaniquement une moyenne
équipondérée sans qu'aucune compétence n'entre en jeu.

**Cause** : le projet ne conservait aucun historique de l'indice. La
correction était impossible avant que `masi_history.json` n'existe.
**Signal** : une référence construite à partir de ce qu'on veut évaluer.

**Leçon générale : une absence de donnée doit se dire, jamais se combler.**
C'est la même famille que le `0` mis pour `masi_ytd` inconnu, et que le
`win = 50` du NLP quand la valeur manque. Trois endroits, un seul réflexe.

## Famille 10 — Mon propre outil, pris au même piège (08/09)

### « ONE » apparié à « S.M M-ONE-tique »
Le catalogue AMMC apparie les émetteurs par le NOM. Mon bonus de containment
testait `nb in na` sur les **chaînes brutes** : « one » est une sous-chaîne de
« monétique », et l'Office National de l'Électricité a décroché 0,80 face à
S2M — au-dessus du seuil, donc retenu sans alerte, avec zéro document.

**C'est exactement la faute que je venais de documenter** dans les collisions
d'identité du NLP : comparer des chaînes sans respecter les frontières de mots.
Écrire la leçon ne protège pas de la refaire.
**Correctif** : le containment se mesure sur des ENSEMBLES DE MOTS, jamais sur
les caractères. `{marsa, maroc} ⊆ {sodep, marsa, maroc}` est un vrai
sous-ensemble ; « one » dans « monétique » n'en est pas un.

### « 0 rapport annuel » pour Managem, dont je venais de lire les 121 pages
Le script annonçait 14 émetteurs sur 75 avec un rapport annuel, et 0 pour
Managem — alors que `Managem_RFA_2025.pdf` était ouvert dans le répertoire de
travail. La fiche émetteur de l'AMMC ne liste que les communiqués et les avis ;
le rapport annuel existe sous un nom voisin, non lié depuis cette page :

    fiche émetteur   Managem_2025.pdf       communiqué de résultats
    rapport annuel   Managem_RFA_2025.pdf   le document de 121 pages

**Signal** : un résultat contredit par ce qu'on a déjà sous la main. « 8 doc »
pour les 75 émetteurs sans exception aurait dû suffire à alerter — une
régularité parfaite décrit rarement le monde, elle décrit un artefact.
**Correctif** : dériver le nom du rapport, puis **VÉRIFIER qu'il est servi**.
Deviner une URL sans la tester aurait reproduit le travers combattu.
⚠️ Et vérifier le type MIME, pas le seul code HTTP : l'AMMC renvoie une page
d'erreur HTML de 105 ko avec un statut exploitable.

**Leçon générale, la troisième fois qu'elle se vérifie : contrôler le
RÉSULTAT, jamais le message de l'outil.** « Completely finished » l'avait déjà
menti deux fois lors de la purge de l'historique.

## Famille 11 — Un fait juridique qu'aucune donnée ne porte (09/09)

**Le terminal a recommandé « ACHETER ★★ » sur un titre qu'il est interdit
d'acheter.** CMT — MASI 1 — est suspendue de cotation depuis le 17/07/2026,
dans l'attente d'une OPA obligatoire (Ayrad / OSEAD / CIMR, avis AMMC
DO/EM/07/2026). Le moteur lui a en outre écrit **28 chandelles pour des
séances qui n'ont pas eu lieu**, du 17/07 au 01/09, toutes à 4 350 DH et
toutes à volume nul.

**Trois garde-fous s'en sont approchés sans pouvoir conclure**, et c'est ça
qui est instructif :

- **R9** (`chg=0` ET `vol=0`) a reconnu la donnée — c'est exactement sa
  signature. Mais elle conclut *stale*, « pas rafraîchi ». Le titre était donc
  marqué stale ET porteur d'un signal d'achat, sans contradiction apparente :
  les deux verdicts ne parlent pas de la même chose.
- **le plafond de liquidité du 01/09** a ramené la confiance à 2, le volume
  médian étant nul. Le garde-fou d'affichage, lui, se déclenche à 1. Il s'en
  est fallu d'un point — et le raisonnement écrit ce jour-là était pourtant le
  bon mot pour mot : « un signal sur un titre que personne ne peut acheter ni
  vendre n'est pas actionnable ».
- **l'étape 6c** refuse d'écrire une bougie depuis un prix stale, et elle a
  joué : les 28 bougies datent d'avant, quand la source estampillait encore le
  cours du jour.

**La leçon.** Une suspension **ne se déduit pas des cours**. Un titre suspendu
et un titre délaissé produisent rigoureusement les mêmes nombres — volume nul,
variation nulle, cours immobile. Aucune statistique ne les sépare, parce que
la différence n'est pas dans la série : elle est juridique, et publiée
ailleurs. Elle doit donc **entrer par un registre tenu à la main**, comme
`SPLITS` — même nature de fait, même remède.

C'est le prolongement de la famille 9 (« combler une absence au lieu de la
dire ») avec une nuance qui compte : ici l'absence n'était pas une absence de
donnée, mais une absence de **droit d'agir**. Le score restait légitime ; c'est
la conclusion qui ne l'était pas. D'où le correctif retenu — on garde le score
affiché, on supprime la recommandation.

**Le signal qui aurait dû alerter, et qui existait :** le bulletin CDG donne
CMT à `0.00` sur toutes les colonnes, sans même une heure de dernier échange
(`NaN:NaN:NaN`), là où IDBourse rediffuse 4 350 DH estampillé du jour. R3 le
dit depuis le 27/08 — « CDG laisse les champs VIDES quand un titre n'a pas
coté au lieu de rediffuser la veille » — mais un prix à zéro est rejeté en
amont comme invalide, et l'information se perdait là. **Un champ vide est une
information ; le traiter comme une donnée manquante la détruit.**

⚠️ **Piste non traitée** : combien d'autres titres CDG donne-t-il à zéro ?
Le bulletin du 09/09 compte 81 instruments pour **64 cotés**. Les 17 autres
n'ont pas coté ce jour-là — la plupart par simple illiquidité, mais rien ne
distingue aujourd'hui ces deux cas dans le moteur.

## Le motif commun

Presque toutes ces erreurs ont la même forme : **une autorité unique à laquelle
on fait confiance sans contre-épreuve.** La date de la source, le ticker de
l'URL, le premier run de la journée, le cron de GitHub.

Le correctif a toujours la même forme aussi : **une seconde opinion, et un
arbitrage explicite entre les deux.**

## 02/09/2026 — 17 membres nommés sur le SITE PUBLIÉ, pas seulement dans les données

**Signal** : un balayage des fichiers suivis par git, lancé pour vérifier la
pseudonymisation des sorties NLP, a trouvé « karim doe » et « doe karim »
dans `index.html`.

**Cause** : les tables de démonstration `MEMBERS` et `CHAT` du frontend étaient
remplies avec de vrais membres du groupe — nom, rang, taux de réussite, alpha,
et des messages qui leur étaient attribués. Ce n'était pas un fichier de
données mais **la page publiée sur GitHub Pages** : lisible sans savoir ce
qu'est un dépôt.

**Ce qui a failli le faire manquer** : le premier balayage a signalé 85
fichiers, dont `CLAUDE.md` et les définitions d'agents. C'étaient des fausses
alertes — des membres se sont nommés « Bourse » ou « IDBourse », et le
détecteur les retrouvait dans du texte projet ordinaire. **Le bruit a bien
failli enterrer les deux vraies fuites.** Un détecteur d'identité doit filtrer
sur les noms composés, pas sur toute chaîne de six caractères.

**Leçon** : chercher les données personnelles là où on ne les a pas mises. La
pseudonymisation visait `whatsapp_analysis/output/` ; l'exposition la plus
grave était ailleurs, à la racine, dans le fichier le plus consulté du dépôt.
(Le dossier `whatsapp_analysis/` a été supprimé de l'arbre le 29/10/2026,
PR #316.)

## 02/09/2026 — Un nettoyage relancé qui se mord la queue

**Signal** : « Membres connus : 3 988 (+1 994 nouveaux) » — la table avait
exactement doublé.

**Cause** : `pseudonymiser_sorties` relancé sur des fichiers déjà nettoyés
prenait les pseudonymes du premier passage (`M0745`) pour de nouveaux noms de
membres et leur attribuait des numéros à leur tour.

**Leçon** : tout script de nettoyage sera relancé — par prudence, par erreur,
ou parce qu'un run a échoué au milieu. Il doit reconnaître son propre résultat
et le laisser tel quel. `DEJA_PSEUDO` + un test dédié — l'un et l'autre
supprimés avec `whatsapp_analysis/` le 29/10/2026 (PR #316) ; la leçon vaut
pour tout autre script de nettoyage.

## 03/09/2026 — 2 092 identités publiques pendant trois mois

**Détail complet dans `.claude/memory/INCIDENT_VIE_PRIVEE.md`.** Résumé :

- **Cause** : les CSV de sortie du pipeline NLP étaient versionnés sur un dépôt
  PUBLIC avec les noms réels des membres, leur taux de réussite et leur
  influence. `.gitignore` n'excluait que `.pkl` et `messages.csv`.
- **Signal qui aurait dû alerter** : aucun test ne lisait le contenu des
  fichiers versionnés. Le garde-fou alors écrit
  (`test_aucun_nom_reel_dans_les_csv_versionnes`) échouait dès sa création — il
  décrivait un défaut réel, pas une précaution théorique. Depuis la
  suppression du corpus (28-29/10/2026), il est remplacé dans
  `tests/test_pseudonymes.py` par
  `test_aucun_module_table_ni_sortie_du_corpus_dans_le_depot` et
  `test_aucun_csv_ne_porte_une_colonne_d_auteur`.
- **Aggravation par Claude** : le nom d'un membre servait de donnée de test
  dans 70 endroits et d'exemple dans la documentation, y compris dans les
  commentaires expliquant comment on protège les gens.
- **⚠️ Trois pièges de réécriture d'historique** : `--blob-callback` attend un
  CORPS de fonction (sinon l'outil annonce « finished » sans rien faire) ; un
  TAG maintient des commits en vie et `push --all` ne le pousse pas ; les
  `refs/pull/N/head` ne se suppriment PAS — seul GitHub Support les purge.
- **Reste ouvert** : demande à GitHub Support pour purger `refs/pull/8` et
  `refs/pull/9`, qui exposent encore 2 013 personnes et 588 numéros.

---

## Famille — Un contrôle qui ne mord plus (16/09/2026)

### Le cliquet laissé à 21 quand le référentiel en portait 30
Le plancher « au moins 21 émetteurs avec des fonds propres » protégeait contre
une régression. Après le lot suivant il y en avait 30 : retirer un fait
laissait le test vert.
**Cause** : un plancher est une mesure datée, pas une règle. Il vieillit dès
que le travail avance.
**Signal** : la mutation « retirer un fait » est passée verte alors qu'elle
était rouge la veille.
**Correctif** : remonter le plancher à chaque lot. **Un cliquet qu'on oublie de
remonter n'est plus un cliquet.**

### Deux défauts que la vérification par mutation a seuls révélés
Le contrôle de citation renonçait devant un jeton de douze chiffres — donc
devant exactement les lignes les plus difficiles. Conséquence : prendre le
total consolidé pour la part du groupe (CFG Bank), ou lire deux colonnes
recollées comme un seul montant (CTM, mille fois trop), ne déclenchait rien.
**Leçon** : un contrôle qui s'abstient sur les cas durs contrôle les cas
faciles. Compter combien de fois il s'applique, et l'inscrire dans le test.

### Le millésime 2075
`Communique%20Visa%20CIH%20AUK%20750.pdf` contient « 2075 » — dans
l'échappement d'une espace, pas dans une date. Cet exercice imaginaire devenait
le plus récent et écrasait 2025 : CIH Bank était déclarée sans rapport annuel
alors que le sien est servi.
**Leçon** : borner ce qu'on accepte comme une année. Un motif `20\d\d` trouve
des années partout, y compris là où il n'y en a pas.

### J'ai annulé un cycle d'intégration qui se portait bien
Croyant voir une étape bloquée « depuis trente minutes », j'ai annulé un run,
puis perdu plusieurs tentatives à le relancer. La machine se met en veille
entre deux tours : le temps que je croyais écoulé ne l'était pas. L'étape avait
en réalité vingt secondes.
**Signal** : comparer `date -u` du conteneur aux horodatages de l'API AVANT de
conclure qu'un travail est bloqué.

---

## Famille 12 — Un raisonnement juste, appliqué à un fait qu'il ne couvre pas (16/09/2026)

> Cette famille est la plus difficile à voir, parce qu'**aucun des trois
> raisonnements ci-dessous n'est faux**. Chacun est même un garde-fou que nous
> avons écrit exprès. Ils échouent tous les trois sur le même fait : Minière
> Touissit a repris sa cotation après une OPA obligatoire, avec une **référence
> de cours remise à 2 217 DH** au lieu des 4 501 d'avant suspension.
>
> Le cas d'école complet : `docs/CAS_ECOLE_OPA_ET_REPRISE_DE_COTATION.md`.

### Un contrôle nourri d'une valeur périmée (le mien, posé le matin même)

Le contrôle de capitalisation compare la valeur servie à `prix × actions`. Le
16/09, il a trouvé 3 727 MDHS servis contre 7 313 calculés, et a remplacé la
première par la seconde. Or `3 727 000 000 ÷ 1 681 233 = 2 216,83`, exactement
le prix de l'OPA : **la source avait raison, et notre prix était le périmé.**
**Cause** : l'arbitre du contrôle était un cours gelé depuis deux mois par notre
propre logique de suspension. Le contrôle vérifiait la source avec une valeur
que la source avait cessé d'alimenter.
**Signal** : le nombre d'actions implicite. `cap_servie ÷ actions_sourcées`
redonnait un prix rond et plausible — 2 216,83 — pendant que notre prix, lui,
ne correspondait à rien de récent.
**Correctif** : `_capitalisation()` s'abstient dès que `src_prix` n'est pas une
source de cotation vivante. Un contrôle sans arbitre valable ne tranche pas.
**Règle** : *un contrôle qui s'appuie sur une valeur périmée est pire que pas de
contrôle — il remplace du juste par du faux, et avec autorité.*

### Des indicateurs qui survivent à leur objet

MA20 4 624 et MA50 4 769 décrivaient un régime de prix disparu. Un cours de
2 438 lu sous ces moyennes se lit « survendu », donc « acheter » : le moteur a
publié **ACHETER ★★ avec 5/5 de confiance**, sur un titre dont **un seul titre**
avait été échangé.
**Cause** : `neutraliser_si_isin_suspect` cherche un facteur 3 entre prix et
MA20. L'écart n'était que de 1,65. Ce garde-fou attrape une **identité croisée**,
pas un **changement de référence** — deux accidents différents.
**Signal** : le volume. Une séance de reprise à 1 titre échangé ne fonde rien.
**Correctif** : `reprise_trop_recente()` neutralise les indicateurs tant que
moins de 20 séances ont suivi la reprise, et le signal devient « Données
insuffisantes ».

### R10 appliquée à ce qui n'est pas une variation

Comparé au 4 350 diffusé, le cours de reprise donnait −43,95 %. Le plafond des
±10 % a conclu « erreur de source » et ramené la variation à **0,00 %** — un
jour où le titre avait fait **+9,97 %**, ce que R9 interdit explicitement.
**Cause** : R10 parle de **variations de cours**. Elle ne dit rien d'une
**référence remise à neuf par le régulateur**. C'est la même faute que le
05/09 sur le MASI : invoquer une règle pour un cas qu'elle ne couvre pas.
**Signal** : trois chiffres justes qui produisent un résultat impossible. Quand
un contrôle rend 0 % sur un titre qui a échangé, c'est le contrôle qu'il faut
regarder, pas la donnée.
**Correctif** : le jour d'une reprise inscrite au registre, la variation se
calcule sur la référence sourcée. Hors de ce jour, R10 s'applique inchangée.

### ⚠️ Et le correctif a d'abord été posé au mauvais endroit

Première tentative : la règle à côté du plafond ±10 %. Le journal affichait
« +9,97 % » et le fichier publiait toujours **0,00 %**. `chg` est réécrit plus
bas par `recalculer_variation()`, qui repartait des chandelles.
**Règle** : *une règle posée ailleurs que chez le dernier écrivain ne tient
pas.* Avant de corriger une valeur publiée, établir QUI l'écrit en dernier —
le journal ment par omission, il montre l'avant-dernier.

### Le piège dormant trouvé au passage

`appliquer_serie.py` réécrivait le fichier de chandelles **entier**. Tant que
CMT était suspendue, cela ne se voyait pas : il n'y avait rien après. Le jour
de la reprise, réappliquer le lot aurait effacé la séance nouvelle et remis
4 350 — sans erreur, sans message.
**Cause** : un lot réceptionné avait un droit d'écriture sans borne temporelle.
**Règle** : *un lot instruit sur SA période. Ce qui lui est postérieur lui est
étranger, et ne peut donc pas être nié par lui.*

### Ce que cette famille apprend

Quatre garde-fous corrects, un fait réglementaire qu'aucun ne connaissait. La
parade n'est pas d'assouplir les garde-fous — c'est de **porter le fait dans le
registre, sourcé**, pour qu'ils puissent le consulter. Un contrôle ne peut pas
déduire d'une série de prix qu'une autorité a remis une référence à neuf : il
faut le lui dire, avec la pièce.

---

## Famille 13 — Identifier par le NOM, et croire le fournisseur sur parole (17/09/2026)

> Deux titres servaient publiquement les cours d'un autre émetteur. Ce n'est pas
> une erreur de calcul : c'est une erreur d'identité, et elle est restée invisible
> trois mois parce que rien ne relisait le RÉSULTAT de l'appariement.

### Maroc Leasing portait l'historique de Marsa Maroc

`MANUAL_MAP` contenait, commentaire compris :

    "MRL": "SODEP",   # SODEP = ancien nom BVCscrap pour Marsa Maroc (MRL)

MRL est **Maroc Leasing**. Sodep-Marsa Maroc est **MSA**, mappé dix lignes plus
bas sur « Marsa Maroc ». Le commentaire confond les deux sociétés et le code a
suivi : 22 séances entre 800 et 869 DH sur un titre qui cote 367, dont 14
égalant au centime les clôtures de MSA.
**Cause** : une note de travail prise pour une vérification. Personne n'a
recoupé « SODEP » avec la société que MRL désigne.
**Signal** : le niveau de prix. Un cours ne quitte pas son ordre de grandeur.
367 contre 850, c'est un facteur 2,3 — aucune séance ne fait ça.

### AtlantaSanad portait l'historique d'Auto Hall

7 séances du 08 au 16/06 à 66-69 DH sur un titre qui cote 130, les 7 clôtures
égalant celles de HAL. `MANUAL_MAP` dit pourtant « AtlantaSanad », et porte même
ce commentaire : « ATL = AtlantaSanad (assurance) — PAS Auto Hall (= HAL) ».
**Cause** : la résolution du nom se fait CHEZ LE FOURNISSEUR. BVCscrap apparie
« AtlantaSanad » contre une table servie par medias24.com, que nous ne pouvons
ni lire ni auditer. Écrire le bon nom chez nous ne garantit rien.
**Signal** : **la contamination commence exactement là où s'arrête la source
fiable.** L'export XLSX d'ATL finit le 05/06 ; le programme demande la suite au
fournisseur ; la contamination démarre le 08/06, séance suivante. Pour MRL, sans
export, la date de départ vaut « aujourd'hui moins 31 jours » — et la
contamination démarre 31 jours avant le run.

### Ce que la réparation a appris sur les tests eux-mêmes

Il a fallu **quatre versions** du détecteur avant qu'il n'accuse que les
coupables. Chaque version ratée est une leçon :

1. « bougie entière identique (o,h,l,c,v) » — ne trouvait RIEN. Les volumes
   diffèrent : la contamination passe par le cours, pas par la bougie.
2. « trois clôtures identiques » — accusait ADI et M2M sur trois égalités
   espacées de **dix-neuf mois**. Deux titres finissent toujours par se croiser.
3. « trois clôtures identiques D'AFFILÉE » — accusait AFI et RISMA, qui cotaient
   tous deux **350,00** trois séances durant, avec des volumes sans rapport
   (37 334 contre 30 246). Un prix rond est un rendez-vous.
4. La bonne règle : une plage de ≥3 séances calées sur un autre titre, **dont le
   niveau est incompatible avec celui du titre lui-même** (rapport > 1,5).

⚠️ **ET LE RAPPORT DOIT ÊTRE SYMÉTRIQUE.** Écrit `dedans/ref - 1`, il donnait
−48 % pour ATL (67 contre 130) et passait sous un seuil de 50 % : le titre
échappait au contrôle de deux points. Une division par deux est aussi suspecte
qu'un doublement.

### Et R10 n'est pas une loi de la bande

Mon premier test bloquait toute variation supérieure à ±10 % entre deux bougies.
Il a accusé :
- **VCNE** d'un −15 % qui s'étalait sur un MOIS — sa série a un trou du 12/05 au
  11/06. « Deux bougies voisines » n'est pas « deux séances voisines » ; le
  calendrier du marché se déduit des données (une date où plus de trente titres
  ont coté est une séance).
- **Crédit Eqdom** d'un −14,3 % le 11/02/2025 que **l'export de l'opérateur
  porte lui-même**, après plusieurs séances sans échange réel.

**R10 est un contrôle de NOTRE qualité, pas un invariant du marché.** Un test qui
l'applique aveuglément refuse les données de la Bourse.

### La parade

Ne pas chercher à vérifier l'appariement — il est hors de portée. **Juger le
résultat** : `extension_credible()` refuse un historique rapatrié qui ne se
raccorde pas au dernier cours connu (±10 %) ou qui tombe sur la série d'un autre
émetteur trois séances de suite. Les deux épreuves, parce qu'aucune ne suffit :
le raccord est muet quand on ne connaît rien du titre — le cas de Maroc Leasing.

---

## Famille 14 — Mes propres contrôles ont bloqué la publication (17/09/2026)

> ⚠️ CETTE FAMILLE EST LA PLUS GÊNANTE DU FICHIER. Les quatre tests qui ont
> empêché le terminal de se mettre à jour pendant une séance ouverte sont les
> miens, écrits la veille et l'avant-veille. Aucun ne décrivait une règle : tous
> figeaient l'état du jour où je les ai écrits.

    17/09/2026, 10h11 UTC — séance ouverte depuis 9h30 (Casablanca).
    Le moteur tourne, produit data.json, et les contrôles bloquants refusent.
    Le terminal reste sur la clôture de la veille.

### 1. « la série publiée EST l'export » — interdisait aux titres de coter

    assert [b["d"] for b in serie] == sorted(export)

L'export de l'opérateur s'arrête au 16/09. Dès que le moteur a ajouté la bougie
du 17, cinq titres ont été déclarés fautifs.
**Cause** : j'ai confondu « l'export fait foi » avec « l'export est tout ».
**Règle** : sur la période QUE L'EXPORT COUVRE, la série est l'export. Après,
elle est libre.
⚠️ **J'avais corrigé exactement cette faute sur CMT l'avant-veille**, en écrivant
qu'« un test qui exige que la série s'arrête à une date n'énonce plus une règle :
il interdit au titre de coter ». Je l'ai refaite deux jours plus tard, sur cinq
titres d'un coup. Savoir énoncer la leçon n'est pas la même chose que l'appliquer.

### 2 et 3. « aucune bougie à volume nul » — interdisait une séance sans échange

    assert all(b["v"] > 0 for b in serie)

À 11h, CMT — rouverte la veille après deux mois de suspension — n'avait pas
encore trouvé de contrepartie. Sa bougie du jour avait un volume nul.
**Cause** : j'ai généralisé à toute la série une signature qui ne valait que
dans la fenêtre de suspension. Les 28 fantômes de juillet étaient des bougies à
volume nul PENDANT la suspension ; c'est la fenêtre qui les caractérisait, pas
le volume.
**Signal** : un contrôle qui se déclenche sur un titre peu liquide un jour
ordinaire ne décrit pas une anomalie.

### 4. « opération de masse » — un run quotidien en est une

    bouges = {titres dont le fichier de chandelles diffère de origin/main}
    assert len(bouges) < univers / 3

Le moteur ajoute une bougie à chaque titre coté, tous les jours. Le contrôle a
compté **52 séries modifiées sur 75** et conclu à une opération de masse.
**Cause** : j'ai mesuré « le fichier a changé » là où je voulais dire « l'histoire
déjà publiée a été réécrite ». Ajouter la séance du jour n'est pas réécrire.
**Règle** : ne comparer que la partie commune — jusqu'à la dernière date que
`origin/main` publiait pour ce titre.

### Ce que cette famille apprend

**Un test écrit sur l'état du jour hérite de tout ce que cet état a
d'accidentel.** Les quatre sont passés au vert chez moi : j'avais lancé le
moteur, donc mes données portaient déjà la séance du jour, et je les ai figées
sans le voir.

⚠️ **LA PARADE N'EST PAS DE RELIRE PLUS ATTENTIVEMENT.** C'est de se demander,
pour chaque assertion : *« qu'est-ce qui, demain, la ferait rougir sans que rien
soit cassé ? »* Une date qui avance, un titre qui ne traite pas, une séance qui
s'ajoute. Si la réponse existe, l'assertion décrit un instantané.

⚠️ **ET LA PORTE BLOQUANTE A BIEN FONCTIONNÉ.** Elle a refusé de publier un
fichier que les contrôles rejetaient — c'est exactement son rôle. Le défaut
n'était pas dans la porte, il était dans ce que je lui avais demandé de vérifier.

---

## Famille 15 — Une séance qui a eu lieu, puis n'a plus existé (17/09/2026)

> ⚠️ CELLE-CI N'A ÉTÉ TROUVÉE PAR AUCUN CONTRÔLE DU DÉPÔT. C'est Abd Moutalib
> qui a signalé l'information, depuis un article de presse. Aucune de nos trois
> sources ne l'aurait dite.

    09h30   la Bourse de Casablanca ouvre, les échanges démarrent
    10h39   Alphabourse : « la séance suspendue », incident technique
    11h18   dernier échange, tous titres confondus
    11h47   toujours rien — 47 484 titres au total, contre 216,3 MDH la veille
    le soir la Bourse ARRÊTE DÉFINITIVEMENT la séance. Toutes les transactions,
            saisies, modifications et annulations d'ordres sont annulées. La
            reprise se fera sur les carnets arrêtés à la clôture du 16.

### Pourquoi aucun garde-fou ne pouvait la voir

| | Se reconnaît par | Le 17/09 |
|---|---|---|
| **Férié** | un calendrier écrit d'avance | la date n'y est pas |
| **Séance fantôme** | ≥95 % de clôtures identiques à la veille | **17 %** |
| **Séance annulée** | *rien dans les données* | — |

Les cours étaient **authentiques** : volumes réels, heures d'échange
échelonnées de 09h30 à 11h18, variations plausibles. **C'est leur existence
juridique qui a été retirée, pas leur vraisemblance.**

⚠️ **AUCUNE SOURCE DE COTATION NE PUBLIE LE STATUT D'UNE SÉANCE.** Elles
servent des cours. BMCE a continué de servir 55 titres datés du 17/09 *après*
l'annulation. Il n'existe aucun signal interne : la seule défense est une
déclaration écrite à la main, `SEANCES_ANNULEES`.

### Ce que la réparation a révélé au passage

**La capitalisation retombait sur la table figée dès que les sources se
taisaient.** Le code disait `lp.get("cap") or fd.get("cap")` : en écartant les
lignes de la séance annulée, la capitalisation de la moitié de la cote est
tombée sur `FOND_DATA`, où Wafa Assurance vaut 6 500 MDHS contre 18 200 au
marché et Taqa 8 500 contre 41 068. Quatre contrôles ont rougi ensemble.

⚠️ **CE DÉFAUT EXISTAIT DEPUIS TOUJOURS.** Il suffisait que les sources soient
muettes une journée. L'annulation ne l'a pas créé, elle l'a exposé. La
capitalisation publiée la veille passe désormais avant la table, et le champ
`cap_source` le dit : `publiee_la_veille`, jamais « servie ».

### Deux erreurs dans mon propre correctif, trouvées en le mesurant

1. **J'ai écarté 77 lignes au lieu de 55.** Presque toutes les sources datent
   leurs lignes du jour, même quand elles portent le cours de la veille.
   Écarter par la date est juste — mais il ne restait que trois lignes.
2. **La séance de référence est tombée au 05/08**, six semaines en arrière,
   parce que je la recalculais sur le maximum des lignes SURVIVANTES. Elle se
   reprend aux chandelles, qui tiennent la dernière séance réellement valide —
   exactement comme le fait `_cliquet_seance` depuis le 28/08.

**Un correctif se mesure avant d'être cru.** Les deux défauts ne se voyaient
pas à la lecture ; ils ont sauté aux yeux au premier run.

### La règle

*Un cours peut être exact et sans objet.* Notre chaîne vérifie la
vraisemblance — dates, continuité, identité, plafonds. Elle ne vérifie pas
l'existence, parce que l'existence n'est pas dans les chiffres. Pour ça, il
faut une déclaration reçue.

---

## Famille 16 — Une règle juste, sans issue de secours (18–19/09/2026)

**La séance du 18/09 a été cotée, publiée en prix, et n'a jamais eu de bougie.**

### L'enchaînement

```
18/09  les cinq tests de la famille 14 échouent à nouveau — dont un qui
       épinglait deux dates — et font échouer TOUS les runs de séance.
       Les deux runs tardifs (17h47, 17h57) « réussissent » sans rien faire :
       la porte horaire saute les étapes 4 à 12.
       → aucune bougie du 18/09 n'est jamais commitée
19/09  l'étape 6c : « dernière séance cotée = 2026-09-18, pas aujourd'hui
       — aucune bougie ajoutée »
       → le trou devient DÉFINITIF
```

### Ce qui distingue cette famille de la 14

La règle de l'étape 6c **était juste**. Elle protégeait contre un vrai défaut :
un run du week-end reçoit la clôture de vendredi et l'écrivait comme une séance
du samedi. Elle n'avait simplement **aucune issue de secours**. Une journée
dont tous les runs échouent perdait sa bougie pour toujours, et rien dans le
système ne pouvait plus la rattraper.

⚠️ **Un garde-fou sans porte de sortie transforme une panne d'un jour en perte
définitive.** C'est la leçon. Chaque refus d'écrire devrait répondre à la
question : « et si personne n'écrit aujourd'hui, qui écrira demain ? »

### Le symptôme était lisible, et on le prenait pour du bruit

`verifier_seance.py` échouait chaque jour avec deux contrôles rouges. Il ne
criait pas au loup : il comparait la séance portée par `data.json` (18/09) à
celle déduite des chandelles (16/09) et signalait exactement le trou. Une fois
la bougie rattrapée, les douze contrôles sont passés au vert sans qu'on touche
au contrôle lui-même.

⚠️ **Avant de corriger une alerte qui se répète, vérifier qu'elle n'a pas
raison.** Ici elle décrivait le défaut avec précision depuis le premier jour.

### Trouvé en chemin — deux mines amorcées pour le lundi

1. **T2S**, seul titre à avoir des chandelles sans entrée de cache. Dès qu'une
   séance ordinaire modifie ses bougies, `--sync-ajouts` refuse — il
   synchronise, il ne crée pas — et sort en **code 2**, ce qui bloque la
   publication. Le refus est juste ; il manquait l'entrée.

2. **`tests.yml` jugeait un état que la production ne publie jamais.** Il lance
   le moteur pour de vrai, mais n'avait pas l'étape de synchronisation du cache
   que `update_bvc.yml` exécute entre la génération et les contrôles. L'écart
   restait invisible tant que le moteur n'ajoutait qu'une bougie par jour.

⚠️ Ces deux-là auraient bloqué le moteur lundi **indépendamment** du correctif.
Elles n'ont été vues que parce que le rattrapage a fait entrer 65 bougies d'un
coup. Une panne les a révélées ; sans elle, elles explosaient en séance.

### Et un défaut de données, non traité

**11 titres portent 655 bougies OHLC incohérentes dans le cache**, alors que
tous les fichiers de chandelles sont sains : la réparation du 04/09 a corrigé
les fichiers sans re-dériver `historical_data.json`.

```
TGC 92 · SMI 83 · SRM 80 · VCNE 62 · RIS 60 · RDS 57
CMGP 55 · MSA 54 · SGTM 47 · CASH 34 · CFGB 31
```

Huit sont des MASI 1. C'est ce que lit le graphique du terminal, et ça se
propage : SGTM affiche un plus-bas 52 semaines de **508,10 au lieu de 461,95**.

⚠️ **CFGB et CMGP portent des corrections réceptionnées** : un `--complet`
aveugle risquerait de les annuler — c'est le piège SOT documenté le 18/08.
À traiter avec `gardien-donnees`, pas en passant.

---

## Famille 17 — Une séance figée en vol, et trois refus qui ne protégeaient rien (21–22/09/2026)

**Le moteur s'est arrêté à 10h44 le 21/09 et a publié des clôtures fausses
pendant deux jours.**

### L'enchaînement

```
21/09 10h44  dernier run réussi — EN PLEINE SÉANCE
21/09 16h55+ tous les runs d'après-clôture échouent aux contrôles bloquants
             → les bougies restent figées : ouverture juste, extrêmes
               partiels, clôture et volume TRONQUÉS
22/09        le moteur ne publie toujours rien
```

Mesuré : BCP publiait `c=247,0 v=1 337` quand la clôture valait `c=248,0
qte=469 537`. **Le volume capturé représentait 0,3 % du volume réel.**

⚠️ **Une clôture figée en séance n'a l'air de rien.** Elle est du bon ordre de
grandeur, elle respecte l'invariant OHLC, elle passe R10. Seul le volume la
dénonce — et seul un recoupement au bulletin le montre.

### Ce que la réparation a appris

**Compléter n'est pas écraser, et ça se démontre.** Une bougie officielle ne
remplace une bougie capturée que si elle l'ENVELOPPE : même ouverture, haut qui
ne recule pas, bas qui ne remonte pas, volume qui ne décroît pas. Sur les 60
titres comparables du 21/09, zéro violation. Ce n'est pas une source qui en
contredit une autre, c'est la même séance vue à deux instants.

⚠️ **Une condition me manquait, et c'est un test DÉJÀ PRÉSENT qui l'a établie.**
Une clôture ne bouge qu'avec un échange, et un échange fait croître le volume.
Clôture différente à volume constant = contradiction, pas complétion. Le cas :
ADI `c=378 v=10` contre `c=377 v=10`. J'avais écrit la règle sans elle ; le
test a rougi, et il avait raison.

### Trois refus qui ne protégeaient rien

1. **T2S disparaissait du cache à chaque passage du collecteur.** La garde
   protège les titres ÉCARTÉS par la boucle ; `all_tickers` vaut
   `xlsx ∪ MANUAL_MAP`, et un titre absent des deux n'y entre jamais. Il
   n'était pas écarté — il était INCONNU. Ajouté le 19/09, effacé le 21/09.
   ⚠️ **Réparer une entrée sans réparer l'écrivain, c'est réparer pour un jour.**

2. **`--sync-ajouts` sortait en code 2 sur un titre sans entrée de cache.**
   Juste quand la série est exploitable ; absurde quand elle fait une ou deux
   séances et que le producteur refuse lui-même d'écrire l'entrée, faute de RSI
   calculable. Un import de bulletin ouvre précisément de telles séries.

3. **Les deux garde-fous de livraison comptaient 56 complétions comme une
   réécriture de masse**, puis interdisaient au cache de bouger.

### L'écart d'un centime n'était l'erreur de personne

La moyenne 20 séances de T2S valait exactement **229,855** — pile sur la limite
d'arrondi. Le calcul incrémental rend 229,85, le recalcul complet 229,86.
**Aucun des deux n'est faux.** Le test exigeait l'égalité stricte et bloquait
la publication.

⚠️ **Et la tolérance s'est fait mordre par ce qu'elle devait absorber** :
`abs(229.85 - 229.86)` vaut `0.010000000000019327`, donc `<= 0.01` échoue. La
comparaison se fait désormais en CENTIMES ENTIERS.

### La leçon commune aux trois

**Avant de corriger un contrôle qui bloque, demander ce qu'il protège
exactement dans CE cas.** S'il ne protège rien — pas d'entrée à écraser, pas
d'histoire à réécrire, pas de valeur inventée — il ne doit pas bloquer. S'il
protège quelque chose, c'est la donnée qu'il faut réparer, pas le contrôle.
Les trois refus ci-dessus étaient corrects dans leur intention et faux dans
leur portée.

## Famille 18 — Le volume n'était pas un volume (23/09/2026)

Recoupement des 27 exports « Cours » de l'opérateur avec nos chandelles.
Je cherchais **un** défaut ; il y en avait **trois**, et le troisième ne
portait pas sur le volume.

| défaut | séances | portée |
|---|---:|---|
| volume en **dirhams** au lieu de titres | 13 636 | 27/27 titres |
| volume valant le **cours**, les séances sans échange | 3 019 | 25 titres |
| **clôtures fausses** | 534 | 27/27 titres |
| séances **absentes** | 842 | 27/27 titres |

### Les deux causes étaient dans le code, et aucune n'était une inattention

**1. La mauvaise colonne, préférée à la bonne.** La source publie les deux —
un MONTANT (« Volume », « Volume (MAD) », `volumeGlobal`) et un NOMBRE DE
TITRES (« Titres Échangés », « Quantité échangée », `cumulTitresEchanges`).
La table faisait du premier le volume et reléguait le second en repli :

```python
"volume":            "volume",
"quantite echangee": "_qty",     # fallback volume
```

**Le repli n'était jamais atteint** : la colonne « Volume » est toujours là.
Ailleurs, un `elif "vol" in colonne` produisait le même effet sans table —
« Volume (MAD) » contient « vol », « Titres Échangés » non.

**2. Le cours versé dans le volume.**

```python
for col in ["high", "low", "open", "volume"]:
    if col not in df.columns:
        df[col] = df["close"]
```

Juste pour les trois premiers : une bougie sans extrêmes connus est plate.
Absurde pour le quatrième — un cours n'est pas une approximation d'un nombre
de titres. CDM portait `v = 700` pour un titre qui cote 700,00, sur 131
séances.

⚠️ **Ce que ce défaut rendait invisible** : une séance SANS ÉCHANGE devenait
une séance échangée, et son volume suivait mécaniquement son cours. Tout
indicateur de liquidité bâti là-dessus mesurait le prix en croyant mesurer
l'activité.

### ⚠️ La cause n°1 était DÉJÀ ÉCRITE, et n'avait rien corrigé

`datasets/historiques_importes/AKD.json`, champ `_colonne_de_volume`, la
décrivait exactement — le 16/09, une semaine avant. Comprise sur un titre,
jamais portée dans le code.

**Un fait juste consigné dans un document ne corrige rien.** D'où le test qui
vérifie par l'AST que chaque collecteur APPELLE la règle commune : une règle
que personne n'appelle n'existe pas.

### ⚠️ Mon relevé des points d'appel était incomplet, et c'est le test qui l'a vu

J'en avais recensé trois à la main. Le test en a trouvé un quatrième — le
chargeur yfinance, avec la même boucle. **Un contrôle écrit à la main aurait
conclu « c'est fait ».**

### Le troisième défaut : 534 clôtures fausses, et c'est R1

Fenêtre nette, **18/06 → 06/08/2026**, les mêmes 32 dates sur presque tous les
titres. Une partie vaut exactement la clôture de la VEILLE, et les 22, 23 et
24 juin manquent aux 27. C'est le mécanisme de l'incident du 28/08 — une
source qui recule — survenu **deux mois avant que `_cliquet_seance()`
n'existe**.

Un cours faux fausse le RSI, les moyennes et le MACD : le pilier technique
vaut 25 % du score.

**Il n'a été trouvé que parce qu'on a comparé la colonne d'à côté.** En
cherchant un défaut de volume, on ne regarde pas les prix — sauf si l'outil
les compare de lui-même.

### Ce que les garde-fous ont refusé, et pourquoi ils avaient raison

1. **`test_hors_series_corrigees…` a refusé l'import en bloc** : « 27 séries
   sur 79 — opération de masse ». Son commentaire dit *quelle que soit la
   qualité des instructions qui l'accompagnent*. Réponse : **découper en trois
   lots**, pas desserrer le seuil.
2. **`test_les_seances_retirees_le_sont_bien` a refusé ATL** : 7 séances
   retirées revenaient. L'instruction de retrait disait pourtant elle-même
   pourquoi elle s'éteignait — « l'export de l'opérateur s'arrête au
   2026-06-05 ». Il va maintenant au 22/09. Le test prévoyait déjà le cas
   (`_supersede_par`) et vérifie la bonne chose : **la date peut revenir, la
   valeur fausse non**. Nos clôtures valaient 66–69 DH là où l'opérateur en
   publie 129–133 — la moitié du cours réel.

⚠️ **EQD perdait 33 séances à l'import.** Vérification avant d'écrire : les 43
bougies retirées valaient `o=h=l=c=v=1219` répété du 10/12/2024 au 10/02/2025 —
titre non coté, trou comblé par recopie, et le cours écrit dans le volume. Les
retirer était la correction, pas la perte. **Une série qui rétrécit mérite
toujours d'être regardée avant d'être acceptée.**

## Famille 19 — Le bulletin ne porte pas la date qu'on lui prêtait (23/09/2026)

### ⚠️ Une règle du CLAUDE.md est fausse, et elle servait à dater des séances

Le CLAUDE.md affirme depuis le 10/08 :

> « Le titre du bulletin porte la date de **publication**, pas celle de la
> séance : "Indices du lundi 10 août" contient la séance du vendredi 07/08. »

**Le bulletin « Indices du mercredi 23 septembre » contient la séance du
mercredi 23 septembre.** Vérifié contre les clôtures officielles du 22/09,
issues de l'export de l'opérateur : sur 27 titres, **5 concordent et 22
diffèrent**. Ce n'est donc pas la séance du 22.

Le contrôle qui tranche est extérieur aux deux pièces : on ne compare pas le
bulletin à nos propres chandelles — qui peuvent être fausses, et l'étaient —
mais à une troisième source indépendante.

⚠️ **Ne pas en déduire la règle inverse.** Le constat du 10/08 était
probablement exact pour ce bulletin-là : un bulletin publié un lundi ne peut
pas contenir une séance du lundi s'il paraît le matin. Ce qui est faux, c'est
d'en avoir tiré une règle générale. **Chaque bulletin doit être daté sur son
contenu**, et `parse_cdg_bulletin.py --verifier <date>` le fait déjà : il
suffit de l'essayer sur les deux dates candidates et de retenir celle qui
concorde.

### Le run de clôture du 23/09 n'a pas eu lieu

Dernier run de données à **15h09**, soit 21 minutes avant la clôture de 15h30.
Le terminal publiait des cours de milieu de séance : **35 écarts sur 65 titres**
au bulletin.

Cause : les crons recalés par la correction d'heure n'ont été fusionnés qu'à
**16h20**. À 15h45, le cron en vigueur était encore l'ancien, calé une heure
trop tôt. **Le correctif est arrivé après le créneau qu'il devait sauver.**

Réparé par un run manuel à 16h30 — une heure après la clôture, donc hors de la
fenêtre transitoire où CDG sert la veille (incident du 28/08), et
`_cliquet_seance()` protège désormais du recul. Résultat : **66/66 cours exacts,
0 écart, verdict CONCORDANCE**, et 13 contrôles sur 13.

⚠️ **La leçon n'est pas « déclencher un run manuel ».** C'est que le créneau de
15h45 reste un point unique de défaillance : s'il saute, rien ne le rattrape
avant 18h, et personne ne le sait. Le contrôle quotidien tourne à 19h32 — il
aurait vu le défaut, mais quatre heures après la publication.

### ⚠️ Une pull request de pures données ne lançait aucun test

Constaté sur la PR du lot 3/3 : neuf séries réécrites, aucun `.py` touché,
aucun pytest lancé. Le déclencheur `pull_request` de `tests.yml` ne listait que
`**.py` et `tests/**`.

C'est le cas où les tests servent le plus : la moitié de la suite relit les
données publiées, et le garde-fou d'opération de masse n'existe que pour juger
une livraison de séries. **Il ne s'armait pas sur une livraison de séries.**

Les trois livraisons étaient saines — suite passée en local avant chacune —
mais rien dans la chaîne ne l'établissait. **Un garde-fou qui ne s'arme pas vaut
son absence, à la fausse tranquillité près.**

## Famille 20 — Une garde branchée trop tôt nettoie tout (23/09/2026)

34 titres portaient une bougie au 30/07/2026, Fête du Trône, jour où la Bourse
n'a pas ouvert. Dont **15 MASI 1**.

### Pourquoi aucun garde-fou ne pouvait les voir

1. `purger_seance_fantome()` **ne regarde que la séance la plus récente** — par
   conception documentée : « les séances plus anciennes ne sont pas touchées,
   les corriger demanderait de rejouer tout l'historique » ;
2. et même s'il l'avait regardée, **il n'aurait rien trouvé**. Son test exige
   95 % de clôtures identiques à la veille ; il n'y en avait que **8 sur 34**.

Sur les 15 MASI 1 : 3 valent la veille, **5 valent le LENDEMAIN**, 7 ne
correspondent à aucune séance connue.

> **Un test statistique juste ne voit pas un fait qui ne laisse pas de motif.**
> Il faut alors le porter dans un registre — corollaire de R11.

### ⚠️ L'erreur : brancher la garde dès le premier lot

Le chantier touchait 34 séries : trop pour une seule livraison, le garde-fou
d'opération de masse la refuse. J'ai découpé en deux lots de 17 — et branché
`candle_write_policy` sur le nouveau registre **dès le premier**.

La CI a rougi là où je ne l'attendais pas :

```
ValueError: Cache STR — préfixe modifié avant 2026-09-23 :
            65 séances au lieu de 66
```

**STR n'était pas dans le lot A.** `update_data.py` applique la politique
d'écriture à CHAQUE série qu'il écrit : branchée, elle retirait le 30/07 des
34 titres dès le premier run, dont les 17 dont le cache n'était pas recalculé.

Je livrais 17 séries en croyant en toucher 17 ; le moteur en aurait touché 34
au run suivant — **exactement l'opération de masse que le découpage évite**.

**On branche une garde quand le terrain est nettoyé, pas avant.**

### ⚠️ Et la suite locale ne pouvait pas le voir

Elle ne lance pas `update_data.py`, qui sort du réseau. Seule l'étape CI
« Générer le fichier soumis aux contrôles » le fait. C'est précisément pour ce
genre de cas qu'elle a été ajoutée le 11/09 — un défaut qui n'apparaît que
lorsque le moteur écrit pour de vrai.

### Ce que le contrôle a dicté, et qu'il ne fallait pas contourner

`test_hors_series_corrigees…` a d'abord refusé le retrait : les caches
bougeaient sur des titres qu'aucun dossier du dépôt n'autorisait. Son
commentaire donne la seule issue acceptable :

> « La réponse n'est pas d'élargir l'exception à la main — ce serait modifier
>   le contrôle pour faire passer la livraison — mais d'écrire l'instruction
>   qui manquait, avec sa provenance. »

D'où 34 documents dans `datasets/seances_retirees/`, chacun portant **la bougie
exacte retirée**. Une instruction qui porte la bougie s'arrête d'elle-même si
le terrain a bougé ; une liste de dates s'appliquerait à n'importe quoi.

### La leçon durable

**Il n'y avait rien à corriger, il n'y avait qu'à retirer.** Corriger
supposerait qu'une vraie valeur existe quelque part. Le marché était fermé :
toute valeur portée à cette date est fabriquée, quelle qu'elle soit. C'est ce
qui distingue ce cas des 534 clôtures fausses de la famille 18 — là, l'export
de l'opérateur donnait la bonne.

## Famille 22 — Juger une critique sur un résumé (24/09/2026)

Abd Moutalib a transmis une analyse critique du terminal faite par un outil
extérieur. Je l'ai jugée **sur un résumé automatique**, et je me suis trompé
deux fois — dans le même sens, celui qui flatte notre code.

### ⚠️ Erreur 1 — elle avait vu ce que je lui reprochais de ne pas voir

J'ai écrit « elle se trompe, c'est le mode simulation ». Le résumé avait coupé
sa phrase :

> « La cause est probablement le mode "SIMULATION, signal masqué" qui tourne en
>   parallèle du score officiel, **mais rien dans la feuille ne permet de le
>   vérifier**. »

Elle avait fait le bon diagnostic ET dit honnêtement sa limite. Un résumé garde
les conclusions et jette les réserves — or c'est dans les réserves que se voit
la qualité d'un raisonnement.

### ⚠️ Erreur 2 — la contradiction qu'elle signalait était réelle

Après avoir lu le texte entier, j'ai vérifié : les 80 titres portaient
**52/28/20** quand le badge annonçait **47/28/25**. Ce n'était pas le mode
simulation — c'était le **WeightEngine qui module selon le contexte**, et
l'écran qui ne le disait pas. Hors séance, c'est-à-dire quand le bulletin se
lit le matin.

**Deux fois de suite, j'ai défendu le code avant de l'avoir mesuré.**

### Ce que la vérification a donné, une fois faite

| reproche | verdict |
|---|---|
| pondération annoncée ≠ appliquée | **fondé**, et pas pour la raison que je croyais |
| notes par pilier non montrées | **fondé** — elles étaient publiées, jamais affichées |
| pas d'auto-vérification du score | **fondé** — 19 titres sur 80 portent une conviction directionnelle sous ADX 20 |
| ratios non normalisés par secteur | **fondé** — ADI est le plus cher de son secteur en P/B, rang 4/4 |
| quatre indicateurs redondants | **nuancé par la mesure** |
| RSI affiché deux fois | **non reproduit** |

⚠️ Sur la redondance, la mesure sur nos propres séries donne `rsi ~ adx` à
**0,036** : l'ADX est INDÉPENDANT. Il mesure la force d'une tendance, pas sa
direction. Le retirer aurait été la faute symétrique de celle qu'on corrigeait
— et c'est exactement le genre d'erreur qu'on commet en appliquant une critique
juste sans la mesurer.

### La leçon

**Une critique extérieure se lit en entier, ou pas du tout.** Un résumé rend
les conclusions sans le raisonnement, et on finit par réfuter une thèse que
personne n'a soutenue.

Et le corollaire, plus désagréable : **quand une critique vise notre code, le
premier réflexe est de le défendre**. Deux mesures auraient suffi à me
détromper, et je ne les ai faites qu'à la troisième insistance.

### ⚠️ Incident annexe — `node_modules` commité

En vérifiant la compilation JSX j'ai installé `@babel/standalone`, et il est
parti dans le commit : **137 701 insertions**. Le CLAUDE.md dit pourtant que
le dépôt n'a « pas de package.json, pas de node_modules » et qu'il « PARAÎT
vanilla ». Retiré, et `.gitignore` le bloque désormais.

## Famille 23 — Une dépendance de test installée dans une CI et pas dans l'autre (29/09/2026)

**Ce qui s'est passé.** Le 29/09 à 18h45, le passage déclenché par cron-job.org
est parti à l'heure et a produit des données saines — 79 titres à la séance,
13/13 contrôles de séance — et **n'a rien publié**. La garde d'`update_bvc.yml`
lance la suite entière avant de commiter ; un test ajouté une heure plus tôt
(`test_terminal_compile`) exige le compilateur du terminal sous Actions, et
seul `tests.yml` l'installait.

**C'est la deuxième fois.** Le 12/09, même mécanisme avec `yaml` — et le
commentaire qui le raconte était **juste au-dessus** de la ligne à modifier.

**Signal.** Un test qui passe en CI de pull request et échoue dans la garde de
publication, avec un message d'outillage (`ModuleNotFoundError`, « la CI doit
installer… ») et des contrôles de séance au vert.

**Parade.** Tout test qui exige un outil sous Actions doit être accompagné d'un
test qui vérifie que CHAQUE workflow lançant la suite l'installe
(`test_chaque_workflow_qui_lance_la_suite_installe_le_compilateur`). Et avant
d'ajouter une dépendance de test : `grep "python -m pytest" .github/workflows/`.

## Famille 24 — Une source sans date rediffuse la dernière transaction (30/09/2026)

**Symptôme.** Des bougies strictement identiques à la veille, volume compris :
M2M 391/391/390/390 pour 51 titres les 25, 28 et 29/09 ; AFMA 2 titres à
1 250 trois jours de suite. Dans les chandelles : 4 répétitions exactes le
22/09, puis 6, 10, 15, 15 et 12 le 29.

**Preuve.** Bulletin CDG « Indices du mercredi 30 septembre » (séance du 29,
datée sur son contenu : 66/66 cours concordants) : les 12 bougies répétées du
29 sont EXACTEMENT 12 des titres qu'il déclare non cotés (cours 0,00,
quantité 0, heure « NaN »). Aucune autre.

**Cause.** La page BMCE ne porte pas de date, seulement l'heure du dernier
échange. `_bmce_parser` datait chaque ligne du jour du relevé ; un titre sans
échange depuis vendredi y figure avec la transaction de vendredi. CDG, qui
laisse `Cours` vide pour un titre non coté, ne l'avait pas dans sa sélection ;
BMCE « comblait » le trou avec la veille.

**Pourquoi rien ne l'a vu.** Le détecteur de séance fantôme juge à l'échelle
du MARCHÉ (≥ 95 % de clôtures identiques) ; ici c'est une douzaine de titres
peu liquides. R9 (`chg=0 ET vol=0`) non plus : le volume rediffusé n'est pas
nul.

**Correctif.** `fusionner_cotations` écarte une ligne BMCE (1) quand CDG, à
jour, déclare le titre non coté, (2) à défaut, quand elle copie au titre près
notre dernière bougie d'une séance antérieure. Les 12 bougies du 29/09
retirées. ⚠️ Les répétitions du 22 au 28/09 portent la même signature mais
n'ont pas de preuve extérieure : laissées en place, à vérifier sur bulletin.

**Signal.** Une bougie dont (o, h, l, c, v) égale celle de la veille avec
v > 0. Une vraie séance ne reproduit pas la quantité échangée au titre près.

## Famille 25 — Retirer des bougies sans réaligner le cache (30/09/2026)

**Symptôme.** Abd Moutalib : « le cron n'est pas parti à 15h45 et à 18h ». Faux
diagnostic à éviter : les runs SONT partis (15h45 et 18h45 par cron-job.org,
16h04 et 17h53 par `schedule`). Huit runs de suite ont ÉCHOUÉ, et la clôture
du 30/09 n'a pas été publiée. Toujours lire la liste des runs avant d'accuser
le déclencheur.

**Cause.** Mon nettoyage de la PR #116 a retiré douze bougies fantômes du
29/09 de `pipeline/candles/` sans toucher `pipeline/historical_data.json`, qui
annonçait toujours `last_date = 2026-09-29`. Rien n'a bougé tant que ces titres
ne cotaient pas. À 15h45, M2M a coté ; la synchronisation du cache a cherché le
29/09 dans la série : `ValueError: Cache M2M: ancienne date 2026-09-29 absente`.
La garde avait raison ; mon nettoyage était incomplet.

**Deuxième faute, dans la même PR.** Le retrait s'est fait à la main, alors que
le dépôt a un outil et un registre pour ça (`pipeline/seances_retirees.py`,
`datasets/seances_retirees/`) : une instruction par séance, avec la bougie
exacte. Sans elle, le contrôle de livraison ne pouvait pas autoriser le cache à
suivre.

**Correctif.** Instructions écrites a posteriori pour les douze titres ; cache
réaligné, et chaque champ prouvé reproductible avant (aucune correction
manuelle écrasée) ; `tests/test_cache_coherent.py` exige que toute
`last_date` du cache existe dans les chandelles (il rougit sur l'état fautif) ;
le contrôle de livraison admet un cache qui bouge SEUL uniquement si `main` est
incohérent ET qu'une instruction existe, et exige alors le recalcul exact.

**Signal.** Retirer ou réécrire une bougie → la même livraison doit porter
l'instruction dans `datasets/` ET le cache réaligné. Un diff qui touche
`pipeline/candles/` sans `historical_data.json` est suspect.

## Famille 26 — Une source qui finalise sa séance tard, et un essai à blanc qui écrit (05/10/2026)

**Symptôme.** Séance du 05/10 : 68 cours sur 68 conformes au bulletin CDG,
mais neuf volumes trop bas (HPS 5 851 titres contre 7 818), soit 125,3 M DH
contre 126,46 M au bulletin (−0,9 %).

**Cause.** CDG (`MARKET-RESUME`) a servi jusqu'à 16h55 au moins des quantités
arrêtées AVANT les derniers échanges du fixing de clôture (15h40-15h41), puis
les bonnes à 17h15. Le cours, lui, était juste dès 15h45 : seul le volume
manquait. Le run de 17h55 n'ayant pas eu lieu, la bougie n'a été corrigée que
par un run manuel à 18h12. Après minuit, elle ne l'aurait plus été : une séance
échue n'est jamais réécrite.

**Signal.** `masi.volume_mad` ≠ total du bulletin CDG alors que les cours
concordent ; `QteEchangee` qui bouge encore après 16h.

**Erreur annexe.** L'essai à blanc lancé pour le vérifier
(`run(dry_run=True)`) a modifié `pipeline/marche_history.json` : la collecte
de l'état du marché ignorait le mode. Corrigé par `ECRITURE_AUTORISEE`
(`tests/test_essai_a_blanc.py`). **Un essai à blanc qui écrit n'en est pas un.**

**Pièges de lecture des comptes, même journée (lecteur-comptes) :**
- le suffixe `_RFS_S1_26` donne le rapport semestriel COMPLET, absent de la
  liste des communiqués de l'AMMC (JET, M2M) ; il tranche ce que le
  communiqué laisse contradictoire ;
- un communiqué S1 peut être remplacé par ses états de synthèse sous le même
  nom (T2S) ;
- un BPA étiqueté « site tiers » peut être faux de 40 % (JET : 104,21 publié,
  73,39 sur pièce) — l'étiquette `casablancabourse_derive` ne doit plus
  exister dans `bpa.json` pour un titre réel.

## Famille 27 — Juger le produit sur la « prédiction » (06/10/2026, récidive)

**Erreur.** Après le backtest reproductible, j'ai présenté la corrélation
note → alpha (−0,11) comme LE critère de qualité de l'« outil de décision ».
Abd Moutalib l'avait déjà corrigé plusieurs fois : le produit ne prédit pas,
il donne des **statistiques et des probabilités** pour aider à décider.

**Règle.** Juger un affichage sur l'exactitude de ses fréquences (effectif,
période, recalcul possible) et sur leur pouvoir de distinguer des situations,
jamais sur une promesse de prévision. Inscrit en tête de la Vision Produit du
CLAUDE.md.

**Parade (16/12/2026), à la demande d'Abd Moutalib : la règle devient un test.**
`tests/test_famille_27_frequences.py` vérifie sur la mesure publiée que chaque
tranche porte son effectif, ses dates, sa fourchette et son drapeau
`effectif_suffisant`, que la période est dite, que les effectifs se recomptent,
et qu'aucun texte publié ne parle de prévision sauf pour la nier. En l'écrivant,
un vrai trou est apparu : `pipeline/mesure_courante.py` déclarait « distincte »
toute tranche sous 5 %, **même à effectif insuffisant** — une tranche fictive de
9 cas à 80 % était publiée « se distingue à 5 % ». Corrigé : une telle tranche
n'est jamais dite distincte et la conclusion la nomme (« Effectif insuffisant
pour conclure sur : … »). Mesure publiée inchangée au bit près (toutes les
tranches actuelles sont suffisantes). Témoin : une tranche suffisante et
significative reste distincte.

**Signal.** Une conclusion qui cite une p-valeur sans regarder l'effectif ; une
réponse qui juge le score sur une corrélation à l'alpha.

## Famille 28 — Un test de données qui apparie au premier venu (09/11/2026)

**Symptôme.** Passages du soir du 09/11 (18h55, 23h51) refusés : la suite
bloquante échouait sur `test_la_phrase_d_un_gap_ouvert`. Le terminal est resté
sur 16h56 jusqu'à 01h27.

**Cause.** Addoha portait DEUX gaps haussiers ouverts (13/10 et 09/11). Le
test rapprochait chaque légende du PREMIER gap ouvert du même type : la phrase
du second, juste, était jugée sur l'âge du premier. Le code était juste, le
test faux — et comme il bloque la publication, un test faux coûte autant
qu'un moteur cassé.

**Correctif (#333).** Appariement par le rang ; cas reconstruit avec témoin
négatif ; l'étape « Figures publiées » teste aussi les légendes, de sorte
qu'un échec restaure les figures au lieu de bloquer `data.json`.

**Signal.** Un `next(x for x in … if x["type"] == …)` dans un test de
données : il suppose l'unicité sans la vérifier.

## Famille 29 — Lire un relevé en partant de la valeur d'un tiers (10-11/11/2026)

**Symptôme.** Lot 1 des états financiers : 3 erreurs sur 67 cellules tirées au
hasard. LHM et MNG portaient le « résultat d'exploitation COURANT » sous le nom
« résultat d'exploitation » ; MNG 2019 changeait même de signe (65,9 au lieu
de −344,6). Les 33 cellules de ces deux titres citaient la mauvaise ligne.

**Cause.** Le relevé partait de la valeur d'un screener tiers et cherchait,
dans le PDF, la ligne qui portait ce nombre. Cette méthode confirme une valeur
présente dans la pièce ; elle ne voit pas qu'elle est sur la MAUVAISE ligne.
Défauts associés : unité étiquetée « MMAD » sur 345 cellules lues en milliers,
EBITDA de gestion rangé comme EBE comptable.

**Correctif.** Relecture des 33 cellules, ligne courante conservée à part,
`ebitda_ajuste` distinct, unité contrôlée par test ; second contrôle 40/40.
La méthode corrigée est dans le skill `releve-etats-financiers`.

**Signal.** Une citation de `resultat_exploitation` qui contient « courant » ;
un relevé dont la provenance première est un tiers.

## Famille 30 — Une correction à moitié appliquée crée une incohérence publiée (11/11/2026)

**Symptôme.** BOA : BPA passé sur 225 404 715 actions (attribution gratuite),
capitalisation restée sur le relevé du 20/10 (220 281 881). Les deux PER
publiés (cours ÷ BPA, capitalisation ÷ résultat), égaux avant, divergeaient
de 2,3 % sans que l'écran le dise. Vu par le relecteur, pas par les tests.

**Cause.** Le rétro-ajustement de la série (R11) a été reporté à juste titre —
il déplace le RSI et les moyennes mobiles du Score BVC — mais l'état
intermédiaire n'était écrit que dans un commentaire de code.

**Correctif (#336).** Réserve chiffrée affichée sous le PER (`reserve_titre`
du jeu de pièces → `reserve_bpa`), et un test qui l'exige tant que la
capitalisation n'est pas alignée.

**Règle.** Une correction qu'on ne peut pas appliquer en entier se publie avec
sa réserve À L'ÉCRAN, jamais seulement dans le code.

## Famille 31 — Un fichier annoncé versionné qu'ignore `.gitignore` (12/11/2026)

**Ce qui s'est passé.** La PR #337 annonçait trois apports : `EN_COURS.md`,
`ERRORS.md` et le skill `releve-etats-financiers`. Elle n'a fusionné que les
deux premiers. La ligne `.claude/skills/*` de `.gitignore` ignore tout
skill sans exception déclarée ; `git add` l'a écarté sans erreur, `git status`
ne le montrait pas, et le titre de la PR comme mon compte rendu ont dit
« fusionné ». L'agent du lot 2 l'a découvert en le cherchant sur main : il a
travaillé sans le tableau des pièges.

**Signal.** Une PR dont la description cite N fichiers et dont `changed_files`
en compte moins. Un fichier lu par un agent ou un skill, présent sur le disque,
absent de `git ls-files`.

**Parade.**
- Avant de dire « fusionné », comparer la liste des fichiers de la PR
  (`get_files`) à ce que la description annonce.
- Tout nouveau skill appelle une exception `!.claude/skills/<nom>/` dans
  `.gitignore`, dans le même commit.
- `tests/test_skills_versionnes.py` : tout skill cité par un agent, la mémoire,
  un autre skill ou CLAUDE.md doit exister dans le dépôt.

## Famille 32 — Un lien `node_modules` commité : `.gitignore` ne visait que les répertoires (12/11/2026)

**Ce qui s'est passé.** Les contrôles navigateur et les tests JS ont besoin de
`node_modules` ; les arbres de travail en reçoivent un LIEN SYMBOLIQUE vers une
copie partagée. Un `git add -A` l'a indexé dans la fusion de main dans le lot 5.
Déjà vécu (CLAUDE.md, R12 : « `node_modules` commité »).

**Cause.** `.gitignore` portait `node_modules/` : la barre finale ne vise que
les RÉPERTOIRES ; un lien symbolique est un fichier.

**Signal.** `git status` montre `?? node_modules` au lieu de rien.

**Parade.** `.gitignore` porte `node_modules` sans barre ; retirer le lien
avant tout `git add -A` reste la règle.

## Famille 33 — « Non isolées » écrit sans avoir ouvert la note des dettes : 3e récidive (24/11/2026)

**Ce qui s'est passé.** Lot 6b (TQA, GAZ, TMA) : la formule de la dette nette disait
que les dettes de location IFRS 16 et le crédit-bail étaient « compris dans les
dettes de financement, non isolés ». Or la note des dettes isolait chacun de ces
montants : GAZ note 14.2 (« Dette crédit bail », « Autres dettes de location
(IFRS 16) »), TMA note 22 (« Emprunts en location IFRS 16 »), TQA note 10 (« Retraitement
crédit-bail »). La contre-vérification du lot l'a vu ; la règle du skill
« ouvrir la note des dettes de chaque exercice avant d'écrire non isolées »
(déjà posée après Sothema et TGCC) n'avait pas été appliquée. La dette nette
de GAZ 2025 passe de 473,5 à −127,6 MDH.

**Cause.** Une formule de réserve est écrite une fois pour la série, depuis la
première pièce lue, au lieu de se vérifier exercice par exercice. Et deux dépôts
sur quatre n'ont pas de notes (GAZ 2016-2021 : « Bilan et CPC » seuls) : la
formule vraie y est « non retranchés, aucun montant publié », pas « non isolés ».

**Signal.** Un « non isolé(e)s » dans une `formule` de dette nette, sans
`note_dettes` ; une dette nette qui égale l'endettement publié alors que la
pièce publie ses composantes.

**Parade.** `tests/test_etats_financiers_schema.py::test_non_isole_exige_la_note_des_dettes_citee`
refuse la mention sans note citée. CMT, CSR et TGCC la portent encore (xfail strict,
à relire ; vérifié le 16/12/2026 : le test passe sur tous les autres relevés, les trois
xfail tiennent). Écrire la réserve exercice par exercice : note lue (montant retiré, cité en
composante), note absente du dépôt (dit tel quel), ou exercice antérieur à la norme.


## Famille 34 — Un test qui fige une valeur qui dépend du calendrier (27/11/2026)

**Ce qui s'est passé.** Le 27/11, le passage manuel d'`update_bvc` de 09h55 a
refusé de publier : la garde de publication (suite complète sur le `data.json`
généré) a échoué sur un seul test,
`test_score_rupture_couverture.py::test_la_mention_ne_change_aucun_point`, qui
attendait `["MM50", "MM200"]` en dur. Ce jour-là, CMT atteignait sa 50e séance
depuis la reprise du 16/09 : la MM50 ne traversait plus la rupture, et le code
(`score_bvc.rupture_de_reference`) l'a correctement retirée de la mention. Le
code avait raison, le test était une échéance programmée. Données saines,
aucune publication pendant la séance.

**Cause.** Une liste observée un jour donné a été écrite comme invariant dans un
test qui relit les données publiées, qui, elles, avancent d'une séance par jour.

**Signal.** Un test de la seconde famille (données publiées) qui compare à une
constante une grandeur fonction du nombre de séances, de la date ou de l'âge
d'un titre.

**Parade.** Déduire l'attendu de la même grandeur que le code mesure (ici le
nombre de séances depuis la reprise), jamais d'une liste figée. Prochaine
échéance du même type pour CMT : 200 séances (MM200), vers l'été 2027 — le test
corrigé la couvre.

**Second blocage le même matin, même nature.** La CI de la PR de correctif a
buté sur `test_audit_arithmetique.py::test_le_fichier_publie_est_coherent` :
ADH à 37,79 pour une référence de 37,80, variation source 0,00. L'écart réel
(−0,026 %) est sous la tolérance d'un centime (0,029 %), mais l'audit comparait
l'attendu ARRONDI (−0,03). Un contrôle de données en séance dépend de l'instant
du passage : toute comparaison à un seuil se fait sur la valeur brute, l'arrondi
est réservé à l'affichage. Corrigé dans `tools/audit_chaine.py`, cas ADH ajouté
avec son contrôle négatif (deux centimes restent signalés).

**Troisième blocage, 27/11 après-midi (passages de 12h55 et 13h55).** Cette
fois, ni cours ni calcul : un dépôt AMMC publié le jour même, « Cartier Saada -
CP relatif aux indicateurs du 2ème trimestre de l'exercice à cheval 2026-2027 ».
Deux années au titre → le classeur refusait (à raison) de choisir une année et
rangeait le dépôt en « autre » ; l'invariant de
`test_file_attente_toutes_natures.py::test_classement_des_depots_reels` interdit
qu'un « indicateurs du … trimestre » finisse en « autre ». Correctif : la
formule « trimestre de l'exercice (à cheval) AAAA-AAAA » est reconnue, période
écrite telle qu'imprimée (`T2-2026/2027`), sans deviner de mois civils.
  Récidive le 31/12/2026, « 1er semestre de l'exercice à cheval » : seul le trimestre avait été traité.
  → Une forme nouvelle de titre se corrige pour le trimestre ET le semestre.

**Leçon commune aux trois blocages du 27/11.** La garde de publication lance la
suite ENTIÈRE, y compris des tests qui relisent des registres alimentés par le
monde extérieur le jour même (dépôts AMMC, séance en cours). Une publication
nouvelle d'un émetteur peut donc suspendre la publication des COURS. Question
ouverte, soumise à Abd Moutalib : restreindre la garde aux contrôles qui portent
sur les fichiers de cotation, et laisser les autres échouer dans `tests.yml`.


**Tranché le 29/11/2026 (accord d'Abd Moutalib).** Les tests qui relisent un
registre extérieur du jour (dépôts AMMC, flux d'actualités réels) portent le
marqueur `registre_exterieur` : la garde de publication les lance à part, en
avertissement. Tout autre test reste bloquant. La liste est figée et vérifiée
par `tests/test_garde_publication.py` (aucun test exclu ne lit un fichier de
cotation). ⚠️ Cela n'aurait évité que le TROISIÈME blocage du 27/11 : les deux
premiers (rupture CMT, arrondi ADH) portaient sur les données publiées et
doivent continuer de bloquer — leur parade est d'écrire des tests sans échéance.

**Récidive évitée la veille (15/12/2026).** `tests/test_bascule_lbg_run_complet.py`
rejoue la journée FIXE du 15/12 sur une copie du dépôt vivant. Reproduit sur une
copie avancée d'une séance : dès qu'une bougie du 16/12 existe, le cliquet de
séance écarte les 82 lignes datées du 15, rien n'est écrit, et la garde de
publication aurait refusé les passages du 16/12. Parade : la copie est ramenée
au 15/12 (chandelles, cache, historique du MASI). **Règle : un test qui rejoue
une date fixe sur le dépôt vivant retire de sa copie toute séance postérieure.**

## Famille 35 — Une page sans date, lue avant l'ouverture, datée du jour (11/12/2026)

**Ce qui s'est passé.** Le passage programmé de 09h03 (commit `f80d695d4`,
09h10) a lu le tableau de BMCE Capital Bourse AVANT l'ouverture de 09h30. La
page servait encore la séance du 10/12, avec ses heures de dernier échange de
la veille (15h2x). Elle ne porte aucune date : `_bmce_parser` datait chaque
ligne du jour du relevé, le 11. CDG et IDBourse disaient le 10 ; l'arbitrage
par la date (R3) a donc donné raison à BMCE — « séance de référence portée au
2026-12-11 par BMCE » — et **27 bougies datées du 11/12 ont été écrites avant
toute cotation** : ouverture, extrêmes et quantité du 10/12, clôture = dernier
cours BMCE. Les passages de 12h55, 13h55 et 14h55 ont ensuite été refusés par
la garde de publication (`{'LPH': ['candles', 'last_close']}`) : la vraie
bougie de LPH n'enveloppait pas la fausse.

**Pourquoi rien ne l'a vu.** Le détecteur de copie exacte compare cours ET
quantité à la dernière bougie : la clôture était le dernier cours BMCE, pas
notre clôture. Le détecteur de séance fantôme n'examine que la date d'IDBourse.
Et le moteur ne pouvait pas réparer seul : une bougie du jour n'est rafraîchie
que si la quantité grandit, et les fausses portaient la quantité de la veille.

**Cause.** Une source sans date propre a été datée par l'horloge du relevé. Une
heure de dernier échange POSTÉRIEURE à l'heure du relevé ne peut pas être
d'aujourd'hui : elle est d'une séance antérieure.

**Signal.** Une séance de référence avancée par BMCE seule, avant 09h30 ; des
bougies du jour dont ouverture, extrêmes et quantité valent ceux de la veille.

**Parade.** `_bmce_parser` écarte toute ligne dont l'heure de dernier échange
est postérieure au relevé (`tests/test_bmce_avant_ouverture.py`, avec sa
contre-épreuve). Les 27 bougies ont été retirées le 11/12 après 16h00 — séries
remises octet pour octet dans leur état d'avant 09h10 — pour que la vraie
bougie CDG de la clôture soit écrite comme une séance nouvelle.

**Seconde parade (15/12/2026), après relecture.** La garde horaire ne couvre
pas un relevé de 15h45 ou de 18h00 sur une page restée à la veille : toutes
les heures d'hier y sont antérieures au relevé. Le détecteur de copie compare
désormais ouverture, extrêmes et quantité, **sans le cours** — le dernier
échange BMCE n'est pas notre clôture. Mesuré : 27/27 des fausses bougies du
11/12 reproduisaient ces quatre valeurs avec un cours différent ; sur 15 359
paires de séances échangées depuis le 01/01/2026, aucune vraie séance ne le
fait (`tests/test_fusion_sources.py`, avec sa contre-épreuve). **Leçon : un
contrôle « copie exacte » ne compare que des grandeurs de même nature.**

## Famille 36 — Une synthèse d'indice datée de la veille, en pleine séance (16/12/2026)

**Ce qui s'est passé.** Quatre passages refusés (09h55 → 12h55) : « le briefing
totalise 32,7 M DH quand l'indice en publie 246,3 M ». CDG servait
`INDICE-SYNTHESE` avec `DateCotation` au 15/12 et les chiffres du 16. L'état du
marché s'enregistrait sous le 15 — refusé, la séance échue ne se réécrit pas —
et `_etat_marche()`, qui rend la DERNIÈRE séance enregistrée sans vérifier sa
date (sa docstring promettait l'inverse), publiait le volume du 15 à côté d'un
indice du 16 (servi par IDBourse). Le test de cohérence a eu raison.

**Signal.** `CoursVeille` égal, au dix-millième, à la clôture enregistrée du
jour que la ligne prétend décrire.

**Parade.** `_dater_synthese_par_son_contenu()` : la ligne est datée de la
première séance possible après sa `DateCotation` quand son contenu le prouve,
sinon laissée sans date (passage de nuit, férié mobile). Tests :
`tests/test_synthese_cdg_datee.py`. **Leçon : une date de source se vérifie
contre ce qu'on a déjà gravé, pas seulement contre l'heure.**


## Famille 37 — Un compteur qui ne lit qu'un des deux endroits où l'information s'écrit (20/12/2026)

**Ce qui s'est passé.** Le premier outil de revue (`tools/revue_fondamentaux.py`,
PR #433) cherchait l'arbitrage d'un écart avec MS Screener dans `controle_ms`
seulement. Il a annoncé « 97 écarts sans arbitrage », et ce chiffre a été
transmis à Abd Moutalib. Les 97 avaient leur arbitrage, écrit au niveau de la
valeur (`arbitrage`) par les lots plus anciens. Découvert en ouvrant les
dossiers un par un avant d'écrire quoi que ce soit ; aucune donnée touchée.

**Signal.** Un compteur de « manquants » qui tombe sur des titres que l'on sait
traités (DAR, Ennakl, MUT 2018 avaient été arbitrés en relecture).

**Parade.** `a_un_arbitrage()` lit les deux endroits ; test
`test_arbitrage_lu_aux_deux_endroits`. **Leçon : avant d'annoncer qu'une
information manque, ouvrir trois des cas comptés comme manquants.**

## Famille 38 — Une synthèse d'indice datée d'un samedi (20/12/2026)

**Ce qui s'est passé.** Passage manuel du dimanche 20/12 à 18h44 : CDG servait
`INDICE-SYNTHESE` avec `DateCotation` au samedi 19/12. La ligne avait un cours
de 16 186,88 (+0,21 %), mais la largeur et le montant échangé étaient copiés au
centime du 18. Le 19/12 a gagné l'arbitrage contre IDBourse (18/12). La ligne
s'est inscrite dans `marche_history` et `masi_history`, et le faux MASI est
passé dans les briefings et le journal des scores (commit 2e99e5a). Le contrôle
de séance a échoué, mais APRÈS la publication. Retiré par la PR #440. Origine
de la valeur : inconnue.

**Signal.** `DateCotation` un samedi, un dimanche ou un férié fixe.

**Parade.** `_jour_sans_seance()` dans `update_data.py` : une ligne CDG datée
d'un jour sans séance est écartée avant toute écriture et avant l'arbitrage.
Côté IDBourse, le week-end est désormais traité comme le férié fixe.
Le MASI 20 avait le même défaut, vu au passage du 20/12 à 21h01 (1 196,01
« au 19/12 » publié) : `fetch_masi20()` écarte la ligne et reconduit le
dernier MASI 20 daté d'une vraie séance (`_masi20_precedent()`). **Une garde
posée sur un indice doit l'être sur tous ceux qui lisent la même source.** Tests :
`tests/test_masi_jour_sans_seance.py`. **Leçon (déjà tirée le 06/11, pas
appliquée partout) : une date fictive ne participe jamais à un arbitrage. Et
on ne lance pas le moteur un jour sans séance sans raison.**

## Famille 39 — Un dividende détaché lu comme une baisse (21-22/12/2026)

**Ce qui s'est passé.** Immorente Invest a détaché 1,00 DH le 21/12. La Bourse
a ramené la référence de 91,69 à 90,69 (bulletin de la cote du 21/12). Le
moteur a gardé notre clôture de 91,69 : à 91,00, il calculait −0,75 % au lieu de
+0,34 %. Le contrôle de chaîne a vu deux sens contraires et a mis le titre en
quarantaine. Le cours était juste, c'est la variation qui ne l'était pas.

**Pourquoi ça durait.** La séance refusée n'est pas enregistrée. Le lendemain,
la base est donc restée 91,69 au lieu de 91,00, et la séance suivante a été
refusée à son tour : **un refus peut fabriquer la cause du refus suivant.**
Chaque passage du robot des prix finissait en échec.

**Signal.** Un titre en quarantaine sur `arith.chg` ou `arith.chg_ecart`, dont
`datasets/dividendes_bvc.json` porte un détachement après sa dernière bougie.

**Parade.** `reference_ex_dividende()` dans `update_data.py` : si un dividende
s'est détaché depuis notre dernière clôture, la variation se calcule sur la
référence de l'opérateur (à défaut, clôture moins dividende). Le contrôle n'est
pas assoupli, aucune bougie n'est ajustée. Tests :
`tests/test_dividende_detache.py`. ⚠️ Le calendrier doit contenir le
détachement AVANT la séance : la collecte du matin en a la charge.

## Famille 40 — Une filiale comptée dix-huit mois (26/12/2026)

- **Ce qui s'est passé** : EBITDA 12 mois de Risma = exercice 2025 + S1 2026 − S1
  2025 publié. L'exercice compte la filiale CMG douze mois, le S1 2025 publié
  zéro : 744 au lieu de 694, ratio 1,38 au lieu de 1,48.
- **Signal** : un semestre précédent à deux colonnes, « publié » et « pro forma ».
- **Règle** : vérifier sur combien de mois l'exercice compte toute filiale entrée
  ou sortie. Vu par la contre-lecture, pas par les tests.

## Famille 41 — Une garde qui enferme le moteur (26/12/2026)

- **Ce qui s'est passé** : le recoupement du MASI lisait la veille dans un
  historique qu'un passage refusé laisse troué ; tout passage suivant aurait été
  refusé. 26 refus à tort sur 462 fichiers rejoués. Corrigé avant fusion.
- **Règle** : rejouer toute garde bloquante sur l'historique de `data.json`, et
  simuler le passage qui suit un refus.

## Famille 42 — Un nouveau fichier qui en écrase un autre (26/12/2026)

- **Ce qui s'est passé** : `pipeline/coherence.py` existait ; l'écriture l'a
  remplacé. Attrapé par la suite.
- **Règle** : `ls` avant de créer un module.

## Famille 43 — Une fusion d'historique qui échoue sans le dire (26/12/2026)

- **Ce qui a été trouvé** : dans `generate_candles.py` (deux fois) et
  `collect_history_bvcscrap.py`, un échec de fusion avec les bougies du disque était
  avalé (`except Exception: pass`), puis la série téléchargée était écrite seule.
  Aucun cas constaté ; le fichier est désormais conservé et l'erreur écrite.
- **Règle** : `except Exception` suivi d'un simple `pass` ou `continue` est refusé
  par `tests/test_erreurs_visibles.py`.

## Famille 44 — Un dividende pris pour un volume perdu (26/12/2026)

- **Ce qui s'est passé** : l'audit comptait 36 bougies « qui bougent sans volume » ;
  26 sont des jours de détachement (titre sans échange, référence baissée du
  dividende). Le contrôle du soir ajouté le même jour aurait sonné à tort.
- **Règle** : chercher la cause de chaque cas avant d'en faire une alerte.
  Restent 10 séances de Zellidja (24/06 au 06/08/2026), à vérifier chez l'opérateur.

## Famille 45 — Un outil de preuve qui ne tournait plus (26/12/2026)

- **Ce qui s'est passé** : `verifier_correction.py` échouait depuis l'arrivée de titres
  sans cours, du MASI 20 et de la liste AMMC dans le moteur. Réparé une première fois,
  il annonçait 82 titres modifiés : le bac n'avait pas `datasets/`, et le message
  d'erreur du moteur contenait un chemin temporaire différent à chaque passage.
- **Règle** : avant de croire un écart, faire tourner le témoin (deux passages sur la
  MÊME série) : il doit rendre zéro différence.
- Zellidja : les 10 séances étaient des clôtures fausses ; 40 séances corrigées et
  3 ajoutées sur relevé (`datasets/seances_ajoutees/`, nouveau registre).

## Famille 46 — Deux chiffres faux qui se confirment, un motif qui invente (27/12/2026)

- **Ce qui s'est passé** : la variation n'était recoupée qu'avec la référence de la MÊME
  fiche ; fausses ensemble (BOA +4,71 % pour +1,71 %), elles passaient. Et LBG, WTC
  affichaient « aucune chandelle » (séries de moins de 20 bougies écartées du cache,
  donc lues comme vides), cinq fiches « pas de bénéfice positif » (BPA simplement non publié).
- **Règle** : un contrôle se fait contre une AUTRE mémoire que le chiffre jugé, ici nos
  bougies (`tools/audit_chaine.py::controler_variation`). Un motif dit ce qui manque,
  jamais une cause supposée : absent d'un cache ≠ absent du dépôt, absent ≠ négatif.
- **Et la garde elle-même avait le même défaut** (relevé par Abd Moutalib avant la mise
  en ligne) : elle ignorait le dividende détaché. « 0 fausse alerte sur 469 fichiers »
  était vrai et ne prouvait rien : aucun de ces fichiers ne portait de détachement ;
  les 54 de 2026 auraient tous sonné.
- **Règle** : avant de citer un « 0 fausse alerte », compter dans l'échantillon les cas
  où la grandeur bouge légitimement (dividende, split, reprise, introduction).
  Un compte à zéro se dit « non testé ».
- **Encore le 28/12/2026** : « Terme manquant dans les comptes relevés » s'écrivait pour tout ROE
  vide, sur 37 fiches, dont 31 où les chiffres figuraient plus bas. L'audit en avait nommé 9.
  **Règle** : un texte d'absence se tire du registre qui porterait la valeur, et se rejoue sur les
  83 titres (`tests/test_textes_fiches.py`) ; corriger les seuls titres cités laisse les autres.

## Famille 47 — « Le site est en panne » : c'était seulement chez moi (27/12/2026)

- **Ce qui s'est passé** : la Bourse répondait 502 depuis le conteneur, dont le relais
  refuse sa chaîne de certificats incomplète. Noté « site en panne » pendant deux jours,
  alors que le contrôle du soir la lisait chaque nuit sur la machine GitHub.
- **Règle** : une source muette depuis un poste se teste depuis un autre avant d'être dite
  en panne (journal du dernier `verifier_seance`), et le contrôle s'écrit là où elle répond.
- **Piège du bulletin de la cote** : « 21/07/26 361,00 » se lisait 26 361,00. Retirer la
  date avant de lire un montant qui la suit (`pipeline/bulletin_cote.py::lire_ligne_cote`).
- **Piège de l'essai** : `verifier_seance.yml` clone toujours `main` (`ref: main`) ; le lancer
  sur une branche exécute l'ancien code. Essayer depuis une branche jetable où `ref` pointe
  sur elle-même.

## Famille 48 — Un volume recopié ne se voit pas dans le cours (27/12/2026)

- **Ce qui s'est passé** : du 22 au 28/09, 12 titres non échangés gardaient le volume de
  leur dernière séance cotée. Clôtures justes, donc aucun contrôle ne sonnait ; mais la
  médiane des 20 séances était fausse et Promopharm affichait 77,5 au lieu de 69,5.
- **Règle** : une clôture juste ne prouve pas la bougie. Le volume se compare aussi à la
  pièce : 9 546 quantités lues au bulletin de la cote, 58 fausses.

## Famille 49 — Une alerte jamais déclenchée n'est pas testée (27/12/2026)

- **Ce qui s'est passé** : `test_masi_se_recoupe_avec_la_veille` (#488) appelait `warnings.warn`
  sans `import warnings`. Suite verte tant que le MASI se recoupait ; au premier écart, le contrôle
  prévu pour avertir aurait planté et la garde aurait bloqué la publication.
- **Règle** : tout contrôle ajouté est essayé dans le cas où il se déclenche, pas seulement quand
  tout va bien. Noms lus sans être définis cherchés sur les 453 fichiers Python : c'était le seul
  hors `archive/`.

## Famille 52 — Un contrôle qui tolère ce qu'il doit attraper (28/12/2026)

- **Ce qui s'est passé** : le contrôle du soir n'alertait qu'au-delà de trois clôtures fausses.
  Zellidja, seule fausse pendant 21 séances (05/06 au 03/08), n'aurait jamais sonné. Et un bulletin
  non téléchargé donnait un contrôle vert.
- **Règle** : une tolérance se mesure sur le défaut CONNU, pas seulement sur les fausses alertes.
  Ici zéro coûtait deux alertes de plus en trois mois, vraies toutes les deux. Une pièce qui manque
  n'est pas un accord : dite le premier soir, en alerte à la séance suivante.
- **« Proche de » n'est pas un contrôle** : volume × clôture s'écarte jusqu'à 14 % du montant sans
  erreur. Montant ÷ quantité, lui, ne peut pas sortir du plus bas / plus haut : aucun seuil à choisir.
- **Un même champ, deux sens selon l'heure** : `seuil_haut` vaut +3 % en séance (réservation), +10 %
  après la clôture (limite). « Garder la dernière valeur connue » aurait publié la mauvaise.

## Famille 50 — Le moteur va bien, c'est son réveil qui est mort (28/12/2026)

- **Ce qui s'est passé** : la clé GitHub de cron-job.org a expiré le 25/12/2026. Le lundi 28, les
  lancements de 9h55, 10h55 et 11h55 ont reçu un refus 401 ; à 10h55, le site montrait encore le
  25/12. Le risque était écrit dans EN_COURS, sans date : personne n'a été prévenu.
- **Signal** : aucun lancement `workflow_dispatch` à la minute 55 et aucun échec côté GitHub. Un
  refus 401 ne laisse aucune trace dans le dépôt : l'historique est sur cron-job.org.
- **Réparer** (Abd Moutalib seul, jamais de clé dans une conversation) : GitHub, jetons classiques,
  nom de la clé, « Regenerate token » ; cron-job.org, « BVC séance », onglet Avancé, en-tête
  `Authorization` = `Bearer`, une espace, la clé ; enregistrer ; essai attendu : 204.
- **Règle** : un secret qui expire se note avec sa date ET un rappel programmé avant l'échéance.

## Famille 50 — Un ratio juste, resté à l'ancienne date (28/12/2026)

- **Ce qui s'est passé** : quinze titres gardaient dette nette / EBITDA à fin 2025 alors que la
  dette de juin et les trois EBITDA étaient au dossier (SGTM 0,06 au lieu de 0,90 ; Managem 2,12 au
  lieu de 0,93). Le registre `bilan_ebitda_s1_2026.json` n'avait que cinq titres et rien ne le disait.
- **Second défaut, trouvé en croisant les deux fichiers** : T2S divisait par des semestres qui
  comptent la cession de Varian, quand l'exercice l'exclut : 2,04 au lieu de 1,70.
- **Garde** : `tests/test_ratios_dette_a_jour.py` relit toute la cote ; ratio de juin, ou `ecarte` motivé.
- **Contrôle du périmètre (suite de la famille 40)** : chiffre d'affaires de l'exercice moins celui des
  neuf mois publiés. CMGP : 1 141 au T4 contre 591 au T3, signe que l'exercice compte les acquisitions
  en année pleine. Risma sort de la même façon. Un T4 normal n'est pas une preuve, un T4 double est un signal.
- **Reste à lire** : EBITDA semestriels d'ADI, CSR, TQA et JET (dette de juin publiée, EBITDA non
  relevé). LPH, NRJ, WTC et LBG ont leurs chiffres mais pas de fiche de fondamentaux, donc pas de ratio.

## Famille 53 — Un essai mieux équipé que le moteur (28/12/2026, PR #509, avant fusion)

La lecture des bons du Trésor marchait en local, dans la suite et au diagnostic GitHub ; en production elle
aurait échoué à chaque passage, faute de bs4 et de pdfplumber.
**Cause** : l'essai installait ses propres paquets, pas ceux du moteur. **Signal** : un `pip install` écrit
à la main dans un essai. **Correctif** : `diag_sources.yml` installe `requirements_moteur.txt`, et
`tests/test_paquets_moteur.py` suit chaque import du moteur, même écrit dans une fonction.

## Famille 54 — Deux calculs pour un même chiffre à l'écran (29/12/2026)

- **Ce qui s'est passé** : la fiche venait du moteur, la courbe d'un second calcul écrit dans le
  terminal, sur la seule période affichée. Moyennes en retard d'une séance sur 79 titres, MA200 allumée
  sans trait de 5J à 6M sur 74 titres, MACD de sens contraire à la fiche en 3M (CAP, RDS, MDP), bandes
  2,5 % plus étroites. La fiche était juste ; aucun test ne comparait les deux.
- **Signal** : un indicateur qui change de valeur quand on change de période ; un bouton allumé sans trait.
- **Règle** : une période coupe l'affichage, jamais le calcul. Deux calculs d'un même chiffre se
  comparent sur toute la cote, code publié exécuté, absences comprises.
- **Second piège, évité avant fusion** : `recalculer_cache` garde ce qu'il ne sait pas recalculer. En
  changeant la formule de Bollinger, les 81 bandes du cache seraient restées figées pour toujours.
  Changer une formule oblige à reconnaître l'ancienne valeur (`bandes_a_jour`), sans toucher aux corrections.
- **« Cinq jours » n'est pas cinq séances** : avant le premier passage du matin, sept jours calendaires
  n'en contenaient que quatre, et 79 graphiques sur 80 en montraient vingt.
- **Trouvé par la relecture indépendante** : un cours publié sans chandelle enregistrée ajoute une bougie
  à l'écran, que la fiche ne compte pas (45 cas titre-séance sur 444 passages depuis le 07/11). Comparer
  courbe et fiche aussi dans ce cas : la bougie se dessine, aucun calcul ne la prend.
- **Garde** : `tests/test_courbes_egales_fiche.py`.

## Famille 55 — Une PR verte, main rouge une heure après (29/12/2026, #512)

- **Ce qui s'est passé** : la nouvelle formule de Bollinger change deux champs du cache sur 81 titres. La
  garde du moteur refuse tout champ modifié sur un titre dont la série n'a pas bougé : au premier passage
  avec une chandelle nouvelle, publication bloquée (plafond de 3 titres).
- **Pourquoi la PR était verte** : ce contrôle compare à `origin/main`, absent du clone d'une PR (il se
  saute), et aucune chandelle n'avait bougé, donc le cache n'était pas réécrit. La relecture ne l'a pas vu.
- **Règle** : une PR qui change une formule du cache se rejoue sur l'état de la VEILLE au soir, avec la
  séance du jour qui s'ajoute, puis la garde entière. C'est le passage du lendemain matin.
- **Garde** : tolérance limitée à `bandes_a_jour(entrée de main)`, au centime près ;
  `tests/test_serie_et_cache.py::test_la_tolerance_des_bandes_n_accepte_que_le_recalcul_exact`.

## Famille 56 — Le moteur sait, l'écran ne le dit pas (29/12/2026, lot 2)

- **Ce qui s'est passé** : 43 titres étaient marqués « technique non lisible » par le moteur ; la fiche le
  disait dans un bloc replié et affichait au-dessus « tendance forte ▲ » (Auto Nejma, 3 séances sur 60).
- **Règle** : une réserve du moteur s'affiche À CÔTÉ du chiffre qu'elle concerne, et retire les mots qui la
  contredisent.
- **Piège de mesure** : `#sym=SNA` ouvre Stokvis (code officiel de la Bourse), pas Sonasid. Un script qui
  parcourt les fiches passe par `code_bvc` et contrôle le nom affiché.
- **Garde** : `tests/test_titres_peu_echanges_a_l_ecran.py`, avec contrôle négatif.

## Famille 57 — Une date écrite en dur dans un test qui bloque (29/12/2026)

- **Ce qui s'est passé** : `test_un_clic_dans_la_legende…` dessinait sur un axe arrêté au 21/10/2026 et ne
  lisait qu'ADH. Sa première figure a fini par commencer après : figures refusées, restées au 28/12.
- **Règle** : un test qui relit une donnée publiée prend sa date DANS cette donnée, et lit tous les titres.
- **Contrôle** : rejoué sur dix séances, du 31/03 au 28/12/2026.

## Famille 59 — Un contrôle posé à une entrée et pas à l'autre (29/12/2026, Watec et LBG)

- **Ce qui s'est passé** : le moteur écarte les séries de moins de 20 bougies en lisant les fichiers, mais la
  série du jour entrait dans le même cache sans ce contrôle. À chaque passage qui ajoutait une bougie, Watec
  (4 séances) devenait « lisible », confiance 4 ; au passage suivant, confiance 2.
- **Signal** : un état publié qui change d'un passage à l'autre alors que les données du titre n'ont pas changé
  de nature.
- **Règle** : un seuil d'entrée dans un cache vit dans UNE fonction, par laquelle passent toutes les entrées ; et
  un rejeu se compare entre premier et second passage, pas seulement entre avant et après.
- **Piège du correctif** : ranger ces séries ailleurs a d'abord fait lire au score descriptif le fichier de la
  veille ; suite et CI vertes, mais la garde refusait de publier. Seul le rejeu complet, avec une bougie nouvelle, l'a
  vu : le faire AVANT d'ouvrir la PR.
- **Garde** : `tests/test_serie_courte_du_jour.py`.

## Famille 58 — Une colonne « volume » qui change d'unité en cours de série (29/12/2026, lot 3)

- **Ce qui s'est passé** : jusqu'au 22/09 ou au 03/10/2023, 29 titres portent un montant en dirhams (ou le cours
  recopié) dans une colonne qui compte ensuite des titres. Écrasait les barres du graphique, faussait l'OBV
  (IAM « −426 562 349 ») et, par un seuil COMMUN à tout le marché, trois fréquences publiées.
- **Règle** : une série se vérifie dans son UNITÉ avant d'être additionnée ; un raccord entre deux sources se
  juge titre par titre, sur pièce (la date de l'export), pas par une date unique. TGCC était bon, il est gardé.
- **Piège** : un volume faux sur 29 titres change la mesure des autres dès qu'un seuil ou un calendrier est
  calculé sur tout le marché.
- **Garde** : `tests/test_volumes_lisibles.py` (OBV recalculé à part, barres dessinées, contre-épreuve).

## Famille 60 — Un nombre juste, lu à l'envers ou au mauvais moment (30/12/2026, lot 4)

- **Ce qui s'est passé** : l'écart allait du cours vers le niveau, le mot disait l'inverse : « cours en
  dessous · +114,6 % » (SMI). 229 moyennes publiées sur 230, l'autre étant égale au cours. Trois titres suspendus annonçaient les bornes de leur « prochaine
  séance » ; à 11h59, 53 pivots étaient calculés sur une séance en cours.
- **Pourquoi aucun test ne l'a vu** : le test figeait le signe (« 3,04 ») sans le confronter au mot.
- **Règle** : un nombre signé posé à côté d'un mot se teste AVEC ce mot. Un calcul « de la dernière séance »
  dit laquelle, et elle est terminée. Un titre suspendu n'a pas de séance suivante.
- **Piège** : un volume égal au cours, avant l'export de 2023, est un jour sans échange (525 séances) ; il
  faisait de faux contacts dans les supports et résistances de la période TOUT.
- **Garde** : `tests/test_niveaux.py` (`_fautes`, tous les titres, avec contrôle négatif).

**Piège d'essai (30/12/2026)** : un rejeu du moteur dépend des sources du moment. La première source répondant
403, aucune chandelle n'a été écrite, et la garde a refusé « 8 titres comparables » : ni le code ni minuit
n'étaient en cause. Lire les avertissements de source du journal AVANT de chercher un défaut du code. En
production, le même refus après la clôture bloquerait la publication (à traiter à part).

## Famille 61 — La source de tête tombe, et son relais n'écrit pas de chandelle (30/12/2026)

**Ce qui s'est passé.** Le serveur de la source de tête a répondu HTTP 403 vers
00h38 (relevé depuis le conteneur seulement), puis HTTP 521 (serveur éteint) à
partir de 08h48, depuis GitHub comme depuis le conteneur. BMCE était injoignable depuis
le 28/12 au moins. Le moteur ne s'est pas arrêté : ses passages réussissaient,
mais en « sans séance », IDBourse n'étant rafraîchie qu'APRÈS la clôture.

**Ce qui allait casser.** Au premier cours daté du jour, IDBourse aurait fourni
les prix sans les chandelles : cours et dernière bougie en désaccord sur tout
le marché, donc garde en refus et séance entière perdue (rejoué le 30/12 :
8 titres comparables pour 20 exigés). Et 9 titres sans échange portaient déjà
la date du 29/12, IDBourse datant toute sa liste du jour.

**Mesure avant de corriger.** Séance du 29/12 : ouverture, extrêmes, clôture et
quantité d'IDBourse égaux aux nôtres sur 62 titres sur 62.

**Parade.** `update_data._relais_idbourse` : seulement quand la source de tête
est muette, une ligne IDBourse échangée peut écrire sa bougie ; une ligne sans
échange, ou qui recopie la veille, est redatée. `tests/test_relais_idbourse.py`.

**Ce que le relais ne donne pas.** Les titres absents d'IDBourse ou périmés chez
elle (LHM, STR, NRJ, LPH, WTC, LBG le 29/12), le montant échangé, les limites
de séance. En séance, IDBourse sert encore la veille : le site attend la clôture.

**Signal.** « CDG Capital Bourse muette » au journal, puis « Relais IDBourse :
N titres échangés ».

**Règle : une chaîne de repli se teste maillon coupé, jusqu'à la publication —
pas seulement jusqu'au prix.**

**Suite, le même jour : le site officiel passe devant IDBourse.** Décision du
product owner. `pipeline/bourse_officielle.py` lit la page des actions de la
Bourse, seulement quand la source de tête est muette. Trois leçons :

- **« Injoignable depuis Actions » était faux.** Le serveur répond ; il n'envoie
  pas son certificat intermédiaire, et `curl` l'affichait comme une panne (000).
  Certificat fourni dans `pipeline/certs/`, vérification TLS entière : 84
  actions lues depuis GitHub le 30/12. Un code 000 ne dit pas QUI a échoué.
- **La page dit le jour où on la lit, pas la séance qu'elle montre.** La date se
  prouve sur le contenu (`dater`) : copie de nos bougies, ou séance ouverte.
- **Un état du marché se compare à la date de l'indice avant d'être publié.** La
  docstring de `_etat_marche` le promettait, le code ne le faisait pas : la
  largeur et le montant du 29/12 sortaient à côté du MASI du 30/12.
- **Droits** : les mentions légales du site exigent un accord écrit. Le relais
  est provisoire et la demande reste à faire.

**Suite, le soir même : l'alarme sonnait à tort.** Le contrôle du soir demandait la date de séance à la source
de tête, qui lui refusait la réponse (403) même après son retour ; et la Bourse a servi un bulletin coupé à
17 h 58, parce qu'elle réécrit ce fichier plusieurs fois dans la soirée. Les cours publiés étaient justes.
- **Règle** : un contrôle a lui aussi un relais. Un fichier reçu se vérifie jusqu'à sa dernière ligne avant
  d'être lu ; incomplet, il est « non lu », ni « conforme », ni « faux ».
- **Garde** : `tests/test_controle_du_soir_sans_fausse_alerte.py`.

## Famille 62 — Un outil de tracé qui ne regarde pas le mouvement (30/12/2026, lot 5)

- **Ce qui s'est passé** : le Fibonacci prenait toujours le plus haut pour point 0. Sur 3 mois, 53 séries sur 83
  finissent par une baisse : elles se lisaient à l'envers. Sur 3 ans, 26 portaient des niveaux sous zéro, qu'aucun
  cours ne peut atteindre. Watec, cinq séances, tenait à une séance près d'un graphique vide. Un bouton allumé pouvait ne
  rien tracer sans un mot (MA200 de six titres).
- **Pourquoi aucun test ne l'a vu** : la convention était testée sur UNE capture, une hausse. Aucun test ne
  passait toute la cote, ni une baisse.
- **Règle** : une convention apprise sur un exemple se teste aussi sur son contraire. Un prix calculé se borne
  à ce qui peut exister. Un calque vide dit pourquoi.
- **Garde** : `tests/test_periodes_et_fibonacci.py`.

## Famille 63 — Des chiffres justes que personne ne peut lire (31/12/2026)

La fiche donnait quinze chiffres exacts et aucune réponse. L'explication des calques n'existait qu'au survol de la
souris, donc jamais sur téléphone ; deux calques partageaient la même couleur trois fois ; « range ▼ » et « +94/-6 »
n'étaient traduits nulle part.
- **Règle** : tout sigle affiché s'explique au toucher ; une phrase dit l'essentiel avant les chiffres ; une couleur ne
  sert qu'à un calque ; ce qui est rare se replie. Vérifier au doigt, à 390 px, pas à la souris.
- **Garde** : `tests/test_lecture_technique.py`, sur tous les titres.
- **Suite, même jour** : la garde a isolé CTM à 11 h. Le test écrivait +DI 8,5 avec `:.0f` (8, arrondi au pair) et
  l'écran avec `toFixed` (9). Un test qui relit un nombre affiché l'accepte **à la moitié près** et se rejoue avec
  toutes les valeurs à ,5 : un test de garde faux prive un titre de son cours.

## Famille 64 — Un mot pris pour un sens (01/01/2027)

« Résultats de l'emprunt obligataire » a été compté comme un dépôt de comptes : le briefing du 31/12 annonçait deux
dépôts de résultats, il n'y en avait qu'un. Cinq titres AMMC sur 132 étaient dans ce cas, et pour CMT il masquait
le dernier vrai dépôt, celui du 27/09. Les actualités avaient la même faute dans une seconde règle.
- **Règle** : un mot-clé se juge avec son complément, et la définition vit à un seul endroit
  (`depots_ammc.est_depot_de_resultats`). Liste d'exclusions fermée : un libellé inconnu reste retenu.
- **Garde** : `tests/test_resultats_operation.py`, sur les 323 titres réels figés.

## Famille 65 — Une base annuelle crue sur parole (01/01/2027)

**Trouvé avant l'incident**, en relisant le « depuis le 1er janvier » du MASI
(−13,39 % au 31/12/2026). Le chiffre se calcule sur la base servie par la
source (`CoursPremiereCotation`), que rien ne confrontait à notre propre
clôture du 31 décembre. Une source en retard d'un jour aurait fait publier, le
4 janvier, la baisse de toute l'année 2026 comme celle de 2027.

**Parade** : `marche_history.controler_base()` exige que la base soit la
clôture de décembre enregistrée (MASI : `masi_history.json` ; MASI 20 :
`clotures_masi20` de `marche_history.json`). Sinon la case reste vide et
`ytd_motif` dit pourquoi.

**Signal** : tout chiffre « depuis une date » dont le point de départ vient de
la source. Le confronter à ce que nous avons enregistré à cette date.

## Famille 66 — Un titre compté deux fois par son ancien code (01/01/2027)

`TGC.json`, ancien code de TGCC, portait 493 séances aux mêmes clôtures que `TGCC.json`. Les mesures lisent
tous les fichiers du dossier : TGCC pesait double dans les quatre fréquences publiées (cassure 139 cas au lieu
de 136, surachat 140 au lieu de 134, repli 201 au lieu de 193). Un test **attendait** ce fichier en trop.
- **Cause** : `collect_history_bvcscrap.py` nommait le titre d'après l'export (`TGC.xlsx`) sans passer par la cote.
- **Règle** : un dossier lu en entier ne contient que des titres de la cote. Un test qui inscrit une anomalie
  comme attendue la protège.
- **Garde** : `tests/test_serie_unique.py` (aucune série copie d'une autre, l'ancien code ne revient pas).

## Famille 67 — Un passage republie sa vieille copie par-dessus une correction (01/01/2027)

Un robot part d'une copie de main, calcule 7 à 14 minutes, puis se recale (`git reset origin/main`, qui laisse
le dossier de travail en l'état) et ajoute des dossiers entiers. Tout fichier corrigé entre-temps sur main, et
qu'il n'avait pas touché, repartait dans sa version d'avant. Cas réels : 17/08/2026 (19 cours reculés), 19/08 (57).
- **Cause** : on publiait un dossier, pas ce que le passage avait changé. La correction du 25/08 ne visait que v9.
- **Règle** : un écrivain relève ce qu'il a changé AVANT de se recaler ; le reste suit main. Même fichier changé
  des deux côtés : on n'écrase pas, on relance une seule fois.
- **Garde** : `pipeline/publication.py`, `tests/test_publication.py` (deux écrivains dans un vrai dépôt git ; tout
  workflow qui se recale sur main doit passer par l'outil).
