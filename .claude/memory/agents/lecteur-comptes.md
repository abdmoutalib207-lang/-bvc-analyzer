# Mémoire de l'agent `lecteur-comptes`

Lue en entier au DÉBUT de chaque mission ; complétée à la FIN de chaque mission
(voir la section « Apprendre de son travail » de `.claude/agents/lecteur-comptes.md`).
Une entrée = une date, ce qui a coûté, la règle pour la prochaine fois.
Aucun chiffre non mesuré, aucune donnée personnelle.

## 02/12/2026 — reprise des relectures des lots 9, 10 et 11

Mesuré sur 3 lots (12 titres) : la relecture indépendante n'a trouvé **aucune
erreur de lecture d'un chiffre** (120 cellules tirées, 120 conformes). Toutes
les erreurs étaient des **décisions** prises sans avoir tout ouvert :

- **« Aucun dépôt » écrit alors que le dépôt existait** (MUT FY2017-2018, lot 11).
  La publication légale était une page de journal en colonnes : `pdftotext
  -layout` la brouillait, `pdftotext -raw` la lisait proprement.
  → Règle : avant d'écrire « introuvable », « illisible » ou « texte brouillé »,
  essayer `-raw`, puis le rendu de la page, et relire la liste AMMC de l'émetteur
  année par année.
- **Crédit-bail laissé dans la dette nette alors qu'une note le chiffrait**
  (DHO FY2019 et ARD FY2018, lot 9 — le chiffre était dans la colonne
  comparative du rapport SUIVANT).
  → Règle : pour chaque exercice, chercher la note des dettes dans le dépôt de
  l'exercice ET en comparatif dans le dépôt suivant.
- **Total lu sur une ligne décalée** (JET FY2017 flux, lot 10 : −9,8 au lieu de
  41,0). Le tableau « ne bouclait pas » et c'était le signal.
  → Règle : un tableau qui ne boucle pas n'est jamais « relevé tel quel » ;
  chercher le décalage, refaire la somme ligne à ligne.
- **Erreur de signe de l'émetteur prise pour un reclassement** (HAL FY2024).
  → Règle : quand un comparatif ultérieur diffère, refaire le calcul ; si
  exploitation + investissement est inchangé et qu'une ligne a changé de signe,
  c'est une correction d'erreur, pas une nouvelle présentation.
- **Motifs de cellule vide inexacts** (UNI S1 2022 « colonnes mêlées », UNI
  nombre d'actions « moyen »).
  → Règle : un motif se vérifie comme un chiffre.

## 02/12/2026 — lot 12 (DSW, AGM, ENK, SLM)

Ce qui a coûté, mesuré sur ce lot (4 titres, 362 cellules cibles remplies sur 864) :

- **Lot partiel, et dit tel quel.** AGM (52 cellules) et ENK (37) sont loin du reste : les états consolidés d'Agma sont des
  pages image (un rendu à lire par exercice) et ceux d'Ennakl des pages à deux tableaux par ligne. Je suis passé au titre suivant
  avant d'avoir ouvert les RFA 2023-2025 d'Agma et les RFA 2020-2024 d'Ennakl : ce sont des cellules « non relevé dans ce lot »,
  pas des cellules « non publié ». → Règle : en début de titre, compter les pages image et le nombre de documents, annoncer la
  couverture visée, et ne pas déclarer terminé un titre dont des documents listés n'ont pas été ouverts.
- **En-tête de colonne qui ment (Agma RFA 2020).** Bilan et compte de résultat portent « 2019 | 2020 » à raison, mais le
  tableau des flux du même rapport est dans l'ordre inverse de son en-tête ; le RFA 2021 reprend les tableaux 2019 | 2020 sans
  l'exercice 2021. Ce qui a tranché : la chaîne de trésorerie (19 736 → 41 806 → 72 118) et le résultat net, pas l'en-tête.
  → Règle : pour tout tableau des flux, vérifier ouverture(N) = clôture(N-1) avec le document suivant avant de lire la colonne.
- **Un seul jeton sur une ligne n'est pas la colonne N** (Disway « Résultat minoritaire » 2022 : seule la colonne 2021 était
  imprimée, mon lecteur a pris 6,047 pour 2022). Rattrapé par l'identité ensemble − part du groupe − minoritaires, écrite avant
  de lancer la comparaison. → Règle : lancer l'identité sur toutes les périodes AVANT toute autre vérification.
