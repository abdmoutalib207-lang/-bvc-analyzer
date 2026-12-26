---
name: releve-etats-financiers
description: Relève l'historique des états financiers d'un titre (exercices depuis 2016, semestres depuis 2019) dans les documents officiels — AMMC, site de l'émetteur — chaque chiffre avec document, page, citation, unité et périmètre, au format de datasets/etats_financiers/<TICKER>.json. Lecture indépendante d'abord, comparaison à un tiers ensuite ; contre-vérification par échantillon avant toute PR. Utilisée par l'agent lecteur-comptes, contrôlée par verificateur-finance.
---

# Relever les états financiers d'un titre

Méthode fixée le 11/11/2026 après le lot 1 (ATW, IAM, ADI, LHM, MNG), pièges
complétés le 12/11 par le lot 2 (ADH, CSR, TGCC, MSA) : voir
`ERRORS.md`, famille 29, et `datasets/etats_financiers/README.md` (schéma).

## 0. Définition de terminé — à recopier dans la consigne de l'agent

Un titre est TERMINÉ quand :
1. `datasets/etats_financiers/<TICKER>.json` existe et passe
   `tests/test_etats_financiers_schema.py` ;
2. chaque cellule non nulle porte document, URL, sha256, page, citation,
   unité de la pièce, périmètre, statut ; chaque cellule nulle porte sa raison
   (« non publié », « document introuvable », « non lu dans ce lot ») ;
3. la comparaison à la source tierce est faite APRÈS la lecture, et chaque
   écart > 1 % est tranché pièce en main ;
4. `verificateur-finance` a relu un échantillon tiré au hasard (graine
   écrite, au moins 12 cellules par titre, valeur masquée) et le rapport dit
   l'effectif et les erreurs ;
5. la branche est poussée ; la PR n'est fusionnée qu'après ce contrôle.

## 1. Lire d'abord, comparer ensuite

