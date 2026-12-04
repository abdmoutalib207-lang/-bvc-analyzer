# Mémoire de l'agent `verificateur-finance`

Lue en entier au DÉBUT de chaque mission ; complétée à la FIN de chaque mission
(voir la section « Apprendre de son travail » de `.claude/agents/verificateur-finance.md`).
Une entrée = une date, ce qui a coûté, la règle pour la prochaine fois.
Aucun chiffre non mesuré, aucune donnée personnelle.

## 02/12/2026 — ce que les relectures des lots 9 à 11 ont rapporté

Les tirages au hasard (40 cellules par lot) n'ont trouvé AUCUNE erreur de
lecture. Tout ce qui comptait est venu des **points désignés** et des
recalculs : dettes nettes (crédit-bail chiffré dans une note non ouverte),
totaux qui ne bouclent pas, cellules déclarées vides à tort, motifs inexacts.
→ Règle : consacrer l'essentiel du temps aux vides motivés, aux réserves et aux
recalculs, pas seulement à l'échantillon. Relire la liste AMMC de l'émetteur
pour chaque « aucun dépôt ».

## 03/12/2026 — relecture lot 12 (DSW, AGM, ENK, SLM)

Mesuré : tirage graine 3112, 40 cellules (10 par titre), 39 conformes, 1 erreur
(ENK FY2024 dividende 880 au lieu de 0,880 TND). Le tirage du lecteur (graine 12)
n'est écrit nulle part dans le dépôt : exclusion approximative (deux variantes
d'algorithme écartées). Hors échantillon : 4 erreurs de relevé (une seule cause)
et 17 erreurs de décision, presque toutes dans des cellules VIDES d'ENK.

- Les motifs « le tableau ne boucle pas » (ENK flux d'investissement FY2019,
  FY2020, FY2021, S1 2021) étaient faux : la boucle refaite à la main
  (exploitation + investissement + financement + change = clôture − ouverture)
  tombe juste au dinar sur les quatre.
  → Règle : tout motif « ne boucle pas » se refait à la main avant d'être accepté.
- « Non imprimé » / « libellé introuvable » (ENK nombre d'actions, capitaux
  propres S1 2021 sous « TOTAL CAPITAUX CONSOLIDES », dette nette 2023 imprimée
  décalée ; SLM 3 124 119 actions au RFA 2020) tombaient sur un grep du document
  entier. → Règle : `pdftotext` du document ENTIER + variantes de libellé avant
  d'accepter « non imprimé ».
- Dinar à trois décimales : « 0.650 » enregistré 650, et accepté par `_nombre`
  du test (motif de milliers). → Règle : tout montant par action se recoupe par
  DPA × nombre d'actions = total imprimé dans la même résolution.
- Comparatif pro forma retenu alors que l'origine est au registre (ENK 2024,
  résultat d'exploitation 67,90 contre 66,20 au RFA 2024) avec une note disant
  « identique ». → Règle : pour un exercice lu en comparatif, comparer CHAQUE
  ligne au dépôt d'origine quand il est au registre.
- Dividende exceptionnel oublié (DSW 2021 : 40 + 30). → Règle : recouper chaque
  DPA avec « dividendes versés » de l'exercice suivant ÷ nombre d'actions.
- La déduction fragile (Agma RFA 2020, colonnes du tableau des flux inversées)
  s'établit sur six lignes indépendantes (dividendes versés, résultat, dotations,
  impôts différés, coût de l'endettement, trésorerie du bilan) et sur le RFA 2021
  p.49 : ne pas s'arrêter à la chaîne de trésorerie.
- Un tiers en désaccord systématique se teste : MASI Screener = états IFRS
  consolidés d'Ennakl (établi sur 12 cellules des RFA 2020, 2022, 2023).
- Détour : `pdftotext` sur 13 PDF en une commande a dépassé 120 s → boucler
  fichier par fichier, en arrière-plan si besoin.

Leçons revenues deux fois, à faire passer en test ou en règle : (1) cellules
vides à motif faux (lots 10, 11, 12) ; (2) comparatif retraité retenu à la place
de l'origine (skill depuis les lots 10-11, ENK au lot 12).
