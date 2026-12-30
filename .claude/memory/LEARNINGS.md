# Apprentissages durables — BVC Analyzer

> Ouvert le 28/08/2026. Ce que le projet a appris et qui ne doit pas se reperdre.
> À distinguer d'`ERRORS.md` : ici on note ce qui est VRAI, pas ce qui a raté.

---

## Sur le marché marocain

- **La BVC plafonne la variation à ±10 % par séance — SUR LE COURS D'UNE
  SOCIÉTÉ, pas sur l'indice** (R10). Toute variation calculée au-delà sur un
  titre est une erreur de données, jamais un mouvement réel. C'est un invariant
  réglementaire, donc un contrôle fiable et gratuit.
  - ⚠️ **Le MASI n'est pas soumis à ce plafond.** Précision d'Abd Moutalib le
    05/09/2026, après que j'aie justifié un contrôle sur l'indice « par R10 ».
    Le seuil de ±10 % sur l'indice reste défendable comme **borne dérivée** —
    une moyenne pondérée de titres chacun plafonné ne peut pas excéder le
    plafond — mais c'est une conséquence arithmétique, pas la règle, et elle
    tomberait si la composition changeait en séance.
  - **Leçon générale : ne pas invoquer une règle pour justifier un contrôle
    qu'elle ne couvre pas.** Le contrôle était bon, sa justification fausse ;
    c'est ainsi qu'un seuil finit par être appliqué là où il n'a pas de sens.
  - Amplitude réellement observée du MASI sur 185 séances (déc. 2025 →
    sept. 2026) : **-5,63 % le 03/03/2026, +4,46 % le 15/06/2026**.
- **Les jours fériés marocains sont en partie lunaires.** Le Mawlid n'a pas de
  date fixe et n'est confirmé par décret que peu de temps avant. **Ne jamais
  coder une liste de fériés complète** : elle vieillira sans prévenir. Seules
  les dates grégoriennes fixes sont dans `JOURS_FERIES_FIXES` ; le reste se
  déduit des données.
- **Une séance réelle ne reproduit jamais toutes les clôtures au centime près.**
  C'est le signal statistique le plus sûr dont dispose le projet : 71/71 un jour
  férié contre 6/44 un jour coté. La marge est telle qu'un seuil à 95 % ne peut
  pas se tromper de côté.
- **Beaucoup de titres sont très peu liquides** — quelques dizaines d'actions par
  séance. `chg=0` avec `vol>0` y est normal, pas suspect.

## Sur les sources

- ⚠️ **IDBourse peut rester bloquée sur la séance précédente pendant des
  heures.** Relevé le 31/08 par `veilleur-sources` : plus de deux heures après
  la clôture du lundi, ni `get_all_data` ni `masi-data` n'avaient une seule
  ligne datée du jour — 84 lignes sur 92 encore au vendredi. Le pipeline l'a
  correctement écartée (zéro ticker en source `idbourse` fraîche), mais la
  **capitalisation boursière** en dépend seule et se calcule alors sur le cours
  de la veille, sans drapeau propre pour le signaler.
- ⚠️ **CDG ne sert pas 80 titres sur 81 mais environ 65**, dont 63 avec un
  cours — chiffre stable sur quatre runs vérifiés du 27 au 31/08. La règle R3
  du CLAUDE.md annonce « 80/81 appariés » : c'est le taux d'APPARIEMENT du
  référentiel, pas la couverture d'une séance. Ne pas confondre les deux.

- **Aucune source n'est indépendante par défaut.** CDG et Wafabourse partagent
  l'éditeur `nt-soft.ma`, la convention de nommage et jusqu'à la faute de frappe
  « CoursDeReferance ». Leur accord ne prouve rien. BMCE (groupe Bank of Africa)
  est aujourd'hui la seule source techniquement distincte.
- **IDBourse est irremplaçable pour une seule raison** : elle est la seule à
  fournir la capitalisation boursière, absente des 26 champs de CDG.
- **Le contrôle d'accès d'IDBourse est un contrôle de provenance, pas d'IP.**
  Sans en-tête `Referer`, `/api/proxy/*` renvoie 403 depuis n'importe quelle
  machine. Un `curl` nu qui échoue ne prouve aucun blocage géographique.
- **Un navigateur ne peut pas envoyer de `Referer` choisi** — c'est un en-tête
  interdit au sens de la norme. Aucun proxy CORS public ne rétablira donc une
  couche temps réel ; seul un intermédiaire qu'on contrôle le pourrait.
- **95 % des prix viennent de sources qui cherchent à filtrer leurs appelants.**
  La fragilité est technique et contractuelle. Le vrai chantier stratégique est
  un accès légitime, pas une machine de collecte plus astucieuse.

### La BVC elle-même — `casablanca-bourse.com/market-data/cours` (04/09/2026)

Relevé sur la page officielle, imprimée depuis un poste marocain (le domaine
est injoignable depuis le conteneur : TLS coupé à la poignée de main, tunnel
fermé code 1006 — ce n'est pas testable d'ici, seulement de là-bas).

- **La BVC publie l'historique par instrument, gratuitement, sur 3 ans**, avec
  un bouton **« Télécharger les données (Excel) »**. Au-delà de 3 ans, il faut
  passer par l'offre Market Data payante (« Obtenir un devis »).
- ⚠️ **C'est une page par titre, pas un instantané du marché.** Elle ne
  remplace pas la chaîne de collecte : il faudrait 81 requêtes pour une séance.
  Sa valeur est celle d'un **juge de paix**, au même titre que le bulletin CDG,
  et avec une autorité supérieure — c'est l'opérateur du marché lui-même.
- **La BVC compte 81 actions.** Chiffre affiché sur la page, « Nombre total
  d'actions / Instruments disponibles ». Cela tranche l'hésitation 77/80/81 du
  projet **du côté du référentiel** : `TICKERS_ALL` (81) est le bon univers.
  Attention, cela ne dit rien de la couverture d'une séance donnée.
- **Elle ne liste que les séances où l'instrument a réellement coté.** Pour ADI
  du 01/08 au 04/09 : 19 séances, sans les 20, 21, 25 et 26/08. C'est
  exactement l'information qui manque au projet — « ce titre a-t-il coté ce
  jour-là ? » — et qu'on déduit aujourd'hui par des détours statistiques.
- **Recoupement du 04/09, ADI, 10 séances : 10 dates et 10 ouvertures
  identiques aux nôtres.** Aucune séance inventée, aucune manquante. C'est le
  premier contrôle de nos chandelles contre l'opérateur du marché lui-même.
  ⚠️ Et c'est ce même recoupement qui a révélé l'incohérence OHLC — cf.
  `ERRORS.md`, famille 7 : ce qu'on cherche à confirmer n'est pas toujours ce
  qu'on trouve.
- **30/12/2026 — et depuis GitHub Actions aussi**, avec le certificat fourni par
  `pipeline/certs/sectigo_dv_r36.pem` (lecteur : `pipeline/bourse_officielle.py`).
- ⚠️ **29/10/2026 — le domaine est joignable depuis le conteneur ; c'est sa
  chaîne TLS qui est incomplète.** Le serveur n'envoie que son certificat
  (`*.casablanca-bourse.com`, émis par « Sectigo Public Server Authentication
  CA DV R36 ») sans l'intermédiaire : curl répond « unable to get local issuer
  certificate ». Parade SANS désactiver la vérification : récupérer
  l'intermédiaire sur crt.sh (`https://crt.sh/?d=4267304690`, émis par la
  racine R46 du magasin système), l'ajouter au paquet de CA
  (`cat /root/.ccr/ca-bundle.crt r36.pem > bundle.pem`) et passer
  `--cacert bundle.pem`. La page d'accueil liste alors les avis récents
  (`/sites/default/files/avis/AAAA-MM/av-AAAA-NNN_fr.pdf`) et les notes
  d'information (`/sites/default/files/pemetteur/…`). C'est ainsi qu'a été
  trouvé le calendrier de l'OPA CMT (avis AV-2026-134).

## Sur l'infrastructure