- **Libellé de flux sur deux lignes, montants dessous** (Salafin) : le lecteur générique a rendu « colonne absente » ; ce
  n'était pas une absence. Et « - 1 511 » (tiret séparé) a fait échouer l'analyse d'un nombre. → Règle : un libellé sans montant se lit
  sur la ligne suivante ; un échec de lecture se traite avant d'écrire une cellule vide.
- **Devise étrangère (Ennakl, TND)** : le format n'a pas de place pour une autre devise (`unite` fixé à MDH par le schéma, le
  générateur et l'écran « millions de DH » en dur). Décision prise dans le lot : relevé en millions de TND avec `unite` « MTND » et
  `devise` « TND », non publié par le générateur ; à faire trancher (publier exige un changement d'écran).
- Motifs : deux motifs écrits trop vite (« aucun dépôt de comptes consolidés lu », « dividende non retrouvé ») ont été
  réécrits en « non relevé dans ce lot » avant livraison, parce que le premier se publie comme « aucun document déposé ».
  → Règle : un motif qui contient « aucun dépôt » ne s'écrit qu'après lecture de la liste AMMC de l'émetteur.

À proposer comme règle ou test : (1) un test qui refuse un relevé dont l'unité n'est pas MDH sans `devise` (fait pour ENK dans ce
lot) ; (2) la vérification ouverture(N) = clôture(N-1) du tableau des flux (récidive possible : ATL 2025, Agma 2020, Eqdom 2019 ont
tous eu une colonne de flux décalée).

### Suite du lot 12 (03/12/2026) — AGM et ENK complétés, contrôle de trésorerie

- Complété après la consigne du coordinateur : ENK FY2019-FY2025 + S1 2021 (90 cellules), AGM 57. Mesuré : 37 écarts avec le tiers sur
  ENK (contre 8 avant) dès qu'on lit des exercices où le tiers lit visiblement une autre base (IFRS) ; consigné, pas aligné.
- **Ce qui a coûté** : un correctif de script (`str.index` sur un motif qui apparaissait deux fois) a supprimé la moitié du script
  AGM ; rattrapé parce que le script a levé une `NameError`. → Règle : patcher par ancre UNIQUE vérifiée (`assert s.count(...) == 1`).
  Une regex qui consomme le premier chiffre du montant (`\(?\d` au lieu d'un lookahead) a donné « 8,487 » pour 78,487 ; rattrapée par
  la comparaison aux valeurs déjà lues. → Règle : lookahead pour tout ancrage de colonne, et relire la première valeur lue.
- **Ce qui était faux dans mon rapport précédent** : j'avais écrit « non lus : états consolidés des RFA 2023-2025 » sans les avoir
  ouverts. Ouverts : ils n'impriment que des états sociaux. Un « non lu » est une dette à solder, pas un motif.
- Règle devenue test : ouverture(N) = clôture(N-1), `tests/test_etats_financiers_schema.py` (relevés portant `tresorerie`).

## 04/12/2026 — lot 12, corrections après la relecture indépendante

Mesuré par la relecture : 1 erreur dans 40 cellules tirées ; hors échantillon 4 erreurs de relevé (une seule cause) et 17 erreurs de
décision. Mon tirage (graine 12, 14 cellules par titre) ne tirait que des cellules non nulles : il ne pouvait pas voir les cellules VIDES, et
c'est là que se trouvaient presque toutes les erreurs de décision.

- **« 0.650 » lu 650** (dividendes ENK ×1000, quatre cellules). Cause double : mon lecteur (`parse`) ET le test d'unité (`_nombre`)
  traitaient « 0.650 » comme un millier ; les deux erreurs se confirmaient l'une l'autre. Le total cité dans la citation (19 500 000 ÷
  30 000 000) l'aurait contredit. → Règles : un « 0 » seul avant un séparateur et trois chiffres est un décimal ; un test qui relit une
  valeur avec le même code que le lecteur ne contrôle rien ; arithmétique dividende × actions = total cité (test ajouté).
- **Un motif de vide faux vaut une erreur de relevé.** « Le tableau ne boucle pas » (4 flux d'investissement ENK) : j'avais oublié
  l'incidence des taux de change dans la somme. Exploitation + investissement + financement + change = clôture − ouverture boucle au
  dinar. → Règle : écrire la somme complète avec chaque terme cité AVANT d'écrire « ne boucle pas » ; le test refuse désormais ce motif sans
  `bouclage`.
- **Un vide dû à une mise en page n'est pas une absence** : dette nette ENK 2023 (montant imprimé une ligne au-dessus de son libellé,
  vérifié par le total des passifs non courants) ; capitaux propres S1 2021 (libellé « TOTAL CAPITAUX CONSOLIDES » sans « PROPRES »).
  → Règle : quand un libellé est introuvable, chercher la valeur par l'arithmétique du total avant de vider.
- **Pro forma contre origine** : le résultat d'exploitation FY2024 d'ENK avait été lu au comparatif pro forma du RFA suivant alors que le
  dépôt d'origine existe (p.37). → Règle (déjà au SKILL, non appliquée) : le dépôt de la période d'abord ; ne lire le comparatif que si
  l'origine manque, et le dire dans la note (« identique » ne s'écrit qu'après comparaison de CHAQUE ligne).
- **Nombres d'actions laissés vides alors qu'ils étaient imprimés** (5 pour ENK, 1 pour SLM) et **dividende exceptionnel oublié** (DSW 2021 : 70 et
  non 40). → Règle : pour chaque titre, lister les cellules vides par métrique et ouvrir le document de chaque période pour CHACUNE avant
  de les motiver ; lire la phrase entière de l'affectation du résultat (ordinaire + exceptionnel).
- **Motifs « aucun … publié » faux** (AGM EBITDA et endettement net : publiés en base sociale). → Règle : « aucun X » ne s'écrit qu'après
  recherche du mot dans tout le document ; sinon « publié en base sociale seulement » avec la page.
- Autres corrections : statut « comparatif » d'un exercice dont la pièce d'origine existe (DSW 2020), titres de placement non retranchés sans
  montant (désormais écrit dans la dette nette), « sans couche texte » écrit sans vérifier (RFA 2020 et 2021 d'Agma ont une couche texte).
- Tests ajoutés (leçons revenues deux fois) : `_nombre` à zéro isolé, dividende × actions, motif de bouclage cité, trésorerie même
  document et page que le flux avec nombre de paires affiché. Liste des cellules tirées : `datasets/etats_financiers/tirages/lot-12.json`.

## 03/12/2026 — lot 13 (MIC, AFM, MGL, DAR)

Ce qui a coûté :
- **Citations d'image écrites de mémoire** : pour H1-2019 de Dari j'avais composé une citation avec des colonnes « précédent » que je n'avais pas lues (une valeur reprise d'une autre ligne). Rattrapé avant l'écriture ; règle : une citation d'image ne contient que ce qui a été lu à l'écran, le reste se tait.
- **Regex de libellé trop large** : « Capital » matchait « …liées au capital » (capitaux propres de Maghrebail à 1 165 au lieu de 889). Le recoupement avec le total « capitaux propres et assimilés » l'a révélé. Règle : toute somme de postes se recoupe à un total imprimé ou à l'exercice suivant avant d'être gardée.
- **Unité mal passée en paramètre** (`cell(…, "DH")` pris pour la colonne) : dette de 1 051 MDH au lieu de 1,05. Règle : lire l'ordre des arguments, et regarder tout ordre de grandeur aberrant dans le tableau de synthèse.
- **Liste AMMC « États financiers » incomplète** : Dari n'y a ni S1 2020 ni S1 2025, mais la liste des communiqués de l'émetteur porte ces comptes. Règle : toujours ouvrir les deux listes avant d'écrire « aucun dépôt ».
- **Signe des minoritaires** différent d'un état à l'autre dans un même dépôt (AFMA) : le signe se fixe par ensemble − part du groupe.
- Motif réutilisé à tort : mon motif Maghrebail tombait sur celui des assureurs dans `_RAISONS` (ordre des motifs) ; je l'ai reformulé. Règle : lister toutes les raisons avec `raison_publique` avant de générer.
Lot suivant : vérifier les S1 2020 et S1 2022 de Maghrebail (flux), les originaux image de Dari 2020 et 2024, et les valeurs du tiers FY2022-2024 de Dari restées non tranchées. Leçon récurrente à proposer en test : recouper chaque somme de postes à un total imprimé.

## 04/12/2026 — corrections du lot 13 après relecture

Trois chiffres faux de ma main, tous le même défaut : une colonne prise pour une autre.
- MIC S1 2024 : trésorerie actif lue en colonne 3 d'un tableau à 3 montants (31/12/2023 au lieu du net). J'avais fixé l'indice de colonne d'après un autre semestre au format à 4 montants.
- MGL S1 2026 : « 59 | 593 » lu 593 (colonne de l'exercice 2025).
- AFM FY2024 : le total d'investissement était sur la ligne « Capital » (libellés décalés par l'émetteur) ; j'ai lu la ligne libellée « flux d'investissement » (dividendes reçus).
Décisions fausses : dividendes MGL pris à l'état C3 (versé pendant N) ; « aucun dividende proposé » écrit d'après le rapport de gestion sans ouvrir l'avis d'AGO (Dari 2019, 2022, 2023) ; nombre d'actions déclaré non imprimé sans ouvrir les dix dépôts MGL ; consolidé audité Dari 2024 manqué (liste des communiqués lue pour les seuls S1) ; date de division AFM non datée sur deux bornes.
Règles : (1) lancer `tests/test_etats_controles_croises.py` et le pont du report à nouveau avant de livrer ; (2) un indice de colonne se vérifie par document, jamais par analogie ; (3) pour tout dividende vide, lire l'avis d'AGO ; (4) avant « non imprimé », chercher le nombre dans CHAQUE dépôt ; (5) ouvrir toute la liste des communiqués, pas seulement les « Résultats financiers ».

## 08/12/2026 — lot B T3 (indicateurs du 3e trimestre 2026, 24 titres)

24 communiqués relevés (un fichier par titre, `datasets/indicateurs_trimestriels/T3-2026/`). Ce qui a coûté ou piégé :
- **Colonne cumulée « 31/12/2025 » prise pour le 9M 2025** (DHO, page image) : le tableau range l'exercice complet 2025 (CA 3 050) à droite du cumul 2026 ; le 9M 2025 n'est pas imprimé, cellule vide motivée. → Règle : lire l'en-tête de date de chaque colonne, y compris dans un communiqué d'une page.
- **Ordre « ancien à gauche »** (SMI : T3-2025 | T3-2026 | fin sept. 2025 | fin sept. 2026), vérifié sur le rendu.
- **Deux comparatifs, publié et proforma** (RIS, CMGP, LPH) : les % imprimés sont contre le PROFORMA ; les cellules n1 portent le publié, le proforma va en `autre_`, l'écart de base se dit dans la note (le test du lot A exige le mot « écart »).
- **« Trésorerie nette » / « excédent financier net » / « endettement global hors trésorerie » / dette à long terme seule** (NEJ, SBS, RDS, NRJ, SMI) : `endettement_net` vide, montant imprimé en `autre_`, signe NON inversé ; convention à faire trancher.
- Le texte d'un communiqué n'imprime parfois que la variation, pas le montant n-1 (ATL, MUT, DHO) : vide, jamais 1 181 − 305.
- Fichier SNA = Sonasid ; `CP_SNA_T3_26.pdf` est Stokvis (STK).
- Unités « Mdh », « Mdhs », « Millions de Dhs » absentes du test du lot A (facteurs sensibles à la casse) : écrites avec l'unité acceptée, l'unité imprimée dite en note. Périodes « FY-2026 » refusées : montants annoncés hors période mis dans `reserves`.
- Le test du lot A lit `*/*.json` donc aussi `tirages/lot-B.json` (échec « schema incorrect ») : signalé, test non modifié.
- Piège d'outil : mon script de contrôle cherchait « 55,8 » pour « 55,80 » (faux « aucune ligne »). Format des décimales à tolérer.
- Contre-vérification faite par moi-même (même agent) : indépendance nulle, à refaire par verificateur-finance. Règle à proposer : le tirage doit inclure les cellules vides (fait : graine 32, 72 cellules dont 7 vides).
- SAF (SanlamAllianz Maroc) ajouté en fin de lot : 25 titres. Communiqué = graphique + texte, périmètre non dit, libellé « Chiffre d'affaires Global » (« primes émises » non imprimé) ; le T3 2025 (2 085) n'est que sur le graphique, lu au rendu. Tirage : SAF ajouté EN DERNIER avec le même générateur pour ne pas déplacer les 72 premiers tirages.
## 08/12/2026 — lot C « indicateurs T3 2026 » (24 titres)

Ce qui a coûté :
- **Le format a changé sous mes pieds** : la branche du lot A n'était pas encore publiée au départ ; je l'ai fusionnée après un `git fetch` tardif et ses tests ont imposé des unités (`kdh`, `KDH`, `Mdhs`, `MAD` refusés : KMAD, MDH, MMAD, DH), un libellé même pour les cellules vides (« (non imprimé) »), `fichier`/`pages`, `lu_sur_image`. Règle : refaire `git fetch` et lire les tests du format AVANT de générer, pas après.
- **Citation sans la valeur** : le test exige les chiffres de la valeur dans la citation ; mes citations en « MMDH arrondis » ou en commentaire (« 136,472 MD » pour 136 472 978) échouaient. Citer la ligne du tableau.
- **Un glyphe privé (U+F0E6) dans un pdftotext** casse une citation d'une seule ligne : citer par fragments (« a | b »), chaque fragment vérifié contre le texte.
- Pièges de contenu : endettement « financier », « global », « total » ou « dettes de financement » n'est pas un net (cellule `endettement_net` vide + `autre_…`) ; comparatif d'investissement qui est l'exercice COMPLET précédent (CTM) ; ligne « Trimestre » dont les colonnes de droite sont des cumuls (ALU) ; montant en dirhams exacts avec point de milliers (PPM) ; « -22.583 » en milliers (REB) ; colonne « T3 » portant une valeur différente du cumul sur une ligne de trésorerie (ENK) ; deux versions du même communiqué (MOX, une image) ; PDF = page web imprimée (SNEP).
- Le tirage (graine 33, 3 par titre, vides comprises) n'a trouvé aucune erreur, mais lecteur et contrôleur sont le même agent : à faire relire par verificateur-finance.
- Conflit à signaler au lot A : son test parcourt `*/*.json`, donc `tirages/lot-C.json` (chemin imposé) est lu comme un fichier de titre et échoue ; restreindre le glob.

## 08/12/2026 — lot A des indicateurs du 3e trimestre 2026 (24 titres)

Nouveau chantier, format `indicateurs_trimestriels/1` (un fichier par titre, `datasets/indicateurs_trimestriels/T3-2026/`). Ce qui a coûté ou qui est à retenir :
- **Un format à deux étapes** : j'ai d'abord conçu un fichier unique, la consigne du coordinateur l'a changé en cours de route (un fichier par titre, clés fixées). → Règle : pousser tôt le schéma et le test, les autres lots en dépendent.
- **Le mot d'un libellé n'est pas celui de la clé** : CIM publie un « endettement financier » (pas net), LES une « trésorerie nette » (positive), TGCC un « produit d'exploitation » (pas de chiffre d'affaires), MNG un « endettement consolidé » (sans « net »), TMA un endettement financier net NÉGATIF (signe positif = emprunteur, note de bas de tableau), MSA une trésorerie nette de 470 l'an passé (-470 au graphique). → Règle : lire la note de signe, ne jamais convertir un libellé voisin en endettement net, mettre le doute en `reserves`.
- **Comparatif de date différente** : SOT, AKD, TGCC, SGTM comparent au 31/12/2025, pas au 30/09/2025 ; la variation imprimée porte alors sur cette date.
- **Coquilles de l'émetteur dans la même pièce** : LBV « 15,9 MDH » pour 15,9 Md (tableau 15 941), LES +50 % au texte contre +48 % au tableau, AKD 1 424 au tableau contre 1 423 au texte, IAM variation de dette nette imprimée -16,9 % pour une dette qui monte de 16,9 %, CIH en-tête « 1er trimestre 2026 » sur des comptes au 30/09. → Le tableau prime, l'écart se note.
- **« MMDH » = milliards, « MMAD » = millions** : unités distinctes dans le même secteur (CIH/BMCI contre ADI/ADH).
- **Un PNB du seul trimestre n'est imprimé que par CIH** (barre empilée S1 + T3) ; les autres banques donnent le cumul. Vide motivé, pas de différence avec le S1.
- **Six PDF sans couche texte** (IAM, MNG, MSA, TMA, WAF, GAZ en double) : rendu 170-260 dpi puis recadrage ; `pdftotext` renvoie 1 octet. Le dépôt GAZ existe en deux fichiers (`_0` texte et l'autre image), contenu identique.
- **Le garde-fou de tirage ne voit pas la colonne** : retrouver la valeur sur la page ne prouve pas la bonne colonne ; la parade est la citation en ligne entière avec comparatif et la variation recalculée par le test. À renforcer si une relecture trouve un décalage.
- Un classificateur a refusé que j'écrive moi-même « valeur retrouvée » sur les cellules relues à l'écran dans le fichier de tirage : ces 15 cellules restent à `null` dans `tirages/lot-A.json`, à valider par la relecture indépendante.

## 08/12/2026 — lot B T3, corrections après relecture indépendante

Mesuré par la relecture : 75/75 cellules tirées conformes, 0 erreur de lecture ; mais 10 erreurs de DÉCISION et 8 réserves manquantes, toutes venues de dépôts voisins que je n'avais pas ouverts :
- **SAF** : le communiqué compare à une base 2025 COMBINÉE Sanlam + Allianz (6 532 / 2 085) non dite ; le publié de Sanlam Maroc au T3 2025 est 4 859 / 1 429. Les % imprimés (−5,8 %, +7,3 %) sont donc calculés sur une autre base que celle que j'avais rangée en `_n1`. Fusion rétroactive au 01/01/2026 (CP du 02/07/2026).
- **HAL** : T3 2025 réimprimé 1 494 contre 1 477 au dépôt d'origine (social 1 088/3 099 contre 1 089/3 100).
- **5 vides à tort** (ATL 2, MUT 2, RDS 1) : montants N-1 non imprimés au T3 2026 mais imprimés au T3 2025 ; je les avais motivés « non imprimé » après avoir cherché dans la seule pièce de l'année. Déjà écrit le 02/12 (« avant d'accepter un vide, chercher dans le dépôt de l'exercice précédent ») : leçon revenue deux fois.
- **SBS** : dette nette vide à tort ; la même série est publiée « endettement financier net 27 » au T2 et « excédent financier net 201 » au T3 → −201.
- Réserves oubliées : NEJ (cumul S1 91,4 > cumul 9M 44,92), JET (9M ≠ S1 + T3 en 2026, boucle en 2025), HPS (récurrents retraités 287/795 contre 252/730), RIS (% sur pro forma), VCNE, OUL (2 492,0 contre 2 491,0).
Règles : (1) pour tout communiqué trimestriel, télécharger le T3 de l'année N-1 et le T2 de l'année N, comparer chaque `_n1` au dépôt d'ORIGINE et boucler 9M = S1 + T3 ; (2) après une fusion ou un changement de nom, vérifier la base des comparatifs avant d'écrire un `_n1` ; (3) un vide « non imprimé » ne se motive qu'après lecture du dépôt de la période précédente. À proposer en test : bouclage S1 + T3 = 9M quand le dépôt du T2 existe.
## 08/12/2026 — lot C T3, corrections après relecture

La relecture a validé 71 cellules sur 71 ; les erreurs étaient hors tirage et toutes de décision :
- **Citation mêlant deux lignes** (PPM investissements : 12.067.096 appartient à « Désinvestissements »). Règle : zoomer à 200 dpi un tableau d'image avant de fixer une citation.
- **Incohérences d'émetteur non mises en réserve** (ENK colonne trimestrielle de trésorerie = variation, BAL 9M − S1 ≠ T3 de 377 KMAD, ALU 2025 de 0,28) et **hypothèse d'arrondi écrite sans preuve** (ZLD 233/234).
- Une réserve « à confirmer auprès de l'émetteur » (REB) alors que le RFA 2025 p.5 tranchait.
Règle à retenir : AVANT un lot trimestriel, ouvrir le communiqué du trimestre précédent (URL `CP_<Emetteur>_T2_26.pdf`, hors liste classée) et contrôler que 9M = S1 + T3 ; chercher aussi les soldes identiques d'un trimestre à l'autre. Une hypothèse se prouve ou ne s'écrit pas ; avant « à confirmer », chercher le bilan le plus proche.
## 08/12/2026 — corrections du lot A après relecture (4 erreurs de décision, 8 cellules)

Relecture : 72/72 cellules tirées conformes en valeur et en colonne (15 images comprises) ; 0 erreur de relevé. Mes erreurs, toutes des décisions :
- **Rangé un agrégat sous la clé d'un autre** : TGCC « produit d'exploitation » mis en chiffre d'affaires en notant « équivalence à confirmer ». Le RFS S1 (p.14) l'infirmait : CA 4 266 944, produit d'exploitation 5 476 888, et 9M − T3 ne correspondait à rien. → Règle : un doute d'équivalence se tranche dans l'état comptable de la même société AVANT d'écrire la cellule, pas dans une réserve. Contrôle systématique S1 + T3 = 9M contre `datasets/etats_financiers`.
- **Note qui cite un autre document sans l'avoir ouvert** (MNG : j'avais attribué au RFA 2025 un « endettement net »). Le RFA dit « endettement financier 12 674,4 » (p.68) ; c'est le communiqué T3 2025 qui dit « endettement net consolidé 15 881 ». → Règle : une note qui cite un autre document se vérifie dans ce document, page et mot compris.
- **Variations imprimées jamais recalculées hors paire de cellules** (BOA : +5 % imprimé contre +3,55 % et +5,81 %). Mon test ne couvrait que les clés `chiffre_affaires_*`. → Règle devenue test : toute variation a sa base en cellule et se recalcule (28 bases ajoutées ou variations déplacées en note ; CIH : écarts de +15,1/+15,5 % contre +17,9/+18,4 % recalculés, notés).
- **Comparatif d'un an N-1 jamais confronté à l'origine** (LES 1 378 contre 1 227 imprimé en 2025 ; LBV 4 867/4 866). → Règle : télécharger le communiqué T3 de l'an dernier (`_26` → `_25`) et comparer.
- Quand le montant exact est imprimé dans les états (BCP, BOA, BMC, CDM RNPG/RN, ATW PNB social), le prendre plutôt que l'arrondi du texte.
- Règle unique `endettement_net` écrite au README (libellé « net », définition ou même série « net » ailleurs ; jamais d'inversion d'une trésorerie nette ni d'un endettement brut).
Leçon qui revient deux fois (mon contrôle de tirage ne voit pas la colonne ; mes tests ne couvraient que les paires) : à traiter par des tests de recalcul, pas par des notes.

### 09/12/2026 — lot C T3, nouveau test du lot A (variations)
Le test exige une cellule de base pour chaque `variation_imprimee_pct` : j'avais laissé les bases imprimées au 31/12/2025 (ALU, CTM, MRL, PPM, SLM, SNP) dans les notes. Règle : une base imprimée devient une cellule `_fy25` (clé `autre_` pour une clé standard : `autre_endettement_net_fy25`) ; une base non imprimée ou non comparable (CTM investissements vs exercice complet, DSW Maroc, IMI CA T3) fait passer la variation en note « non recalculable ». Relire le README du lot A avant de générer, et refaire `git fetch` à chaque reprise.
