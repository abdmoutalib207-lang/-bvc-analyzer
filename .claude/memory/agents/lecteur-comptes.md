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