**Jamais partir de la valeur d'un tiers** pour la chercher dans le PDF : cette
méthode confirme qu'un nombre existe dans la pièce, pas qu'il est sur la bonne
ligne (lot 1 : résultat d'exploitation COURANT pris pour le résultat
d'exploitation, signe inversé sur MNG 2019).

Pour chaque période : ouvrir l'état (compte de résultat, bilan, flux),
repérer la ligne par son LIBELLÉ EXACT et la colonne par sa DATE, lire la
valeur, PUIS seulement comparer.

## 2. Pièges connus

| Piège | Parade |
|---|---|
| « Résultat d'exploitation courant » / « Résultat opérationnel courant » | `resultat_exploitation` = ligne SANS « courant » ; la courante va dans `resultat_exploitation_courant` |
| EBITDA « ajusté », EBE de rapport de gestion (« * ») | `ebitda_ajuste`, indicateur non audité, jamais dans `ebe` |
| Unité : états en milliers de dirhams, communiqués en millions | `unite_source` = unité de la PIÈCE ; la valeur stockée est en MDH ; le test contrôle le rapport |
| Séparateur de milliers : espace OU point (« 1.603.939 »), parfois mêlés dans un même rapport | lire le nombre entier avec sa colonne, vérifier l'ordre de grandeur contre le chiffre d'affaires de la même table |
| Ordre des colonnes « ancien à gauche » (Managem 2020) | vérifier la colonne sur une valeur connue de la même table |
| Colonne comparative d'un document ultérieur (retraitement possible) | statut `lu_dans_document_ulterieur_comparatif` ; garder la valeur d'origine si elle est lisible |
| PDF en image, sans couche texte | le dire dans la cellule ; ne pas déduire |
| Dette nette (décision du 24/12/2026) | JAMAIS calculée par nous : relever dans `dette_nette_publiee` celle que la société imprime (« endettement net », « dette nette »), avec `definition_emetteur` (ses mots, document, page) ou `null` ; « trésorerie nette » seule n'en est pas une ; rien de publié : case vide. Les lignes ci-dessous qui parlent de composantes ou de définition unique décrivent les anciens relevés |
| Intérêts minoritaires | stockés positifs (convention du README), même si la pièce les imprime en déduction |
| Nombre d'actions autour d'une opération sur titres | registre `SPLITS` / `HISTORIQUE_ACTIONS` de `bvc_config` (R11) ; réserve dans la cellule |
| Banque | PNB, RBE ; pas de dette nette |
| Assureur (lot 7) | `insurance` : CA = primes émises, ou en IFRS 17 le « chiffre d'affaires » publié (WAF : produits des activités d'assurance) ; rupture de série dite en réserve ; ATL (normes marocaines) sans résultat d'exploitation |
| Tableau des flux décalé (ATL 2025 : totaux « A » / « B » imprimés trois lignes au-dessus de leurs valeurs) | rapprocher des flux de la colonne comparative suivante et de la variation de trésorerie ; ne pas lire le total par son libellé |
| Caractères de contrôle dans le texte extrait (`\x02` entre milliers, `\ue01e` pour « fl ») | normaliser avant d'écrire les regex de libellé ; un regex de libellé non ancré attrape la ligne de flux « … résultat opérationnel » : ancrer sur le début de ligne |
| Fusion après clôture (Sanlam Maroc / Allianz, 02/07/2026) | dire le périmètre de chaque période ; une fusion postérieure à la clôture ne touche aucune période relevée |
| Liste AMMC « États financiers » incomplète | essayer l'URL directe `https://www.ammc.ma/sites/default/files/<Nom>_RFA_<AAAA>.pdf` et `_RFS_S1_<AA>` |
| Colonnes en ordre CROISSANT, et pas les mêmes d'un état à l'autre (Marsa Maroc S1 2022 : bilan « 31/12/2021 \| 30/06/2022 », compte de résultat « 30/06/2021 \| 30/06/2022 ») | lire l'en-tête de date de CHAQUE état, jamais déduire la colonne d'un état voisin |
| Colonne « proforma » en plus des deux périodes (TGCC S1 2025 : trois colonnes) | compter les colonnes sur l'en-tête ; prendre « les deux dernières » a donné le S1 2024 pour le S1 2025 |
| Douze mois glissants (exercice + S1 N − S1 N-1) quand une filiale est entrée ou sortie (Risma, CMG, contre-lecture du 26/12/2026) : l'exercice la compte 12 mois, le S1 N-1 publié zéro | vérifier sur combien de mois l'exercice la compte ; un S1 N-1 à deux colonnes (publié, pro forma) bloque le calcul tant que ce point n'est pas tranché |
| Flux retraités dans le document suivant (Marsa Maroc 2022 : flux d'exploitation 968,4 au rapport 2022, 1 501,4 en comparatif du rapport 2023) | garder la valeur du dépôt d'ORIGINE ; signaler l'écart dans la cellule |
| Sous-total mal libellé dans la pièce (Cosumar 2025 : « Autres produits et charges… non courants » imprimé sur le résultat des activités opérationnelles) | refaire l'addition des lignes au-dessus ; la ligne est celle que l'arithmétique désigne, le libellé fautif se cite en réserve |
| Signe des minoritaires qui change d'un document à l'autre (Addoha) | retenir le sens qui boucle « ensemble − part du groupe − minoritaires », et le dire dans la cellule |
| Dépôt en image (Marsa Maroc 2016-2017, coupure de presse Addoha 2016) | cellule vide « image sans texte » ; lire la colonne comparative du dépôt suivant seulement avec le statut comparatif |
| Société cotée récemment (TGCC, fin 2021) | aucun dépôt AMMC avant la cotation : « document introuvable », jamais un chiffre de prospectus présenté comme publié ; nombre d'actions d'avant l'introduction signalé non comparable |
| Dette nette publiée qui ne recoupe pas la nôtre (TGCC : titres de placement retranchés) | garder les deux, dire la différence de composantes ; une dette nette publiée dont le périmètre consolidé n'est pas établi n'est pas retenue (Cosumar) |
| Tableau des flux semestriel dont le comparatif est l'exercice précédent (TGCC S1 2022 : « 30/06/2022 \| 31/12/2021 ») | lire l'en-tête de date de CHAQUE état ; une valeur de semestre égale à celle de l'exercice de la même année est suspecte ; sans colonne 30/06, la cellule est vide |
| Dette nette après IFRS 16 (Cosumar 2019 : 86,7 de dettes de contrats à droit d'usage dans les dettes non courantes, 13,0 de dérivés dans les courantes) | retirer les dettes de location et les dérivés quand la pièce les isole (montants cités dans `composantes_exclues`), sinon réserve « comprend des dettes de location non isolées dans la pièce » |
| Dette de location absente du bilan mais chiffrée dans la note des dettes financières (TGCC, crédit-bail ; Sothema, « Dont crédit-bail » de la note 14 / 4.11) | lire la note avant de déclarer « non isolée » ; prendre chaque exercice dans SA propre pièce, la ventilation peut changer dans le comparatif suivant à total égal ; deuxième récidive (TGCC lot 2, Sothema lot 3) : ouvrir la note des dettes financières de CHAQUE exercice AVANT d'écrire toute réserve de location |
| Signe des minoritaires imprimé inversé d'un dépôt à l'autre (Sothema 2020-2023 et S1 2020-2024) | recalculer résultat net ensemble − part du groupe ; le signe qui boucle est retenu, la réserve dit le signe imprimé |
| Ligne « Résultat opérationnel » absente de l'état (Sothema 2021-2023) | somme de lignes publiées (courant + autres produits et charges opérationnels, dernier sous-total), statut calculé, dite dérivée ; vérifier par l'identité jusqu'au résultat net |
| Dividende dont le texte extrait perd le premier chiffre (Sothema « 8 MAD » pour 28) | rendre la page et lire ; la citation reprend le chiffre lu, la note le dit |
| Ligature « ﬁ » (« ﬁnancières ») et caractère « � » dans les libellés extraits | écrire les regex de libellé avec les variantes (`(fi\|ﬁ)`, `\S*`) ; un libellé introuvable n'est pas une ligne absente |
| Dette financière non courante = dette de location (Sonasid, note 23) | la retirer au chiffre du BILAN (123,192), pas au chiffre arrondi de la note (123,2) ; même règle partout où la note identifie les deux |
| Colonnes d'un en-tête que le texte extrait réordonne (Risma S1 2026 : texte « 30/06/26 » en premier, page rendue « 30/06/25 publié, 30/06/25 pro forma, 30/06/26 ») ; ancien exercice à gauche dans les rapports annuels Risma | rendre la page avant de choisir la colonne ; le même rapport peut ranger le compte de résultat et le bilan dans des sens différents |
| Unité qui change dans un même émetteur (Risma : KMAD jusqu'au S1 2023, MDH arrondis ensuite) ; minoritaires = ensemble − part du groupe arrondis, qui diffère de 1 de la valeur imprimée | `unite_source` par cellule ; stocker la valeur imprimée avec le signe qui boucle (le test d'unité exige le jeton) |
| Ligne seule dans une colonne (CMT « Trésorerie - Passif 3 192 138,82 ») : la colonne n'est pas imprimée | placer le montant par l'équilibre du bilan (total passif moins les autres masses) |
| Tableau des flux semestriel « 30/06/N \| 31/12/N-1 \| variation » (RDS, CMGP) | la 2e colonne est un exercice complet : elle donne le flux de l'exercice précédent en comparatif, jamais celui du semestre précédent |
| Compte de produits et charges social marocain à quatre colonnes dont les vides ne sont pas imprimées (SRM) | 3 jetons = propres, total, précédent ; 4 jetons = propres, antérieurs, total, précédent ; lire l'en-tête avant de choisir la colonne |
| Texte extrait à espaces parasites (RDS RFA 2023 : « (27 80 9) ») | le jeton se lit sans ses espaces intérieurs mais le libellé brouillé fausse les tests de citation ; rendre la page, citer ce qui est lu et le dire dans `note` |
| Libellé coupé sur deux lignes avec les montants entre les deux (Risma FY2024 flux d'investissement) | citer les trois fragments d'une seule chaîne |
| Retraitement silencieux d'un comparatif (RDS : changement de méthode de reconnaissance du chiffre d'affaires, 2024 : −79,7 retraité contre −82,8 d'origine) | garder la valeur du dépôt d'origine et mettre la valeur retraitée en réserve |
| Communiqué ou page d'un autre format dans le rapport (SRM RFA 2019 : CA semestriel 130,9 à la p.106, états annuels p.109) | repérer la page des états de synthèse de l'exercice avant de conclure qu'un chiffre est étranger ; lire le sha256 et la page du dépôt d'origine |
| Deux lignes « TOTAL III » sur la même page de bilan (trésorerie actif et trésorerie passif, SRM 2020) | citer le libellé de la masse (« TRÉSORERIE - PASSIF »), jamais un « TOTAL » seul ; relire la colonne et la masse pièce en main |
| Tableau d'endettement dont la colonne de gauche est étiquetée « 30/06/2025 » mais porte le 31/12/2025 (T2S S1 2026) | recouper la colonne à une valeur du bilan de la date (trésorerie actif 359 641 = bilan du 31/12/2025) avant de lire |
| Bilan à libellés décalés d'une ligne (HPS 2023 : « Trésorerie passif 1 466 472 » = impôts différés passifs) | additionner le passif circulant, recouper à la trésorerie de clôture du tableau des flux ; dire le décalage dans la formule |
| Dépôt à police encodée dont le rendu est lisible (Aradei 2018, S1 2019) | rendre la page ; lire les colonnes sur le rendu ; sinon cellule vide « police encodée » |
| Montants imprimés sur des lignes séparées des libellés (HPS 2023 p.39) ou ligature « ﬀ » (Chiﬀres d'aﬀaires) | rendre la page ; écrire les regex avec la ligature ; citer ce qui est lu |
| Colonne « pro forma » du tiers (PF) sur plusieurs exercices (HPS) | lire l'état de l'exercice dans SON rapport ; ne jamais s'aligner sur la valeur PF |
| Nombre d'actions autour d'une division du nominal (HPS 2023, T2S 2026) | imprimé par période, sans ajustement (R11) ; la division est dite dans la note |
| Police encodée (LBV 2016-2018, S1 2019) : `pdftotext` sort des lettres décalées et AUCUN chiffre, ce n'est pas forcément une image | `pdfplumber` rend les caractères en `(cid:N)` ; N + 29 = code ASCII (cid:19 → « 0 », cid:15 → « , », cid:3 → espace ; cid:183 = apostrophe). Reconstruire les lignes par `top`, puis relire la valeur sur le rendu de la page avant de l'écrire |
| En-tête d'un tableau des flux qui contredit ses propres lignes (Auto Nejma S1 2026 : colonnes imprimées « 30/06/2026 \| 30/06/2025 », mais la 1re porte le résultat net 146 966 du S1 2025) | recouper l'en-tête avec une ligne connue du MÊME tableau (résultat net) et avec le compte de résultat du dépôt ; écrire la valeur de la bonne colonne et la raison dans la cellule |
| 2e colonne d'un tableau des flux semestriel : exercice complet précédent (Label'Vie, Auto Nejma S1 2024) OU même semestre N-1 (Lesieur Cristal, BMCI) | varie d'un émetteur à l'autre : lire l'en-tête de date de CHAQUE tableau ; ne jamais lire le semestre précédent dans une colonne qui porte « 31/12 » |
| Tiers qui range « Résultat d'exploitation courant » sous « Résultat d'exploitation » (MASI Screener pour Lesieur Cristal ; son « Résultat opérationnel » = résultat des activités opérationnelles) | contrôler `resultat_exploitation` contre la ligne SANS « courant » ; un écart de ce type n'est pas une erreur de la pièce |
| Caractère de contrôle dans un libellé extrait (« P\x07 art du groupe » dans BMCI) | écrire les regex avec `.{0,2}` entre les lettres et nettoyer la citation ; un libellé « absent » peut n'être qu'un libellé abîmé |
| Texte et montant qui se contredisent dans un projet de résolution (BMCI 2021 : « 43 dirhams par action » pour 132 792 860 DH = 10 DH) | rendre la page, constater la contradiction, ne pas retenir le dividende (non relevé, motif écrit) |
| Société qui ne publie du consolidé qu'à partir d'un exercice (Auto Nejma : 2023) | chaque période porte son périmètre (`social` / `consolide`) ; en social, pas de part du groupe ni de flux (« sans objet ») ; le chiffre d'affaires social peut devoir se sommer (ventes de marchandises + ventes de biens et services produits) |
| Format comptable « - 123,45 F- » (Jet Contractors S1 2024, S1 2025, CPC 2023) : le tiret initial n'est pas un signe | ne pas lire de signe sur ces montants ; un flux dont le signe ne se vérifie ni par l'arithmétique (variation = I + II + III) ni par un comparatif propre reste vide motivé |
| Trois colonnes dont une « PROFORMA » (JET RFA 2024 : 2024, 2023, 2023 proforma) ou « S1 N, S1 N-1, exercice N-1 » | lire l'en-tête de CHAQUE état ; jamais la proforma ; une colonne « 31/12 » d'un tableau de flux semestriel peut porter un autre exercice |
| En-tête de colonne qui contredit ses valeurs (Eqdom S1 2026 : flux « 30/06/2025 » = exercice 2025 ; Auto Hall S1 2026 : CPC « 31 décembre 2025 » = S1 2025) | recouper la colonne à une ligne connue (le résultat net) avant de la lire ; une valeur de flux égale à celle de l'exercice est suspecte |
| Établissement de crédit (Eqdom) : « XI. Résultat net du groupe » est le résultat de l'ENSEMBLE ; pas de « résultat d'exploitation » | RNPG = « 33. Part du groupe » ; archétype `bank`, PNB / RBE, `resultat_exploitation` vide motivé |
| Même grandeur à deux valeurs dans une pièce (Eqdom 2023 : PNB 553 344 au CPC, 553 296 à l'état des soldes de gestion) | le chiffre du CPC ; l'écart se dit dans la cellule (ligne « produits sur titres de propriété ») |
| Comparatifs qui divergent pour une période sans dépôt d'origine (Eqdom 2019 : flux 141 096 contre 132 916) | trancher par l'arithmétique (la valeur qui boucle avec la variation de trésorerie et l'ouverture/clôture) ; une colonne comparative peut porter les détails d'une année et les TOTAUX de l'année précédente (141 096 = total 2018) ; tout dire en note, statut comparatif |
| Flux retraités dans le document suivant (Auto Hall 2024 : 1 319 513 devient 805 812 en comparatif) | garder le dépôt d'origine, dire le retraitement dans `note` |
| Libellé qui contient l'année (« Intérêt hors groupe hors résultat 2024 ») : le premier jeton de la ligne est l'année | inclure l'année dans le motif de libellé |
| Tableau des flux « qui ne boucle pas » (Jet 2017) : colonne décalée d'une ligne, le total est imprimé sur la ligne d'en-tête du bloc suivant et la ligne du libellé porte la variation du BFR | avant de conclure à une incohérence de la pièce, chercher le total sur les lignes voisines et vérifier qu'il boucle (flux − investissement − financement = variation de trésorerie, CAF + BFR = flux) |
| Signe d'une ligne de cession inversé dans le flux d'exploitation (Auto Hall, dépôt d'origine 2024 : « produits de cession » positif, « encaissements » négatif à l'investissement) | rapprocher la somme exploitation + investissement du dépôt suivant : si elle est inchangée et que l'émetteur a corrigé, publier la valeur corrigée (statut comparatif) et dire l'erreur ; une erreur de signe n'est pas un reclassement |
| Fonds de titrisation consolidé (Auto Hall, FT Auto Mobility depuis 2023) dans les « autres passifs » | la dette nette de l'émetteur le contient : le dire dans la formule, signaler la rupture de série, ne pas retrancher les actifs du fonds sans note |
| Nombre de titres qui change avec une augmentation de capital (Jet : 2 400 000, 2 972 380, puis 3 029 522) | lire le tableau de répartition du capital de CHAQUE exercice ; ne jamais étendre le nombre actuel en arrière |
| Dette nette d'un groupe dont une note ne ventile pas les passifs (Auto Hall) : formule du bilan = « Endettement » publié | calculer sur les composantes ET porter l'indicateur publié en `dette_nette_publiee` ; ne pas écrire « non isolé » sans avoir ouvert la note |
| Texte extrait où « Passifs non courants » inclut les capitaux propres (Auto Hall) | additionner les sous-totaux avant de s'y fier |
| Pages image : l'ordre des états ne se devine pas | planche-contact (`pypdfium2`, 12 à 16 pages par image) pour situer bilan, CPC, flux, puis rendu à 3× et lecture ; les pages de rapports de commissaires aux comptes ne sont pas les états |
| (lot 11) Texte extrait à couches superposées (Oulmès S1 2023, Oulmès 2017) : chiffre FAUX sans que rien ne le signale (capitaux propres 660 441 pour 660 554 au rendu) | rendre toute page dont le texte a des en-têtes de dates incohérents ; ne jamais s'en tenir au texte extrait pour un bilan |
| (lot 11) Pages intitulées « Comptes consolidés » qui portent des états SOCIAUX en dirhams (Oulmès S1 2020, p.15-17) | lire « Résultat net part du groupe » et le périmètre avant de prendre la page pour le consolidé ; le consolidé était au communiqué, au tableau des flux et au tableau de variation |
| (lot 11) Ordre des colonnes différent d'un état à l'autre d'un MÊME rapport (Mutandis RFA 2019 : CPC « 2019 \| 2018 », agrégats « 2018 \| 2019 » ; RFA 2021 : CPC « 2020 \| 2021 », flux « 2021 \| 2020 ») | choisir la colonne sur l'en-tête de chaque état, puis recouper une valeur de l'exercice dans le rapport suivant |
| (lot 11) Colonne marquée « * » = pro forma IFRS 16 (Mutandis 2018) ; exercice RETRAITÉ dans le rapport suivant (Mutandis 2023 dans le RFA 2024, cession des bouteilles) | ne pas lire le N-1 pro forma comme la valeur publiée ; garder le dépôt d'origine, mettre le retraité en réserve |
| (lot 11) EBE / résultat d'exploitation / dette nette du tiers : Mutandis (EBE − autres produits et charges d'exploitation ; dette nette sans retrait des VMP ni des locations), Unimer (résultat d'exploitation − DEA des écarts d'acquisition) | l'écart de définition se vérifie par différence de lignes imprimées avant d'être arbitré ; la ligne de la pièce est retenue |
| (lot 11) Colonne de notes à suffixe lettre (« 4.3.a », « 43a ») devant les montants (Unimer) | le lecteur de lignes doit accepter les notes « 1.3.f & 4.6 » et « 43a », sinon la cellule sort vide |
| (lot 11) Séparateur de milliers « ! » dans le texte extrait (Promopharm 2016, 2018) ; recherche de libellé insensible à la casse qui tombe sur le titre (« Evolution du chiffre d'affaires » avant « Chiffre D'affaires 299 390 ») | normaliser « ! » en « . » et le dire dans la note ; ancrer la recherche (casse, présence de deux espaces puis un nombre) |
| (lot 11) Comptes sociaux marocains à 3 ou 4 colonnes selon les vides imprimés (Promopharm : « propres, total, précédent » / « propres, 0,00, total, précédent ») | 2 jetons = ligne de synthèse « (=) résultat … », courant puis précédent ; sinon compter les jetons avant de choisir la colonne |
| (lot 11) `composantes_incluses` de `dette_nette` est un DICTIONNAIRE composante → libellé (le générateur le lit ainsi) et chaque raison de cellule vide doit correspondre à un motif de `_RAISONS` de `pipeline/etats_publies.py` | ajouter le motif public au lot, ne pas déformer la raison |
| (lot 11) Une page image à texte « fantôme » (attestation de Promopharm S1 2026) peut porter le chiffre exact quand le tableau de synthèse l'imprime tronqué (« 6.79m » contre 6 798 808) | rendre l'attestation d'examen limité, comparer au bilan, dire l'écart en réserve |
| (lot 12) Tableau des flux dont les colonnes sont dans l'ordre inverse de leur en-tête alors que bilan et compte de résultat du même rapport sont corrects (Agma RFA 2020 p.57 : colonne « 2019 » = exercice 2020) ; rapport N qui reprend les tableaux N-1 | N-2 sans l'exercice N (Agma RFA 2021) | recouper la colonne par la chaîne de trésorerie (clôture N-1 = ouverture N) et par le résultat net, jamais par l'en-tête ; chercher l'exercice dans le rapport suivant (statut comparatif) |
| (lot 12) Société étrangère cotée (Ennakl, dinars tunisiens) : le relevé garde `valeur_mdh` en millions de TND avec `unite` « MTND » et `devise` « TND », sans conversion ; le générateur ne le publie pas tant que l'écran affiche « millions de DH » en dur | ne jamais mélanger une devise dans un relevé en MDH ; écrire la devise au niveau du document ET de la note de chaque cellule |
| (lot 12) Libellé de flux sur DEUX lignes avec les montants sous le libellé (Salafin « FLUX DE TRESORERIE NETS PROVENANT DES ACTIVITES » / « D'EXPLOITATION ») ; « - 1 511 » (tiret séparé du nombre) ; ligne dont seule la colonne N-1 est imprimée (Disway « Résultat minoritaire » 2022 : le seul jeton est celui de 2021) | lire la ligne SUIVANTE quand le libellé n'a pas de montant ; compter les colonnes et vérifier l'identité ensemble − part du groupe − minoritaires : un jeton unique n'est pas forcément la colonne N |
| (lot 12) Tableau de communiqué de presse qui mélange bases (Agma : chiffre d'affaires SOCIAL 95,7 et RNPG consolidé 38,5 dans le même tableau) ; page de journal ou de presse au lieu du rapport (Disway 2016, 2018) | ne relever que les lignes dont la base est écrite ; une publication légale de presse est un dépôt : la lire sur le rendu |
| (lot 12) Tableau des flux : colonne douteuse (en-tête inversé, rapport qui reprend les tableaux de l'exercice précédent) | joindre à la cellule `flux_exploitation` la `tresorerie` {ouverture, cloture} ; `tests/test_etats_financiers_schema.py` exige ouverture(N) = clôture(N-1) (0,0025 près) : ce contrôle aurait trouvé Agma 2020 sans lecture d'image |
| (lot 13) Liste « États financiers » de l'AMMC sans S1 ou aux RFA en image (Dari Couspate) | ouvrir aussi la liste des COMMUNIQUÉS de l'émetteur (`/fr/communiques-presse-emetteurs?field_emetteur_target_id_verf=<id>`) : « Résultats financiers … » porte les comptes en texte ou en une page ; les enregistrer au registre avec la fiche communiqué |
| (lot 13) Signe des intérêts minoritaires qui change dans un MÊME dépôt (AFMA S1 2026 : « −358 » = part réelle, « −2 164 » = déduction d'une part positive) | recalculer ensemble − part du groupe ; stocker le signe qui boucle, garder le jeton imprimé, le dire en note |
| (lot 13) Dette nette du tiers = la nôtre + locations IFRS 16 + crédit-bail (AFMA) ou + titres de placement (Dari) | vérifier l'écart par addition des lignes chiffrées (AFMA FY2025 : 44,147 + 82,810 + 10,605 = 137,562) avant d'arbitrer ; sans tableau des flux (comptes sociaux), les titres de placement ne sont pas retranchés |
| (lot 13) Société de crédit-bail (Maghrebail) : « Produit net » sans mot « bancaire », pas de total des capitaux propres au bilan | archétype `bank` sur pièce ; capitaux propres = somme des postes 11, 12, 14, 16 recoupée au total « capitaux propres et assimilés » ; un tableau en milliers peut imprimer une ligne en dirhams exacts (RFA 2024 p.58) |
| (lot 13) Libellé de total sur deux lignes avec le montant seul sur la sienne (flux d'investissement AFMA 2019, EBE Dari 2019, Maghrebail 2024 « - 10 813 » séparé de son signe) | citer le fragment qui porte le montant, dire où est le libellé, ne pas conclure à une ligne absente |
| (lot 13) Société qui publie des comptes consolidés provisoires non audités à côté du social (Dari 2025) | garder une seule base pour la série, mettre le consolidé en réserve avec sa page ; le tiers peut lire l'autre base : écart de base, pas d'erreur |
| (lot 13) État C3 « bénéfice distribué par action » d'un établissement de crédit (Maghrebail) : colonne N = dividende VERSÉ pendant N, au titre de N−1 | prendre le dividende de l'exercice dans le projet d'affectation ou l'avis d'AGO ; recouper par le pont du report à nouveau (RAN N+1 = RAN N + résultat − dividende × nombre d'actions − variation des réserves) |
| (lot 13) Dividende « non proposé » au rapport de gestion (Dari 2019, 2022, 2023) | lire l'avis d'AGO et le CP post-AGO (liste des communiqués) : l'assemblée a statué ensuite ; recouper par le pont des capitaux propres |
| (lot 13) Colonne « 31/12 » ou colonne de l'exercice précédent prise pour le semestre (MIC S1 2024, MGL S1 2026) ; libellés décalés d'une ligne par l'émetteur (AFMA 2024) | chercher les valeurs identiques entre périodes consécutives ; boucler exploitation + investissement + financement = variation de trésorerie ; `tests/test_etats_controles_croises.py` |
| (PR 448-452) Page du BILAN recopiée sur le résultat et les flux, qui sont une ou deux pages plus loin (Stokvis, Fénie Brossette, S2M S1 2026) : la valeur est juste, la page citée fausse, et le contrôle des valeurs ne le voit pas | une page par ÉTAT, jamais une page par période ; avant la PR, chercher chaque nombre dans le texte de SA page (`pdftotext -f p -l p`) et regarder le titre des pages image |
| (20/12) Crédit-bail des comptes sociaux écrit « non chiffré » (Colorado, relevé initial) alors que l'état B10 « Tableau des biens en crédit-bail » des rapports annuels donne les redevances restant à payer (< 1 an, > 1 an) ; total imprimé qui omet une ligne (Colorado 2023) | ouvrir l'état B10 de chaque rapport annuel avant d'écrire « non chiffré » ; citer les deux colonnes et le total imprimé, refaire l'addition ; ces redevances sont non actualisées et comprennent les intérêts |
| (23/12/2026) Flux d'exploitation à DEUX lignes, « avant impôts » puis « (a) » après impôts payés (Maroc Telecom, sept semestres faux pendant six semaines) ; libellé et montants sur des lignes séparées, donc citation sans libellé | retenir la ligne qui entre dans la somme (a) + (b) + (d) = variation de trésorerie ; même ligne pour les semestres et les exercices ; une citation réduite à des chiffres doit porter une note qui nomme la ligne |
| (23/12/2026) Semestre absent de la liste « états financiers » de l'AMMC (Holcim Maroc S1 2026) | ouvrir la liste des communiqués du même émetteur : le PDF des comptes y est |
| (SRM, 23/12/2026) Commentaire en tête du dépôt qui contredit ses propres états (SRM S1 2021 : −6 556 004,56 au texte, −6 446 004,56 au compte ; S1 2018 : commentaire recopié du S1 2017 ; S1 2026 : chiffres intervertis) | lire les ÉTATS, jamais le commentaire ; chercher un erratum dans la liste des communiqués |
| (SRM) Dépôt semestriel de la liste « États financiers » réduit au commentaire (S1 2021) ou absent (S1 2022, 2023, 2025) | les états complets sont dans la liste des communiqués, pages 3 et suivantes comprises (`&page=0..7`) ; un tiers qui a le bilan prouve que la pièce existe |
| (SRM) Rapport annuel dont la liasse est en image, tableaux couchés | OCR (`tesseract`) des pages droites PUIS tournées à 90°, seulement pour situer l'état des soldes de gestion et le tableau du capital ; la valeur se lit ensuite sur le rendu |
| (SRM) Comptes sociaux sans tableau des flux : contrôle gratuit | capitaux propres N = N−1 + résultat − dividende distribué, sur toute la série, au centime |
| (SRM 2019) Ligne qui imprime deux fois le même nombre (« 34 353 679,75 34 353 679,75 ») | le second est la colonne VARIATION quand l'exercice précédent est vide : l'écrire dans l'en-tête |
| (CIM, 23/12/2026) Rapport financier semestriel en image à l'AMMC | chercher d'abord le communiqué du même semestre (`<Nom>_S1_<AA>.pdf`, y compris par nom direct) : les mêmes états y sont souvent en texte |
| (CIM) « Excédent brut d'exploitation » des chiffres-clés consolidés d'un communiqué | ligne `ebitda_ajuste` (indicateur non audité), jamais `ebe` ; « Chiffre d'affaires opérationnel » n'est pas la ligne du compte de résultat |
| Note « Dividendes » à colonnes « Décision de distribution N » (Dar Saada) : c'est le dividende décidé PENDANT N, au titre de N−1 (3,00 DH « 2019 » était celui de 2018 ; la proposition au titre de 2019 est nulle) | rattacher au projet d'affectation de l'exercice (« Distribution des dividendes … ») et au bénéfice distribué du tableau social |
| Total de la note des dettes financières faux dans le dépôt (Dar Saada 2018 : 4 066 033 pour 3 216 033, une ligne comptée deux fois) | additionner les lignes du bilan, puis comparer au comparatif du rapport suivant |
| Comptes annuels ou semestriels marqués « introuvables » (Auto Hall 2017, Dar Saada S1 2019) | essayer le nom de fichier direct sur le modèle des voisins (`<Société>_conso_<AAAA>.pdf`, `_conso_S1_<AA>`, `_conso_S2_<AA>`) avant de conclure |
| Premier exercice IFRS (Dar Saada 2017) : 2016 déposé en normes marocaines, retraité dans le dépôt suivant | garder le dépôt d'origine avec son référentiel, écrire en réserve que la série n'est pas comparable et donner le montant retraité |
| Motif de case vide faux (Dar Saada : « aucun endettement net publié » alors que le rapport de gestion l'imprime en toutes lettres) ; même mot, autre définition (« endettement global net » hors concours bancaires et trésorerie non déduite depuis fin 2022) | chercher « endettement » dans chaque document avant d'accepter le vide ; rapprocher le chiffre du bilan pour établir sa définition et l'écrire en réserve |
| Composante retraitée au comparatif suivant (Dar Saada, trésorerie 2024 : 425 368 puis 356 260) | comparer aussi les composantes de la dette nette au document suivant, pas seulement les lignes principales |
| « Non relevé » laissé des mois sur des pages en image parfaitement lisibles (Promopharm : bilans, soldes de gestion de 2020 à 2026) | rendre les pages et contrôler chaque bilan (permanent + circulant + trésorerie = total) et l'EBE jusqu'au résultat d'exploitation : une image qui boucle au centime est aussi sûre qu'un texte |
| Dividende absent du rapport annuel (Promopharm : total distribué seulement) | ouvrir les avis d'assemblée et le communiqué post-assemblée (liste des communiqués) : montant par action et nombre d'actions y sont imprimés |
| Comptes d'associés gonflés au 30 juin (Promopharm : 30 ou 40 MDH) | ce sont les dividendes votés à payer, pas une dette financière : hors dette nette, à dire dans les exclusions |
| Motif de case vide faux, récidive (Ennakl : « aucun dépôt S1 2024 » alors que la pièce est dans la liste des communiqués ; Promopharm : « montant global » pour des années sans distribution) | « aucun dépôt » ne s'écrit qu'après avoir ouvert les DEUX listes AMMC ; un dividende vide se motive après le pont des capitaux propres (N+1 = N + résultat − distribution) |
| (relevé du 23/12/2026) Fiche AMMC sans fichier, d'où « document introuvable » (Jet 2018, Risma 2018, S1 2019 et RFA 2019) | le fichier peut exister à son adresse directe : essayer les variantes de nom du même émetteur (`_conso_2018`, `_conso_S2_18`, `_S1_19`, `_RFS_S1_2019`, `_RFA_2019_0`) avant d'écrire la raison ; le dire dans `libelle_ammc` et mettre la LISTE en `page_emetteur_ammc`, jamais une fiche devinée |
| (relevé du 23/12/2026) Dividende absent des rapports de gestion | état C3 des comptes sociaux, « bénéfices distribués par action » : Jet range le dividende dans la colonne de l'exercice auquel il se rapporte, Risma dans celle de l'exercice où il est VERSÉ (« de l'exercice précédent ») ; recouper par les dividendes versés du tableau des flux. Les tableaux de dividendes voisins peuvent être ceux des filiales |
| (relevé du 23/12/2026) Montant total d'un dividende différent de dividende × actions à la clôture (Jet 2018 : 4,50 × 2 972 380, et non 2 400 000) | augmentation de capital entre la clôture et le paiement : garder les deux nombres, mettre le total en note |
| (relevé du 23/12/2026) Tiret imprimé pour une composante nulle (Risma 2016, disponibilités « - ») | ne pas créer de composante sans chiffre : la retirer de la formule et l'écrire dans `composantes_exclues` |
| (lot 13, 24/12) « Aucun tableau des flux » écrit sur la foi du texte extrait, alors que le rapport contient, en pages scannées, les comptes consolidés complets (Afriquia Gaz 2020, 2021) | avant d'écrire une raison définitive, faire la planche-contact des pages sans texte et passer l'OCR sur le mot « flux » ; une page de communiqué en fin de rapport n'est pas le rapport |
| (lot 13, 24/12) Nombre en dirhams imprimé SANS centimes (HPS, AFMA) lu comme s'il en avait : composante divisée par 100, total juste | le contrôle d'unité du schéma l'attrape ; recalculer chaque composante depuis `valeur_source` |
| (lot 13, 24/12) « Capitaux propres de l'ensemble » du bilan CMT déjà NET des minoritaires négatifs | part du groupe = capital + primes + réserves + résultat part du groupe ; recouper par ensemble − minoritaires |
| (lot 14) Titres de placement oubliés : 209 dettes nettes sur 600 ne les retranchaient pas alors que le bilan les imprime | lire « Titres et valeurs de placement » dans l'actif CIRCULANT de chaque bilan, même quand le tableau des flux ne les compte pas ; une ligne vide se dit « vide », pas « non publiée » |
| (lot 14) Un seul montant imprimé sur la ligne : c'est parfois la colonne N−1 (CMT 2023, Managem 2017) | rendre la page, ou refaire le total de l'actif circulant |
| (lot 14) « Actifs financiers courants » : placements en TVP chez CMGP (note 29), disponibilités chez Risma, autre chose ailleurs | ouvrir la note avant de déduire |
| (lot 14) Dépôts et cautionnements de locataires rangés dans « Emprunts et dettes financières » (Balima) | la note dit « exclusivement des cautionnements » : ce n'est pas une dette financière ; ne garder que l'emprunt chiffré |
| (lot 14) Dérivés de couverture inscrits dans les dettes financières (Managem, Cosumar) | les retirer quand la pièce les chiffre, et porter à côté l'endettement publié par la société |
| (lot 14) Crédit-bail « compris » ou « en plus » ? Akdital : compris (note 4.5, total = ligne du bilan) ; SGTM, T2S : ligne à part | additionner la note et comparer au bilan avant d'ajouter quoi que ce soit |
| (lot 14) Comptes marocains : encours de crédit-bail et billets de trésorerie HORS des lignes « dettes de financement » et « trésorerie passif » (Jet Contractors : jusqu'à 307 MDH de crédit-bail et 104 MDH de billets, rangés dans « autres créanciers ») | chercher le tableau « Endettement net » du rapport de gestion consolidé (« En (DF − TN − TVP + CB + BT) ») et vérifier que notre dette nette retombe sur son total ; le tableau SOCIAL est souvent sur la page voisine |
| (lot 14) Rapport semestriel absent de l'AMMC (CMGP S1 2026) alors que le communiqué de résultats y est | ouvrir la liste des communiqués avant d'écrire « document introuvable » ; relever les seules lignes imprimées, avec la réserve « arrondi au million, communiqué » |
| (lot 15) Norme comptable de la société (IFRS, normes marocaines, plan bancaire, assurance, IFRS 17, PCGI 2025) et base (groupe ou société seule) | AVANT le relevé : lire l'onglet « À savoir » du titre sur MASI Screener (comparaison, jamais publié), confirmer la norme sur la pièce, l'inscrire dans `pipeline/normes_comptables.json` ; s'ils se contredisent, le dire à Abd Moutalib ; un changement de norme ou de base coupe la série : aucune évolution calculée (`tests/test_normes_comptables.py`) |
| (lot 15) « Conformément aux normes internationales » dans un rapport d'audit peut viser les normes d'AUDIT (Ennakl), pas les comptes | lire la note « référentiel comptable » ; une réserve légale égale à capital ÷ 10 n'est pas un nombre d'actions (Lesieur) |
| (lot 15) Réforme sectorielle qui change la MÉTHODE sans changer la norme (plan comptable du secteur immobilier 2025 : Addoha, Dar Saada restés en IFRS, chiffre d'affaires non comparable à 2024) | chercher « ancien mode », « changement de méthode », « retraité » chez TOUTES les sociétés du même métier ; inscrire la rupture au registre et le chiffre « ancien mode » en réserve |
| (24/12) Dette nette publiée absente du rapport annuel | la chercher dans les COMMUNIQUÉS TRIMESTRIELS (T2, T4) : c'est là que la plupart des émetteurs l'impriment (547 valeurs relevées) ; vérifier sur la même page si le chiffre est celui du groupe ou de la société seule, et si une colonne pro forma le double |
| (24/12) « Endettement » sans « net », « trésorerie nette », « excédent de trésorerie » | ce n'est pas une dette nette, sauf si l'émetteur définit le mot comme net de trésorerie (Managem, SMI : note « (*) … diminué de la trésorerie actif ») ; « excédent financier » se stocke en négatif avec une note |
| (24/12) Signe moins dans un graphique (Marsa Maroc S1 2022 : « -954 ») | peut n'être qu'une convention de dessin : trancher par le texte |
| (24/12) Montant du semestre égal à celui de la clôture précédente (Lesieur S1 2023 : -1 094) | erreur probable de l'émetteur : garder l'imprimé, poser une réserve |
| (24/12/2026) Total absent du bilan (part du groupe, primes émises, minoritaires) : tentation d'additionner les lignes | chercher le total au tableau de variation des capitaux propres, à l'état des soldes de gestion, au communiqué ; introuvable = cellule vide avec raison, **jamais une addition publiée** |
| (24/12/2026) « Part du groupe » du tableau de variation qui ne vaut pas la somme du bilan (BCP : fonds spéciaux de garantie compris) | publier le total imprimé, dire en note ce qu'il comprend ; la base des ratios est dite à part |

## 3. Contre-vérification (verificateur-finance)

Tirage stratifié par métrique et par période, graine écrite, au moins 12
cellules par titre, en priorité les statuts à risque
(`lu_dans_document_ulterieur_comparatif`, `calcule_depuis_composantes_publiees`,
`signe_a_verifier`, `consolide_presume`). Pour chaque cellule : lire la pièce
SANS regarder la valeur du fichier, puis comparer. Le rapport donne
l'effectif exact ; il ne conclut pas au-delà de l'échantillon.

Une erreur trouvée ⇒ chercher sa CAUSE, la corriger sur toutes les cellules
qu'elle touche, l'ajouter au tableau ci-dessus, puis second contrôle.

## 4. Jamais

- recopier une valeur tierce sans l'avoir lue dans la pièce ;
- désactiver la vérification TLS (le site de la Bourse se lit avec
  Playwright, pas avec `curl -k`) ;
- écrire dans le dépôt principal : l'agent travaille dans son arbre et pousse
  sa branche ;
- fusionner sa propre PR.
