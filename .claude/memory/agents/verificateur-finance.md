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

## 04/12/2026 — relecture lot 13 (MIC, AFM, MGL, DAR)

Tirage graine 3012, 40 cellules : 1 erreur de lecture (MGL H1-2026, colonne 31/12 prise
pour le semestre). Deux autres chiffres faux trouvés HORS tirage, par recalcul :
MIC H1-2024 (trésorerie actif = colonne 31/12/2023) et AFM FY2024 (flux
d'investissement sur une ligne décalée par l'émetteur). Le reste : décisions.

Ce qui a payé :
- Chercher les valeurs IDENTIQUES entre une période et la précédente (2 erreurs sur 2
  détectées ainsi) ; boucler la variation de trésorerie.
- Le PONT DU REPORT À NOUVEAU (RAN N+1 = RAN N + résultat − dividende) révèle le
  dividende réellement voté, à l'unité : il a cassé 7 dividendes MGL et 9 DAR.
- L'état C3 des établissements de crédit donne en colonne N le dividende VERSÉ pendant N.
- La liste des COMMUNIQUÉS porte avis d'AGO, CP post AGO et des « CP RFA » contenant des
  comptes consolidés AUDITÉS (Dari 2024).

Ce qui m'a coûté :
- Un comparateur par regex fusionnait les nombres adjacents ; comparer des chaînes
  formatées AVEC décimales, sinon relire à l'œil.
- Une date de division du nominal reprise du lecteur était fausse : dater sur deux
  bornes imprimées, jamais sur un seul BPA.

Règles : faire tourner les quatre contrôles (doublons inter-périodes, identité des
flux, pont du RAN, somme des postes face au total) AVANT le tirage ; relire les avis
d'AGO pour tout dividende vide ou « non proposé ».

<<<<<<< HEAD
## 08/12/2026 — relecture T3 lot C

Mesuré : tirage graine 3301, 71 cellules publiées, 71 conformes en valeur et en colonne. Hors tirage : 1 citation fausse (PPM, deux lignes mêlées), 3 incohérences d'émetteur non mises en réserve (ENK, BAL, ALU 2025), 1 test du dépôt en échec sur la branche.

Ce qui a payé :
- Les communiqués T2 homonymes : 9M = S1 + T3 a tranché ZLD/FNB (666 − 432 = 234), prouvé que la colonne trimestrielle de trésorerie d'ENK est une variation, et trouvé BAL (377 KMAD) et ENK (726 376 DT).
- Un séparateur ambigu (REB « -22.583 » en milliers) se tranche par le BILAN le plus proche et par la convention de l'en-tête du même document, pas par la vraisemblance.
- Un chiffre négatif ou inférieur au net d'une filiale intégrée est net par construction, même sans le mot (REB, ZLD 97 < FNB 106).

Ce qui m'a coûté :
- Une citation mêlant deux lignes ne se lisait pas à 110 dpi : zoomer les tableaux d'images à 200 dpi avant de valider une citation.
- Le test du lot A ramassait tirages/lot-C.json : je ne l'ai vu qu'en lançant les tests.

Règles : sur tout lot trimestriel, AVANT le tirage — (1) lancer les tests du dépôt sur la branche relue ; (2) 9M = S1 + T3 avec le communiqué du trimestre précédent ; (3) chercher les soldes identiques d'un trimestre à l'autre.
=======
## 08/12/2026 — relecture T3 lot A

Tirage graine 3101, 72 cellules : 72 conformes en valeur ET en colonne ; 15 cellules image relues : 15 conformes. Erreurs : 0 relevé, 4 décisions (8 cellules) — TGCC « produit d'exploitation » rangé en CA (4), MNG note citant le RFA à tort (1), BOA deux variations imprimées non recoupées sans note (2), LES comparatif T3 2025 différent de l'origine sans réserve (1).

Ce qui a payé :
- Recouper S1 (datasets/etats_financiers) + T3 = 9M : a cassé TGCC et expliqué AKD (périmètre rétroactif).
- Télécharger les communiqués T3 de l'année précédente (_26 → _25) : LES 1 227 contre 1 378 en comparatif.
- Recalculer les variations SANS paire de cellules, depuis les comparatifs en note : BOA échappait au test.
- Une lecture de graphique (CIH) recoupée avec le S1 publié vaut preuve.
- Un signe inattendu (IAM) se lit en comparant les autres lignes du même tableau.

Ce qui m'a coûté :
- Un fichier N-1 trouvé par son nom était le T3 2024 : vérifier l'année DANS la pièce.
- Une note citant un autre document doit être vérifiée dans ce document : elle était fausse (MNG).

Règles : (1) S1 + T3 = 9M contre etats_financiers ; (2) tout comparatif N-1 contre le communiqué d'origine ; (3) toute variation imprimée recalculée, même sans cellule de comparaison ; (4) règle unique endettement_net.
>>>>>>> origin/donnees/indicateurs-t3-2026-lot-a