- **Le déclencheur `schedule` de GitHub n'est pas un rendez-vous.** Mesuré :
  30 à 50 minutes de retard le 24/08, puis **2 à 8 heures** les 26–28/08 — le
  cron de 17h00 UTC parti à 01h12 le lendemain. Un produit dont la promesse est
  horaire ne peut pas reposer dessus seul.
  ⚠️ **Le 31/08, DEUX créneaux de journée n'ont pas été déclenchés du tout** —
  ni 08h40 ni 14h45 UTC. Ce n'est plus du retard, c'est une absence. Les deux
  séances ont dû être déclenchées à la main. Ne jamais supposer qu'un cron est
  parti : le vérifier.
- **Pour un bulletin J+1, l'échéance est 8h du matin, pas l'heure du cron.**
  Un run qui aboutit à 1h du matin publie à temps — c'est ce qu'a fait celui du
  samedi 00h47, tenant la promesse avec sept heures de retard. C'est ce constat
  qui justifie la redondance du soir (18h, 20h, 22h) plutôt qu'une course à la
  ponctualité qu'on ne gagnera pas.
- ⚠️ **Une alarme attachée à un run ne peut pas s'alarmer d'une absence de run.**
  `verifier_seance` est solide quand il tourne, mais il ne tourne que si un run
  part. Le jour où rien ne part, rien ne prévient. Le seul remède est un
  observateur EXTÉRIEUR à la plateforme d'exécution.
- **Le quota de publication de GitHub Pages est la ressource rare du projet**,
  environ 10 reconstructions par heure. Chaque commit le consomme. Un contrôle
  qui commiterait chaque jour consommerait ce qu'il protège.
- **Un `git diff --cached --quiet` ne protège pas d'un horodatage.** Mesuré le
  20/11/2026 sur 30 jours : 35 commits `data:` un week-end ou un férié, dont
  aucun ne changeait un cours — `updated`, `timestamp`, une fenêtre `h90`
  calendaire suffisaient à rendre le fichier « modifié ». La question n'est pas
  « le fichier a-t-il changé ? » mais « y a-t-il une séance nouvelle à dire ? »,
  et elle se déduit des données (`pipeline/garde_hors_seance.py`, lot 3.3),
  jamais d'un calendrier.
- **Casablanca est à UTC+1 toute l'année.** `datetime.now()` sur un runner GitHub
  donne l'heure UTC : l'étiqueter `+01:00` produit une heure fausse en permanence.

## Preuves de justesse — recoupements au bulletin CDG

- **Séance du 31/08/2026 : 70 titres comparés, ZÉRO écart.** Pas « inférieur à
  0,1 % » — exactement 0,000 % sur chaque titre. Premier recoupement complet
  d'une séance produite par la chaîne à trois sources (CDG 63 + BMCE 10 +
  IDBourse 6), et par un moteur refactoré trois fois dans la journée.
  Les 19 titres du MASI 1 sont couverts : 18 ont coté et concordent, CMT n'a pas
  coté — ce que nos données disaient déjà (`stale`, source `candles`).
  Les 11 titres non comparés affichent tous `cours = 0.0` au bulletin : ils
  n'ont pas coté. Ce n'est pas un trou de couverture, c'est le marché.
- ⚠️ **Le bulletin « Indices » ne contient PAS la valeur des indices** — malgré
  son titre. C'est un tableau par instrument. L'indice MASI n'est donc pas
  vérifiable par cette pièce ; il faut une autre source pour le recouper.
- ⚠️ Rappel confirmé une fois de plus : le titre du bulletin porte la date de
  **publication**. « Indices du mardi 1er septembre » contient la séance du
  lundi 31 août.

### Maroclear — le dépositaire central, et notre meilleur référentiel d'ISIN

Relevé le **05/09/2026** sur `maroclear.com/fr/data-services/referentiel/valeurs`
(classe E, type S, statut ACTIVE), 81 valeurs, apporté par Abd Moutalib.

- ⚠️ **Passer par `IDB_TICKER_MAP` avant toute comparaison.** Les codes de
  Maroclear sont ceux de la BVC : leur `SNA` est **Stokvis**, pas Sonasid.
  Sans traduction, la comparaison est fausse sur une dizaine de titres.
- **78 de nos 80 ISIN concordent**, et **les 15 corrections accumulées depuis
  juillet sont TOUTES confirmées** — RIS, RDS, SMI, SRM, STR, SAF, SLM, NEJ,
  S2M, SNP, TMA, TQA, ZLD, STK, MNG post-split, et **MRL**, celui qui avait
  été tranché par l'arithmétique le 01/09 sans confirmation extérieure. La
  méthode du recoupement par le calcul est validée après coup.
- **`TIM` est radié.** Ni le symbole ni son ISIN `MA0000011686` n'apparaissent
  au référentiel des valeurs actives. Le doute datait du 02/07 ; il est levé.
- ⚠️ **Deux écarts restent ouverts** — `CFGB` (nous `MA0000012627`, Maroclear
  `MA0000011983`) et `SOT` (nous `MA0000012833`, Maroclear `MA0000012502`).
  Le cas SOT est le plus suspect : notre ISIN était déjà « introuvable dans le
  référentiel Médias24 » au 02/07. Deux sources indépendantes ne le trouvent
  donc pas. **Non corrigés — R2 exige l'accord explicite d'Abd Moutalib.**
- ⚠️ **`SAM` (SAMIR) est listé ACTIF chez Maroclear**, alors que la règle 4 du
  CLAUDE.md le dit radié/suspendu. Statut de dépositaire ≠ statut de cotation :
  un titre peut exister sans coter. Ne pas en conclure qu'il faut le réintégrer.
- Un ISIN faux ne corrompt plus les **prix** depuis que CDG et BMCE apparient
  par code et par nom — mais il corrompt tout ce qui est indexé par ISIN.
  SOT cotait 377 DH le 04/09, dans sa fourchette de référence, malgré un ISIN
  probablement erroné : **une donnée juste ne prouve pas que la clé est bonne.**

- **Pour valider une identité, chercher un recoupement ARITHMÉTIQUE, pas un
  second avis.** L'ISIN de Maroc Leasing est resté douteux deux mois parce qu'on
  cherchait une source qui le confirme. Ce qui a tranché le 01/09 n'est pas le
  code lu sur une fiche, c'est que `capital social ÷ valeur nominale` donne un
  nombre de titres qui, divisant la capitalisation publiée, redonne exactement
  notre cours. Deux sources peuvent se tromper ensemble — un calcul qui boucle,
  non. Réutiliser cette méthode pour TIM, seul ISIN encore non résolu.

## Sur la conception du produit

- **L'honnêteté est la fonctionnalité.** Le bloc `_meta`, l'indicateur de
  confiance 0–5 et le refus d'émettre un signal sous confiance ≤ 1 constituent le
  vrai avantage concurrentiel — pas le scoring lui-même.
- **Une alarme toujours allumée n'alerte plus.** Tout contrôle doit être conçu
  pour être vert en fonctionnement normal, sinon il sera ignoré puis désactivé.
- **Un contrôle doit se déduire des données, pas d'un calendrier écrit à la
  main** — c'est ce qui le rend durable.
- **Une identité fausse est pire qu'une identité manquante.** Mieux vaut un titre
  non apparié qu'un titre apparié à la mauvaise société.

## Sur la méthode de travail

- **Petits pas vérifiés** (R7) : dix améliorations mesurées valent mieux qu'une
  refonte risquée.
- **Archiver plutôt que supprimer** (dossier `archive/`).
- **Ne jamais commiter un `data.json` produit localement** si celui de production
  est plus riche : BMCE n'est pas joignable depuis un conteneur Claude, et le run
  local couvre donc moins de titres. C'est une régression R1 déguisée en mise à
  jour.
- **Extraire avant de tester.** La logique enfouie dans `run()` (768 lignes,
  126 variables locales) n'est pas testable ; sortie en fonction nommée, elle se
  vérifie en une seconde. Le cliquet de séance et l'arbitrage MASI l'ont prouvé
  le 28/08.

