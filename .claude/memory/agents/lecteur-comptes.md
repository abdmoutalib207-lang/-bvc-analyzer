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

## 03/12/2026 — lot 13 (MIC, AFM, MGL, DAR)

Ce qui a coûté :
- **Citations d'image écrites de mémoire** : pour H1-2019 de Dari j'avais composé une citation avec des colonnes « précédent » que je n'avais pas lues (une valeur reprise d'une autre ligne). Rattrapé avant l'écriture ; règle : une citation d'image ne contient que ce qui a été lu à l'écran, le reste se tait.
- **Regex de libellé trop large** : « Capital » matchait « …liées au capital » (capitaux propres de Maghrebail à 1 165 au lieu de 889). Le recoupement avec le total « capitaux propres et assimilés » l'a révélé. Règle : toute somme de postes se recoupe à un total imprimé ou à l'exercice suivant avant d'être gardée.
- **Unité mal passée en paramètre** (`cell(…, "DH")` pris pour la colonne) : dette de 1 051 MDH au lieu de 1,05. Règle : lire l'ordre des arguments, et regarder tout ordre de grandeur aberrant dans le tableau de synthèse.
- **Liste AMMC « États financiers » incomplète** : Dari n'y a ni S1 2020 ni S1 2025, mais la liste des communiqués de l'émetteur porte ces comptes. Règle : toujours ouvrir les deux listes avant d'écrire « aucun dépôt ».
- **Signe des minoritaires** différent d'un état à l'autre dans un même dépôt (AFMA) : le signe se fixe par ensemble − part du groupe.
- Motif réutilisé à tort : mon motif Maghrebail tombait sur celui des assureurs dans `_RAISONS` (ordre des motifs) ; je l'ai reformulé. Règle : lister toutes les raisons avec `raison_publique` avant de générer.
Lot suivant : vérifier les S1 2020 et S1 2022 de Maghrebail (flux), les originaux image de Dari 2020 et 2024, et les valeurs du tiers FY2022-2024 de Dari restées non tranchées. Leçon récurrente à proposer en test : recouper chaque somme de postes à un total imprimé.
