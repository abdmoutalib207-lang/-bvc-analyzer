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