## Sur le corpus WhatsApp (02/09/2026)

> Historique : corpus et NLP supprimés de l'arbre les 28-29/10/2026 (PR #312,
> #314, #316). Cette section et les trois suivantes décrivent ce qui existait ;
> les leçons de méthode restent valables.

- **Un filtre de bruit se justifie par une mesure, jamais par l'intuition.**
  Le hors-sujet football semblait un nettoyage évident. Mesuré : 3 953 messages
  de football dans 919 372, mais seulement **111 mentionnent aussi un ticker**
  — 0,23 % du corpus réellement scoré. Le filtre est juste, il ne change
  presque rien. L'écrire était bon marché ; en attendre un effet visible aurait
  été une erreur.
- **⚠️ Le danger d'un filtre n'est pas ce qu'il laisse passer, c'est ce qu'il
  détruit.** Les mots « évidents » sont des pièges mesurés : « but » est à
  97 % « dans le but de », « transfert » à 99 % un virement bancaire, « match »
  à 92 % « ça match avec ». Les inclure aurait supprimé ~2 900 messages pour
  n'écarter que ~150 de football : **19 messages financiers détruits par
  message de foot**. `TERMES_ECARTES_A_DESSEIN` et son test figent ce constat.
- **Vérifier les collisions de sigles avant d'écrire un filtre par mots-clés.**
  Les clubs marocains portent des sigles (RCA, WAC, MAS, FAR, FUS, RSB) qui
  auraient pu heurter un ticker BVC. Vérifié sur les 110 sigles connus : aucune
  collision. La vérification a coûté une minute ; la collision aurait coûté un
  titre entier.
- **Un drapeau posé et jamais lu ne protège rien.** `is_spam` est calculé par
  `phase1_parser` depuis l'origine et **consommé nulle part**. Le filtre
  hors-sujet est donc appliqué dans `_explode_tickers` — le passage obligé de
  toute métrique par titre — et non en phase 1 où il aurait été décoratif.
  Même défaut que le drapeau `suspect` ignoré par son appelant (28/08).
- **Seuls 48 832 messages sur 919 372 mentionnent un ticker** (5,3 %), et
  67 titres seulement sont cités. C'est le vrai plafond du pilier NLP : le
  corpus est vaste, la matière exploitable l'est beaucoup moins.

## ⚠️ Données personnelles dans le dépôt public (02/09/2026)

- **Le dépôt est PUBLIC et contenait les noms de 2 013 personnes.**
  `whatsapp_analysis/output/smart_money_ranking.csv` et `network_metrics.csv`
  étaient versionnés depuis le 5 juin 2026 (purgés de l'historique le 03/09 ;
  dossier entier supprimé de l'arbre le 29/10/2026) et portaient les noms
  WhatsApp réels des membres du groupe, associés à un jugement de compétence (taux de réussite,
  alpha, régularité) et à leur influence dans le réseau. **Deux entrées sont
  des numéros de téléphone en clair.**
- Ces personnes n'ont pas consenti à ce traitement. Sur le plan légal c'est un
  traitement de données personnelles non déclaré (CNDP) ; sur le plan pratique
  c'est ce qui fait perdre l'accès au groupe le jour où quelqu'un le découvre —
  et le groupe était la seule source du pilier NLP (supprimé le 28-29/10/2026).
- **Règle désormais : aucun nom, numéro ou identifiant direct ne doit atteindre
  un fichier du dépôt.** Les sorties NLP devaient être pseudonymisées (`M0417`)
  avant tout commit — sans objet depuis le retrait du NLP, la règle générale
  demeure. La table de correspondance reste hors dépôt. Le moteur n'a
  besoin que de la performance d'un membre, jamais de son identité.
- ⚠️ Retirer les noms des fichiers ne suffit pas : ils restent dans l'historique
  git. Un effacement réel demande une réécriture d'historique.

## Sur le filtrage du corpus (02/09/2026)

- **Décision du product owner : aucun filtre thématique.** Le filtre football
  écrit puis retiré le même jour. La mesure qui l'avait motivé reste valable et
  documentée plus haut ; c'est le choix produit qui a tranché, pas la mesure.
  Ne pas le réintroduire sans instruction explicite.

## Sur la lecture des drapeaux « périmé » (02/09/2026)

- **Dix titres périmés un soir n'est pas une anomalie.** Vérifié le 02/09 :
  sept portaient un volume identique AU TITRE PRÈS à celui de la veille, pour
  une clôture identique (MRL 15 titres à 389,55 deux jours de suite, UNI 200 à
  173,00). La source rejoue sa séance précédente ; `_est_rediffusion` les
  attrape correctement. Les trois autres ont `vol=0` — R9 littérale.
- **⚠️ Ne pas conclure d'un `prix_asof` daté du jour que le cours est frais.**
  C'est la date que la SOURCE annonce, pas la preuve d'une cotation. Neuf des
  dix périmés du 02/09 portaient la date du jour. Le volume est le juge, pas
  la date.
- **⚠️ Un titre MASI 1 périmé n'est pas forcément une régression R1.** CMT
  affichait `vol=0` le 02/09 : il n'a réellement pas coté. C'est un fait de
  marché, pas une défaillance de collecte. R1 exige que le titre reste
  accessible et renseigné — il l'était.
- **Ne pas prendre le diagnostic d'une autre session pour argent comptant.**
  Une session lancée sur une copie locale a signalé « DLM et DIS absents de
  bvc_config.py, à documenter ». Les deux y sont, avec ISIN et raison sociale
  (Delattre Levivier Maroc, Diac Salaf). Vérifier avant d'agir.

## Le fil de discussion vaut douze fois la mention (03/09/2026)

**Idée d'Abd Moutalib, mesurée et confirmée.** Compter les messages qui
*contiennent* le code d'un titre sous-estime la matière d'un facteur douze.
Quand quelqu'un écrit « ADI ? », les quinze messages suivants parlent d'ADI
sans jamais le nommer — un lecteur humain suit le fil, notre compteur le
jetait.

Mesure sur les 919 372 messages, fil suivi tant que l'écart entre deux
messages reste sous 10 minutes et qu'aucun autre titre n'est cité :

    messages exploitables      48 832  →  591 430     (×12,1)
    part du corpus utilisée       5 %  →      64 %
    taille médiane d'un fil                11 messages

Et surtout, le chiffre qui décidait de tout :

    titre    mentions/jour        fil/jour
    ADI            4          →      49
    RDS            4          →      58
    ADH            3          →      35

    titres avec ≥10 messages/jour :  0  →  15
    (ADH ADI ATW CIH CMT HPS IAM JET MDP MNG MSA RDS SMI SNA TGCC)

**Conséquence : un sentiment quotidien par titre est possible sur 15 valeurs.**
La conclusion inverse, tirée le 02/09, reposait sur un comptage littéral et
était fausse.

⚠️ **C'est une heuristique, pas une vérité.** Un fil peut dériver sans citer
d'autre titre, et le seuil de 10 minutes est arbitraire (30 min donne ×15,1).
À valider en relisant des blocs à l'œil avant d'en faire un signal publié.

⚠️ **Leçon de méthode** : une mesure qui contredit l'intuition du propriétaire
du produit doit être suspectée AVANT d'être opposée. Il connaît son corpus ;
ici il savait comment se lit une discussion, et le compteur ne le savait pas.

## Sur les données personnelles (03/09/2026)

- **Un jeu de test ne porte jamais l'identité d'une personne réelle.** Inventer
  un nom coûte trois secondes ; le retirer de 106 commits a coûté une journée.
- **Un commentaire qui explique comment on protège quelqu'un ne le nomme pas.**
- **⚠️ Vérifier le RÉSULTAT, jamais le message de l'outil.** `git filter-repo`
  a annoncé « Completely finished » deux fois de suite sans avoir nettoyé quoi
  que ce soit. Seule la relecture du dépôt réécrit l'a montré.
- **Supprimer un fichier ne l'efface pas de git.** Cela ajoute un commit qui
  dit « ce fichier n'existe plus » ; toutes les versions passées restent
  lisibles en deux clics. C'est la question qu'a posée Abd Moutalib, et c'est
  le piège central de git.
- **Après une réécriture d'historique, contrôler TROIS endroits distincts** :
  les branches, les tags, les références de pull requests. Un seul oublié
  maintient tout le reste en vie — le tag `v1.0-data` retenait 164 commits.
- **Purger un fichier vaut mieux que le réécrire ligne à ligne**, quand c'est
  une sortie régénérable : 21 secondes contre 75 minutes, et le résultat est
  total au lieu d'être approché.
- **Ne pas confondre « introuvable » et « effacé ».** Après réparation, un
  clone normal ne donne rien — mais les objets existent encore. Le dire
  autrement serait mentir au propriétaire.

---

## Lire un rapport financier déposé à l'AMMC (16/09/2026)

Relevé en portant le P/BOOK de 4 titres à 29. Rien de tout cela n'était
devinable ; tout a coûté un aller-retour.

- **« Servi en PDF sous le nom attendu » ne veut pas dire « c'est le
  rapport ».** `Auto_Hall_RFA_2025.pdf` existe bel et bien sur le site de
  l'AMMC — et c'est le communiqué d'UNE page annonçant que le rapport est
  disponible **ailleurs**. Une vérification d'existence n'est pas une
  vérification d'identité. Le poids du fichier suffit à les séparer : 244 ko
  contre 1,09 Mo pour le plus léger vrai rapport.
- **L'ordre des colonnes n'est pas constant, y compris DANS UN MÊME
  RAPPORT.** Chez Addoha, la page 9 donne « 2025 puis 2024 » et la page 26
  l'inverse. Mutandis et Risma placent l'exercice clos en SECOND. Prendre « le
  premier nombre » revient à tirer l'exercice au sort — et les deux chiffres
  étant du même ordre, rien ne le signale ensuite.
- **L'unité ne se devine pas, elle se tranche sur la page.** Les rapports
  publient en MAD, en KMAD ou en MMAD. Le juge est un fait déjà connu qui
  figure sur la même page : le Capital du bilan divisé par la valeur nominale
  redonne le nombre d'actions, que la capitalisation confirme. Chez Aradei, le
  « résultat net par action » et le résultat part des propriétaires bouclent à
  12 568 milliers de titres — l'unité tombe toute seule.
- **Deux colonnes voisines se recollent à l'extraction du texte, et la
  SYMÉTRIE les sépare.** Rien dans « 901 142 608 722 030 805 » ne dit où l'une
  finit ; mais deux colonnes d'un même tableau portent des montants du même
  ordre, donc le même nombre de groupes de trois chiffres. Un recollage a un
  nombre PAIR de groupes et se coupe au milieu. Vérifié sur six cas.
- **Un montant entre parenthèses est négatif.** Stokvis a des fonds propres
  part du groupe de −97,2 MDH. Lus positifs, ils auraient produit un
  price-to-book là où la réponse juste est qu'il n'y en a pas.
- **Une étiquette comptable n'est pas normalisée.** « part du groupe », « part
  groupe », « (Part du Groupe) », « consolidés Part du Groupe »,
  « attribuables aux actionnaires ordinaires de la société mère » : cinq
  formes pour la même ligne. Un motif rigide en manquait deux sur sept.
- **Ce qui SÉPARE compte plus que ce qui relie.** « d'ensemble », « des
  minoritaires », « total » désignent d'autres lignes du même bilan. Chez
  Addoha les trois se suivent — 9,48 / 0,93 / 10,41 milliards — et rien dans
  leur forme ne les distingue. Prendre le total sous-estimerait le P/BOOK,
  c'est-à-dire ferait paraître le titre moins cher qu'il n'est.
- **Distinguer « le fait est absent » de « le document est illisible ».** Le
  rapport 2025 de Dari Couspate est un scan : 49 pages, zéro caractère. Ce
  n'est pas la même information, et cela n'appelle pas le même travail.

## Une OPA obligatoire remet la référence de cours (16/09/2026)

> Cas d'école complet, pièces AMMC à l'appui :
> `docs/CAS_ECOLE_OPA_ET_REPRISE_DE_COTATION.md`.
> Pièces : `datasets/pieces_ammc/`.

- **Franchir 40 % des droits de vote OBLIGE à déposer une OPA** (loi 26-03,
  art. 18). L'acheteur ne la choisit pas ; un pacte d'actionnaires suffit à la
  déclencher. L'AMMC fait alors **suspendre la cotation** (art. 30), et la
  suspension dure le temps de l'examen — deux mois pour CMT.
- **Le prix de l'offre n'est pas une prime, c'est une moyenne pondérée.** Dans
  une OPA *volontaire*, l'acheteur séduit le marché et offre au-dessus du
  cours. Dans une OPA *obligatoire*, le prix est encadré par une analyse
  multicritère examinée par l'AMMC. Pour CMT : cours moyen pondéré 12 mois
  2 523 MAD (50 %) et transaction de référence hors marché 1 910 MAD (50 %),
  soit **2 217 MAD**. Le cours de bourse ne pèse que la moitié.
  - **Conséquence contre-intuitive : une OPA peut faire BAISSER la référence.**
    Le porteur attend un « parachute » ; la formule peut le poser très au-dessous
    de son prix de revient. Ce n'est pas une anomalie de marché, c'est la loi.
- **À la reprise, la référence de séance est le prix de l'offre.** CMT a rouvert
  le 16/09 à 2 438, +9,97 % — soit une référence de `2 438 ÷ 1,0997 = 2 216,97`.
  Deux chemins indépendants, le régulateur et le marché, donnent 2 217.
- ⚠️ **CE N'EST PAS UN SPLIT ET L'HISTORIQUE NE DOIT PAS ÊTRE AJUSTÉ.** Le test
  qui sépare les deux cas est **le nombre d'actions**, jamais l'ampleur du
  décrochage :

  | | Split | Reprise après OPA |
  |---|---|---|
  | Nombre d'actions | multiplié | **inchangé** (1 681 233 pour CMT) |
  | Valeur de la position | inchangée | **réellement modifiée** |
  | Série historique | à rétro-ajuster | **à ne pas toucher** |
  | Registre | `SPLITS` | `SUSPENSIONS[...]["reprise"]` |

- **La date de reprise est publiée LA VEILLE, dans la décision de
  recevabilité.** « L'AMMC demandera à la Bourse de Casablanca de reprendre la
  cotation de la valeur de CMT le 16 Septembre 2026 » — décision du 15/09. Il y
  a donc un délai pour préparer le registre, à condition de lire la pièce. Les
  avis AMMC sont accessibles en automatique depuis le dépôt (vérifié : HTTP 200
  sur les deux PDF).
- **Un avis AMMC recoupe notre référentiel d'actions.** La décision publie la
  répartition du capital et son total. Pour CMT, 1 681 233 — le même nombre que
  celui relevé au rapport annuel dans `faits_financiers.json`. Deux sources
  indépendantes qui tombent juste valent mieux qu'une source répétée deux fois.

## Le référentiel de la cote, et ce qu'il a établi (17/09/2026)

> `datasets/referentiel/cote_bvc.json` — 77 sociétés avec code BVC, ISIN,
> dénomination et secteur. Relevé du 16/09/2026 fourni par Abd Moutalib,
> archivé avec son empreinte, rendu opposable par
> `tests/test_referentiel_identite.py`.

- **Nos ISIN étaient JUSTES : 77 sur 77, zéro divergence.** Et 75 des 77 sont
  confirmés par Maroclear, le dépositaire central. La table a été assainie par
  les corrections successives ; ce qui restait faux était ailleurs.
- **La chaîne ticker → code BVC → cours est saine** : 65 clôtures du 16/09
  comparées à nos chandelles, zéro écart. Une identité qui se recoupe par le
  COURS ne dépend d'aucun nom — c'est la vérification qui compte.
- **Ce qui était réellement faux** : une entrée d'une table de NOMS
  (`MANUAL_MAP["MRL"] = "SODEP"`) et les SECTEURS, écrits trois fois de trois
  façons — `COMPANY_SECTORS` (22 valeurs), `SECTOR_MAP` du NLP (supprimé le 29/10/2026), et le champ
  `secteur` de `fondamentaux.json` (**45 libellés libres**). 55 titres sur 77
  divergeaient.
- ⚠️ **Un relevé de cote n'est PAS l'autorité sur les dénominations.** Ses
  libellés sont des noms d'affichage, tronqués : il écrit « Mutandis » et
  « TotalEnergies Maroc » là où l'export de l'opérateur lui-même dit
  « MUTANDIS SCA » et « TOTALENERGIES MARKETING MAROC ». Les recopier aurait
  dégradé 31 noms. On n'adopte son libellé que là où le nôtre était un sigle nu.
- ⚠️ **Le secteur n'entre dans aucun score, à une exception près** :
  `fond_score` neutralise le ratio dette nette / EBITDA quand il vaut zéro dans
  un secteur où il n'a pas de sens. Sa liste citait « Société de financement »
  et « Leasing » — deux libellés que la nouvelle taxonomie ne connaît plus.
  Une liste qui nomme des secteurs disparus ne protège plus personne.
- **La table figée d'`index.html` est un troisième jeu de données**, et le plus
  dangereux parce qu'on ne le lit jamais : elle classait Marsa Maroc, opérateur
  portuaire, en « Agro », et BMCI, une banque, en « Agro » également.

⚠️ **La leçon de méthode** : R2 interdit de modifier `ISIN_MAP` sans accord.
Cela protège la table d'une modification étourdie — cela ne dit pas si son
contenu est juste. Un interdit n'est pas une vérification.

## L'export « Cours » de l'opérateur est une pièce, pas une source de plus (23/09/2026)

`casablanca-bourse.com` publie, par titre, trois ans de séances avec
**ouverture, plus-haut, plus-bas, dernier cours, volume en dirhams, titres
échangés, nombre de transactions et capitalisation**. C'est l'opérateur du
marché lui-même : sur la période couverte, il fait foi contre nos séries, qui
sont des reconstitutions.

### Ce qu'il permet de faire, et qu'aucune autre source ne permet

1. **Prouver une identité sans passer par un nom.** `Capitalisation ÷ Dernier
   Cours` rend le nombre d'actions. Constant sur la période récente = le titre
   est bien celui qu'on croit. Auto Nejma rend 1 023 264, exactement le
   référentiel du projet. Deux sources peuvent citer le même code par erreur ;
   une identité qui se recoupe par le calcul, non. (Même raisonnement que pour
   `MRL` le 01/09.)
2. **Distinguer une séance sans échange d'un jour de fermeture.** L'export
   liste TOUTES les séances réelles, y compris celles où le titre n'a pas
   traité (colonnes de volume à `-`), et omet exactement les jours où la Bourse
   n'a pas ouvert. Une date que nous portons, comprise dans la période et
   absente de l'export, est donc une **séance fantôme** — sans avoir besoin
   d'un calendrier de fériés.
3. **Voir les clôtures fausses** qu'aucun contrôle interne ne peut voir, parce
   qu'une série fausse mais cohérente ne se contredit pas elle-même.

### ⚠️ Ce qu'il ne dit pas

- Il **contient** les séances ANNULÉES par la Bourse : le 17/09 y figure. Un
  import doit repasser par `SEANCES_ANNULEES` APRÈS la fusion, sinon il les
  réintroduit.
- Il s'arrête à la **veille**. La séance du jour reste celle du moteur.
- Il ne couvre que la période exportée : hors d'elle, nos séries gardent leur
  profondeur. TGCC a 1 182 bougies pour 734 dans l'export.

### La règle d'or de l'import

**Ce que l'export ne dit pas ne l'autorise pas à effacer.** Trois zones :
avant (intact) · pendant (remplacé) · après (intact). Un import qui « remplace
la série » ampute les titres les plus anciens.

### ⚠️ Un export par titre, et l'identité se lit DANS le fichier

Le nom de fichier porte le code de l'opérateur, pas le nôtre : `TGC` est TGCC,
`NKL` est ENK, `SNA` est Stokvis. On résout par `IDB_TICKER_MAP` inversé sur
la colonne `Ticker`, et un code inconnu se refuse au lieu de se deviner.

## L'AMMC publie l'index des états financiers, et il est lisible (24/09/2026)

`ammc.ma/fr/liste-etats-financiers-emetteurs` — accessible depuis le conteneur,
HTTP 200, sans authentification. La chaîne est complète :

    liste paginée (426 pages) → fiche par rapport → PDF direct

### ⚠️ Ce qu'elle donne vraiment, et qui n'est pas ce qu'on espère

Sur 442 entrées relevées (2023 → 2026), **cinq seulement portent l'exercice
2026**. Au 24/09, la quasi-totalité des sociétés en est encore à son semestriel
ou son annuel 2025.

**La source officielle n'a donc rien de plus frais que nos fondamentaux saisis
à la main.** Elle n'est pas la réponse au chantier des fondamentaux — elle est
le **calendrier** qui dira quand aller les chercher.

⚠️ Et la liste donne l'EXERCICE, pas la date de dépôt : la fiche ne porte
aucune date de publication. Un « rapport annuel 2025 » paraît vers mars-avril
2026, et nos fondamentaux de mai-juin l'intègrent donc déjà.

### ⚠️ Les noms AMMC portent NOTRE ticker entre parenthèses

« Alliances Développement Immobilier **(ADI)** », « Bank of Africa - Groupe BMCE
**(BOA)** », « Compagnie Minière de Touissit **(CMT)** ». C'est une identité
**déclarée par l'émetteur**, pas une ressemblance de noms — et elle a fait
passer l'appariement de 59 à 65 sociétés sur 80.

Deux garde-fous indispensables :
  · le code doit figurer dans `TICKERS_ALL` — l'AMMC couvre aussi des émetteurs
    obligataires (« Agence Nationale des Ports (ANP) ») ;
  · il doit être ENTRE PARENTHÈSES EN FIN DE NOM, sinon « BCP Securities » se
    ferait apparier.

⚠️ Ce qu'aucun contrôle hors ligne ne peut garantir : que l'AMMC et nous
employons un code dans le même sens. Un opérateur appelle déjà `SNA` ce que
nous appelons `STK`.

### Le filtre par année du site ne marche pas en GET

Passer `field_annee_value_1=2026` rend la liste entière — le formulaire passe
par un mécanisme Drupal qui n'accepte pas ses propres paramètres en URL. La
liste étant triée par date décroissante, lire les premières pages est plus
robuste qu'un paramètre que le site pourrait renommer.

## Un test de mutation peut mentir — le cache bytecode de Python (25/09/2026)

**Deux mutations sur huit ont paru « non attrapées » alors que les tests
étaient justes.** Le défaut était dans le protocole de vérification, pas dans
les tests — et il est de ceux qui font conclure exactement à l'envers.

### Le mécanisme

Python valide un `.pyc` sur **la taille du source et sa date de modification
à la seconde**. Or les deux mutations avaient la même longueur que l'original :

```
SEUIL_LIMITE = 9.9   →   SEUIL_LIMITE = 8.5        même longueur
MIN_SEANCES_LIMITE = 3 → MIN_SEANCES_LIMITE = 2    même longueur
```

Restauré par `cp` dans la même seconde, le fichier retrouve sa taille
d'origine et une date que Python juge compatible avec le cache. **Le
bytecode MUTÉ reste chargé.** Le test suivant s'exécute donc sur le code
muté tout en lisant un source correct, et le résultat est incohérent dans
les deux sens : une mutation paraît non détectée, puis la suite « propre »
échoue sur un fichier qui est pourtant juste.

### Ce qui l'a révélé

La suite complète a continué d'échouer **après restauration vérifiée** —
`grep` montrait `SEUIL_LIMITE = 9.9`, et le test échouait quand même. C'est
cette contradiction qui a mis sur la piste : un source juste ne peut pas
produire un comportement faux, donc ce n'était pas le source qui s'exécutait.

### La parade

**Purger `__pycache__` entre chaque mutation ET après la restauration :**

```bash
find . -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null
```

⚠️ Les mutations les plus dangereuses de ce point de vue sont précisément les
plus intéressantes : changer un **seuil** ne change presque jamais la
longueur du fichier. Une mutation qui ajoute ou retire une ligne, elle,
invalide le cache toute seule — c'est pourquoi six des huit ont fonctionné.

### La règle

**Une mutation qui n'est pas attrapée est une hypothèse, pas un constat.**
Avant d'en conclure qu'un test est faible, refaire la mutation SEULE, cache
purgé. C'est R12 appliqué à l'outil de vérification lui-même : le protocole
de mesure se mesure aussi.

## Chez ce fournisseur, un code d'indice inconnu ne lève pas d'erreur (25/09/2026)

**Il renvoie une réponse valide dont tous les champs sont des chaînes vides.**
Pas de `Valid=false`, pas de HTTP 4xx, pas d'exception. Un indice
silencieusement creux, publiable et faux.

### Le relevé

Interrogation de `INDICE-SYNTHESE` avec `Indice_` :

```
MASI     → Libelle « MASI »       ✅
MASI20   → ('', '', '')           ⚠️  la devinette que tout le monde écrirait
MASI 20  → ('', '', '')           ⚠️
MASI-20  → ('', '', '')           ⚠️
MSI20    → Libelle « MASI 20 »    ✅  le vrai code
MADEX    → ('', '', '')
```

⚠️ **Et le champ `ISIN` de la réponse MSI20 vaut « MASI20 ».** Deux graphies
dans la même charge utile : celle qui sert de clé n'est pas celle qui s'affiche.

### Comment l'identité a été établie

**Pas par le code, par l'arithmétique** — la méthode déjà employée pour `MRL` :
le `CoursVeille` de MSI20 vaut **1 294,1574**, exactement la clôture du MASI 20
au 24/09 publiée par ailleurs. Deux sources qui citent le même code peuvent se
tromper ensemble ; une identité qui se recoupe par le calcul, non.

### La garde

`_ligne_indice_cdg()` refuse une charge utile dont `Cours` est vide — **vide et
non absent** : un test de présence de clé ne l'attraperait pas — et le
journalise en nommant la cause probable (« le code est-il celui du
fournisseur ? »).

### La règle

**Ne jamais déduire un code d'un libellé.** Interroger le fournisseur, lire
l'identité qu'il retourne, et la confirmer par un recoupement chiffré. Le
piège est le même que `IDB_TICKER_MAP`, où le `SNA` du bulletin est Stokvis et
non Sonasid.

---

## Le champ « variation annuelle » du fournisseur décrit la VEILLE (25/09/2026)

> ⚠️ **Précision d'Abd Moutalib, le même jour** : ce n'est pas un défaut de la
> source, **c'est sa règle**. L'indice ne publie sa performance annuelle qu'à
> la séance SUIVANTE. Il faut donc s'y attendre et l'écrire, pas la corriger
> en croyant réparer.
>
> ⚠️ **Mais il RECALCULE, il n'ADDITIONNE pas** — et l'écart tranche :
>
> ```
> somme des variations : −4,27 + (−0,95)              = −5,22 %
> rapport à la base    : 17869,0571 / 18846,3502 − 1  = −5,1856 %
> effectivement servi  :                                −5,19 %   ← le rapport
> ```
>
> Additionner dériverait lentement : l'erreur s'accumule à chaque séance et ne
> se voit jamais d'un coup.
>
> **Ce que le terminal publie** : la performance de la CLÔTURE QU'IL AFFICHE.
> Montrer 17 869,06 avec −4,27 % accolerait un prix et la performance d'un
> autre prix. Les deux valeurs sont au flux — `masi.ytd_pct` (la nôtre) et
> `ytd_pct_source_veille` (la sienne) — et la convention est publiée dans
> `_conventions.ytd_indice`, pour qu'un recoupement extérieur constate l'écart
> d'une séance au lieu de le prendre pour une erreur. Même parade que pour la
> moyenne mobile, où 1,73 DH de convention avaient coûté une recherche.

`VariationAnneeP` ne porte pas sur `Cours` mais sur `CoursVeille`. La charge
utile le prouve seule :

```
CoursPremiereCotation + VariationAnneeV = CoursVeille   ← au dix-millième
18846,3502           + (−977,2931)      = 17869,0571     (MASI)
 1485,6472           + (−191,4898)      =  1294,1574     (MASI 20)
```

**Conséquence, et elle a été publiée** : le terminal a affiché **−4,27 %** pour
la séance du 24/09. C'est le YTD du **23/09**. Le vrai valait **−5,19 %**.
Contre-épreuve : la base annuelle valant 18 846,3502, −4,27 % donne 18 042,45
contre une clôture réelle du 23/09 à 18 040,73 — 0,01 % d'écart.

### Pourquoi le test existant ne l'a pas vu

Il vérifiait `ytd_pct == -4,27` sur une charge utile où **`Cours` ÉGALAIT
`CoursVeille`**. Recopier le champ et le recalculer y donnent le même
résultat : test vert sur code faux.

⚠️ **Un test doit s'écrire sur le cas qui DISCRIMINE.** Ici, `Cours ≠
CoursVeille`. Sur un cas dégénéré, deux implémentations opposées passent.

### La parade

**Ne pas recopier un champ dérivé quand on a de quoi le calculer.** L'ancrage
(`CoursPremiereCotation`) et la clôture sont tous deux collectés : le quotient
est exact et porte sur la séance publiée, par construction. Le champ brut est
conservé sous `ytd_pct_source_veille` — pour CONSTATER l'écart, pas le supposer.

## Deux bornes de cours coexistent à la BVC, et on les confond facilement (25/09/2026)

Le fournisseur sert `SeuilBas` et `SeuilHaut` par instrument. **Ce ne sont PAS
les ±10 % de la règle journalière.**

Relevé sur les 81 instruments, en séance :

```
33 instruments  exactement ±3,00 %
 1 instrument   ±10 %
47 instruments  ASYMÉTRIQUES
```

Les asymétriques ne sont pas des anomalies : la bande **glisse avec le cours**.

```
ADI   387,00 → [375,40 ; 398,60]   −3,00 % / +3,00 %   (n'a pas bougé)
BOA   194,90 → [184,50 ; 195,90]   −5,34 % / +0,51 %   (a déjà glissé)
```

| mécanisme | ce qu'il borne | effet d'un franchissement |
|---|---|---|
| **réservation ±3 %** | un ÉCHANGE en séance | suspend la cotation |
| **plafond ±10 %** (R10) | la VARIATION du jour | la séance ne peut aller plus loin |

⚠️ **Publier la réservation comme borne du jour donnerait une fourchette trois
fois trop étroite, présentée comme la règle.**

⚠️ Le plafond de ±10 % est confirmé PAR LES DONNÉES et pas seulement par la
règle : sur les 79 séries, les variations d'une séance à l'autre sont
uniformes autour de dix occurrences jusqu'à 9,8 %, puis **52 à 9,9 % et 286 à
10,0 %**. Le mur se voit dans la distribution.

---

## `Volumes` est le montant échangé, `QteEchangee` la quantité (25/09/2026)

Le projet ne lisait que la seconde et approchait partout le montant par
`volume × clôture`. Or chaque transaction se fait à SON prix.

Écart mesuré contre deux briefings extérieurs, séance du 24/09 :

```
TGCC   26,15 M DH réels   contre 25,96 approchés   (−0,7 %)
MSA    16,86 M DH réels   contre 16,77 approchés   (−0,5 %)
```

Toujours dans le même sens ce jour-là, parce que la clôture était le plus bas
de la séance sur ces deux titres.

⚠️ **`echange_median_dh` reste approché et doit le rester** : cette médiane
porte sur vingt séances et le montant réel n'est disponible que pour la séance
courante. Mélanger deux définitions dans une même série serait pire que
l'approximation.

## Volume de l'indice : notre chiffre ne compte PAS les blocs (29/09/2026)

> ⚠️ **Cette note remplace une première version fausse, fusionnée le même
> jour.** Elle concluait que notre volume comptait « Central + Bloc ». Abd
> Moutalib l'a contestée — un bloc se chiffre en montants colossaux et
> l'actualité en parle — et la mesure lui donne raison.

L'application CDG sépare **« Central »** (le carnet d'ordres) et **« Bloc »**
(le marché de blocs, opérations de gré à gré).

### Ce qui réfute l'hypothèse « Central + Bloc »

L'Économiste du 26/09 : **« Maroc Telecom : la cession de 6 % bouclée »**.
Six pour cent de Maroc Telecom représentent des dizaines de millions de titres
et des milliards de dirhams. Or la ligne IAM porte :

```
25/09   203 950 titres    19 351 309,65 DH
28/09    20 828 titres     1 970 348,81 DH
```

**Aucune trace.** Ni dans notre volume, ni dans le bulletin, ni dans
« Central ». Les vraies opérations de bloc ne passent pas dans les chiffres
que nous collectons — et l'actualité est le seul endroit où elles se voient.

⚠️ La date d'exécution de la cession n'est pas établie : l'article est du
samedi 26/09 et ne se lit pas au-delà de son titre.

### Ce qui reste inexpliqué

| séance | « Central » (capture) | bulletin | notre `volume_mad` |
|---|---|---|---|
| 28/09 | 642 888 993,45 · 1 120 107 | 642 888 989,40 · 1 120 106 | **642 888 993,45 · 1 120 107** |
| 25/09 | 477 539 830,98 · 1 396 493 | 477 819 727,58 · 1 397 121 | **477 819 735,78 · 1 397 123** |

Le 25/09, bulletin et moteur dépassent « Central » de **628 titres pour
279 896,60 DH**. Ce n'est pas un bloc — le montant est bien trop faible.
Ce n'est pas non plus une ligne entière : **aucun sous-ensemble de lignes du
bulletin ne donne exactement 628 titres et 279 896,60 DH** (recherche
exhaustive jusqu'à quatre lignes). L'écart est une PARTIE d'une ou plusieurs
lignes.

**Cause non établie.** Ne pas la deviner.

✅ **Établie le 29/09, par l'historique git de `data.json`** : la source
elle-même a RÉVISÉ le total après la clôture.

| écrit à (UTC) | `volume_mad` | titres |
|---|---|---|
| 25/09 16:59 | 477 539 830,98 | 1 396 493 — **= « Central » de la capture** |
| 25/09 19:32 | 477 819 735,78 | 1 397 123 |
| 25/09 21:23 | 477 819 735,78 | 1 397 123 |

La capture a été prise avant la révision ; le bulletin, publié après, porte le
chiffre révisé. Il ne s'agissait ni d'un bloc ni d'un défaut du moteur, mais
d'un **chiffre de fin de séance provisoire** chez l'opérateur. Conséquence
pratique : **ne comparer deux sources sur un total de séance qu'après le
soir** — le run de 18h00 en est le premier témoin fiable. Résidu restant
contre le bulletin : 8,20 DH et 2 titres le 25/09, 4,05 DH et 1 titre le 28/09
— arrondis de ligne, non investigués.

### La leçon

J'ai proposé une explication — le bloc — parce qu'elle rendait les deux
séances cohérentes, et je l'ai écrite dans la mémoire du projet avant de la
confronter à la seule source qui pouvait la réfuter : l'actualité. Une
hypothèse qui « colle » aux chiffres n'est pas vérifiée pour autant ; il faut
chercher ce qui la contredirait. R12.

## CDG : série intrajournalière, indices sectoriels, matières premières (30/09/2026)

Relevé pour le briefing de clôture enrichi (`pipeline/seance_marche.py`).

- **`INDICE-O-GRAPH-INTRA` (Indice_=MASI, Lang_=XX)** — paramètres lus dans
  `main.c09bc1b4.js`. Mesuré le 30/09 à 13h15 : 772 points ; un point de
  pré-ouverture à 08:03:00 qui recopie la clôture de la VEILLE, puis des
  points à la seconde dès 09:30:05 (jusqu'à 59 par minute, plusieurs par
  seconde, servis dans l'ordre). Max et min de la série = `PlusHaut` /
  `PlusBas` de la synthèse, au dix-millième.
  - ⚠️ **La série retarde** : à 13h15 son dernier point datait de 12:59:59
    (17 815,09) quand la synthèse donnait 17 789,28. La clôture se lit dans
    la synthèse, jamais dans la série. Huit relevés de 13h15 à 13h37 (toutes
    les 3 min) : retard constant de 15 à 16 min, et chaque dernier point
    redonne une valeur que la synthèse servait un quart d'heure plus tôt
    (17 789,2776 : synthèse à 13h15, fin de série à 13h30). Le passage de
    18h45 est donc celui qui voit la série complète ; celui de 15h45 peut
    s'arrêter avant 15h30.
  - ⚠️ **Elle ne vit qu'un jour** : le 30/09 à 08h46, un seul point, daté du
    30, portant la clôture du 29. La trajectoire d'une séance se relève le
    jour même (passages de 15h45 et 18h45) ou se perd.
- **`CoursOuverture` de `INDICE-SYNTHESE` vaut `CoursVeille`** (29/09 et
  30/09) : ce n'est pas une ouverture. La « première valeur calculée » est le
  premier point de la série après 09:30.
- **Indices sectoriels** : les codes s'obtiennent par la recherche du
  fournisseur (`QUICK-SEARCH`, type « I ») — BANK, B&MC, IMMOB, SPI, ASSUR,
  MINES, TCOM, AGRO, P&G, DISTR, L&SI, SDT, PHARM, I&BEI, CHIM, ELEC, SF&AF,
  SP&H, TRANS, SANTE, L&H, BOISS, S&P. `SAC`, `AGR`, `EEE` y figurent mais
  `INDICE-SYNTHESE` les renvoie creux. Recoupé au 29/09 sur les secteurs à une
  valeur : TCOM = IAM (−0,29 %), S&P = MDP (−3,72 %), SDT = MSA (−0,12 %),
  ELEC = TQA (0,00 %). `NbrValeur` y vaut 67 partout : c'est le marché, pas
  le secteur. Les libellés sont tronqués à 50 caractères par la source.
- **`COMMODITIES` / `METALS` de CDG : inutilisables** — aucune date ; le Brent
  y valait 89,44 (+6,84 %) quand le contrat le plus proche cotait 96,39
  (+0,24 %) chez TradingView.
- **`INDICE-SESSIONS`** a répondu des séances d'août 2025 pour le MASI.
- **TradingView, scanner `futures`** : HTTP 200 sans authentification avec un
  User-Agent honnête. Colonne `update_time` = horodatage (epoch) ; `time` =
  début de la barre journalière ; `update_mode` = `delayed_streaming_600`
  (différé déclaré de 600 s). Le scanner `cfd` n'a pas renvoyé `TVC:UKOIL`
  ni `TVC:USOIL`.
- **`masi_history.json` a des trous** : ses 20 dernières clôtures couvraient
  du 17/08 au 29/09, soit 27 séances cotées (dates des chandelles). Une
  fenêtre « N séances » se compte en séances cotées, pas en lignes de la série.

## CDG sert de faux montants échangés la nuit (01/10/2026)

- **Constat** : à 02h36 (CI d'une PR, qui relance le moteur en direct), CDG
  servait pour 11 titres un `echange_dh` du 30/09 PLUS BAS que celui de la
  clôture (TMA 1,18 MDH au lieu de 2,54 ; ATW 14,60 au lieu de 15,04 ; RDS
  2,64 au lieu de 2,81…), alors que le volume global du MASI restait à
  171 655 796,84 DH. Écart des sommes : −2 019 180 DH, au dirham près.
- **Juge de paix** : le bulletin CDG « Indices du jeudi 1 octobre 2026 »
  (séance du 30/09, datée sur son contenu) donne 64/64 cours ET 64/64
  montants identiques à ce que nous avions publié à 18h45, pour un total de
  171 655 796,84 DH. Les valeurs de nuit sont FAUSSES, celles du soir justes.
- **Cause** : non établie. Hypothèse non vérifiée : transactions de blocs
  retirées après la séance.
- **Portée** : le moteur ne tourne pas la nuit (09h40, 12h00, 15h45, 18h45).
  Seuls le CI des PR et un passage lancé à la main la nuit peuvent tomber
  dessus. `test_le_total_du_briefing_egale_le_volume_de_l_operateur` le
  détecte : un rouge de nuit sur ce test n'incrimine pas la PR, il se
  relance en séance.

## Confiance : rupture de série le 06/10/2026

- Les points 4 et 5 de la confiance (corpus NLP, smart money) sont remplacés
  par « comptes déposés à l'AMMC » et « liquidité ≥ 100 000 DH/séance ».
  Toute analyse filtrée sur `confidence` avant/après cette date compare deux
  grilles : le dire, ou ne rejouer qu'une seule grille.
- Effet mesuré le jour même : 5/5 passe de 29 à 44 titres, aucune note v5.3
  ne bouge, un seul signal change (IBM → « Données insuffisantes »,
  registre `SANS_COMPTES`).

## Fonds propres, lot 1 (10/10/2026) : pièges de relevé

- `test_fonds_propres._degrouper_citation` prenait un montant en dirhams AVEC
  centimes ≥ 1 milliard (« 2.618.746.244,31 », 12 chiffres) pour deux colonnes
  recollées : borne désormais sur la partie entière.
- Un « nombre d'actions non publié par le dépôt » peut l'être : REB p.47 (état
  C1, « Total 176456 »), SMI p.55, SRM p.18. Chercher l'état de répartition du
  capital avant de conclure ; CAR, PPM, STR n'en ont pas.
- Vicenne : nombre de titres jamais écrit, déduit de 86 584 694 (dividendes
  p.39) ÷ 8,44/action (p.13) = 10 258 850, égal à l'opérateur.
- SBS : la note 2.1 « Capitaux propres consolidés - part groupe » (p.62) donne
  la part du groupe en MMAD ; JET : part du groupe = somme des lignes du groupe,
  non imprimée (dérivé, dit en note).
- Ennakl : comptes en TND, pas de P/B en MAD sans taux de change sourcé.

## Mesures de risque (14/10/2026) : ce que la mesure a appris

- **Une séance sans échange se compte sur le calendrier du MARCHÉ**, jamais sur
  les jours calendaires : une date est une séance si ≥ 20 titres y ont échangé
  (même seuil que `seance.py`), hors week-end, férié fixe, séance annulée ou
  sans cotation. ATW : 0 séance sans échange sur 120 (un concurrent publiait
  8 sur 127 — fériés et week-ends comptés).
- **Le flux live n'écrit pas de bougie à volume nul** (`session_candles.preparer`
  refuse `v <= 0`) ; les exports de l'opérateur, si. Un titre peu liquide a donc
  des séances sans échange des DEUX formes : bougie à v = 0, ou pas de bougie.
  `risque.liquidite` les publie séparément (`dont_volume_nul`, `dont_sans_bougie`).
- **Le plafond de ±10 % vaut d'une clôture ÉCHANGÉE à la suivante**, même
  séparées par des séances sans échange : mesuré sur les 80 séries d'un an,
  aucun écart entre 9,9985 % et 15 %. Les seuls sauts au-delà : CMT (reprise
  après OPA, au registre) et quatre sur ZLD, non expliqués.
- **`masi_history.json` a un trou de 7 séances** (07 au 15/09/2026), présentes
  dans les chandelles. Le bêta d'ATW porte donc sur 241 séances communes sur
  249 rendements : c'est publié (`beta.n`), pas comblé.
- **VaR : `ceil((1 − 0,95) × n)` est faux en flottant** (0,050000000000000044 ;
  40 rendements donnent une queue de 3). Arrondir avant `ceil`.

## Lot A moteur (22/10/2026) : ce que l'audit a appris

- **Une fenêtre glissante s'ancre sur une DATE, pas sur une heure.** Ancrée à
  `Timestamp.now()`, la séance tombant pile 52 semaines (ou 90 jours) avant
  sortait de la fenêtre selon l'heure du run : STK h52w 132,8 au lieu de 137,0
  (séance du 22/10/2025), 12 extrêmes du cache dans ce cas au 21/10. Les trois
  calculs (`compute_indicators`, `extremes_glissants`,
  `_indicateurs_depuis_candles`) s'ancrent à minuit, bord inclus.
- **Un titre non coté n'a ni variation ni ouverture : `null`, pas 0.** Le
  volume, lui, est une mesure (0 titre échangé) et porte `_meta.motif_vol`.
  16 titres le 21/10. Aucun effet sur `stale`, déjà vrai par la date du cours.
- **Les seuils CDG changent de sens avec l'heure** : ±3 % glissants en séance
  (réservation), ±10 % de la référence après la clôture ; ±6 % pour certains
  titres (MGL, REB au 21/10 ; OUL, REB au 29/09).

## Retrait du NLP, MASI long, backtest du score descriptif (28-29/10/2026)

- **Le NLP est supprimé, pas gelé.** Corpus, pilier, smart money, sentiment
  des actualités, `sync_sentiment.py`, `whatsapp_analysis/` : PR #312, #314,
  #316, décision d'Abd Moutalib du 28/10. Les poids publiés n'ont pas bougé
  (Fond 65,28 · Tech 34,72 de base) : le pilier pesait zéro depuis le 25/09.
  La trace reste dans l'historique git et dans `pipeline/score_history.json`.
- **Le MASI est disponible sur 941 séances**, du 02/01/2023 au 28/10/2026
  (`pipeline/masi_history.json`, compté le 29/10). Le trou du 07 au 15/09/2026
  relevé le 14/10 est comblé. Une mesure à 20 séances sur ~3 ans est donc
  possible contre l'indice.
- ⚠️ **Le clone git de travail est TRONQUÉ au 05/09/2026** (dépôt superficiel,
  premier commit visible le 05/09). Un backtest par archéologie de `data.json`
  (`backtest_reproductible.py --source git`) ne remonte pas plus loin depuis
  une session ; `score_history.json` commence le 24/09. La note v53 publiée
  n'est donc mesurable que sur quelques semaines, quelle que soit la
  profondeur des chandelles.
- **Backtest du score descriptif (référentiel Nour) — constat EXPLORATOIRE.**
  Artefact `datasets/backtests/score_descriptif_2026-10-28.json`, sur la
  branche `score/descriptif-nour`, **non fusionnée** (commande :
  `python3 pipeline/backtest_score_descriptif.py`). Rejoué chaque séance du
  05/06/2023 au 28/10/2026, horizon 20 séances, 2 % de frais aller-retour,
  référence MASI.
  - Le score lui-même ne distingue rien : corrélation de rang score → écart
    −0,024 (p = 0,16, 765 jours) ; fréquences de surperformance de 30 à 33 %
    dans les quatre tranches, pour un taux de base de 32 %.
  - Ce qui ressort est le **RSI en zone extrême**, des DEUX côtés :

        zone       n      dates  titres  surperf.  base mêmes dates  médiane nette
        RSI < 30    594    278     63     44,3 %       30,3 %          −0,83 %
        RSI > 70  2 661    607     69     42,5 %       33,5 %          −1,73 %
        45–70    28 709    808     76     31,3 %       32,5 %          −2,74 %

    t de Newey-West 4,21 (RSI < 30) et 3,90 (RSI > 70), confirmé par
    bootstrap par blocs ; tient séparément sur titres liquides et peu liquides.
  - ⚠️ **Non corrigé de la multiplicité** (4 tranches × variantes × zones),
    environ 40 fenêtres de 20 séances réellement indépendantes, un seul cycle
    de marché, univers d'aujourd'hui (biais du survivant non signé), MASI
    indice de cours contre titres en rendement total. **La médiane reste
    négative après frais** : « plus souvent devant le MASI » ne veut pas dire
    « gagnant ». À traiter comme une piste à confirmer hors échantillon,
    jamais comme un résultat publiable en l'état.
