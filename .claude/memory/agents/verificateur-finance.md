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

## 08/12/2026 — relecture T3 lot B (25 titres, indicateurs du 3e trimestre 2026)
Tirage graine 3201, 75 cellules (3 par titre, hors tirage lot-B.json) : 75/75 conformes au relevé ; toutes les cellules relues (270 conversions MDH justes). Rien de faux n'a été LU ; tout ce qui comptait est venu des dépôts VOISINS : SAF (comparatifs 2025 = base combinée 6 532 / 2 085 contre 4 859 / 1 429 publiés par Sanlam Maroc au T3 2025 ; idem placements et provisions fin 2025 ; fusion rétroactive au 01/01/2026 non dite) ; HAL (T3 2025 réimprimé 1 494 contre 1 477 au dépôt d'origine) ; NEJ et JET (9M ≠ S1 + T3) ; ATL, MUT, RDS (montants N-1 non imprimés au T3 2026 mais imprimés au T3 2025). Convention de dette nette tranchée sur pièce : SBM écrit « endettement financier net 27 » au T2 et « excédent financier net 201 » au T3 (même agrégat) ; la « trésorerie nette » d'Auto Nejma ignore l'emprunt obligataire. Ce qui m'a coûté : un répertoire « neuf » contenait déjà les PDF d'une autre relecture → toujours `ls` avant, et un nom de répertoire propre au lot. Règles : (1) télécharger le T3 N-1 et le T2 N de chaque émetteur : comparer chaque _n1 à l'origine et boucler 9M = S1 + T3 ; (2) une variation imprimée dans les bornes d'arrondi (x±0,5)/(y∓0,5) n'est pas une erreur ; (3) avant d'accepter un vide « non imprimé », chercher le montant dans le dépôt de l'exercice précédent ; (4) une dénomination nouvelle (fusion) = vérifier la base des comparatifs.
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

## 17/12/2026 — contre-vérification de l'étude « 8 introductions en bourse »
Mesuré : 8 titres, tous les champs de performance (j1…j20, j1_j20, masi_j20, haut20, acheteur20, masi_acheteur20, cours/perf/masi au 16/12) recalculés depuis candles + masi_history : 0 écart. Six notes d'opération : prix, nombres d'actions et règle de collatéral (100/100/80 % maximum) conformes, sauf Cash Plus.
Ce qui a payé : lire le TABLEAU DES TRANCHES, pas seulement le montant d'en-tête. Cash Plus : cession 1 800 000 actions = 350 MDH (250 000 salariés à 160 DH), l'étude avait 360 (= 1,8 M × 200). SGTM : en-tête 5 040 MDH « maximal » mais tranches à 340/380/420 = 4 820,2 MDH ; les particuliers (type II) ont payé 380, pas 420.
Règle : pour toute IPO, montant = Σ(actions × prix) PAR TYPE D'ORDRE ; noter le prix payé par chaque catégorie avant de calculer un « gain du souscripteur ». Le prix de référence de cotation se recoupe par J1 ÷ (1 + plafond).
Phrases : relire chaque adjectif quantifié contre le tableau (« pas d'avantage net » contredit 4/7 et +5,8 pts d'écart moyen ; « 1,5 à 3 % » contre 1,56–3,19).

## 18/12/2026 — contre-vérification « Introductions » (partie 2 + carte Watec)
Mesuré : 7 notes d'opération (T2S comprise) relues pour les prix, les tranches, les calendriers, la restitution et le collatéral ; tout est conforme, sauf la cession de Laprophan, notée 800,2 au lieu de 800,1 MDH (le total publié par la Bourse est 2 200 116 100). Presse : Le Desk, Finances News, Boursenews et H24info sont lisibles en curl ; Médias24 renvoie 403 (Cloudflare) ; Bing et DuckDuckGo sont inutilisables. Les recherches internes passent par `ledesk.ma/?s=`, `h24info.ma/?s=`, `challenge.ma/?s=`, `fnh.ma/recherche?q=` et `boursenews.ma/recherche?search=`.
Ce qui a payé : chercher le compte rendu détaillé de la Bourse (taux par TRANCHE). Les taux « moyens » (2,29 %, 3,19 %) cachent des taux de 31,62 % à 63,19 % en tranche II. Un « nombre de particuliers » cité par la presse peut désigner trois choses : les personnes physiques de toutes les tranches, les souscripteurs de la tranche II, ou ceux qui ont été servis en entier (Laprophan, 41 928). Toujours dire laquelle.
Piège : « 17 actions reçues » (T2S) correspond en fait à « ordres de 17 actions ou moins servis en entier, 16 en moyenne ». Une quantité « reçue par chacun » se vérifie par N × q ≤ taille de la tranche.
Règle : relire chaque phrase de synthèse contre les tableaux de la même page (« la seule sous son prix » était faux : T2S est aussi sous son prix au 17/12).

## 18/12/2026 (seconde mission) — cartes « causes » du dossier MASI
Mesuré : 178 mois de la série mensuelle, 7 phases, 8 chandelles, 33 articles tentés (28 lus, 5 en 403). Tous les calculs justes ; les erreurs étaient dans le texte : « le MASI repasse 20 000 le 03/11/2025 » (clôture 19 710), « +38 % de bénéfices » sans pièce (CFG donne +7,4 %), « investisseurs étrangers » au lieu de « demande étrangère adressée au Maroc » (exportations), −12 % attribués à la guerre dont −3 % antérieurs, 6 attributions de presse sur 9 absentes de l'article lié.
Règle : une carte « cause » se vérifie en trois temps — (1) le chiffre recalculé, (2) la fenêtre de dates découpée avant/après l'événement, (3) la cause présente dans l'article lié.
Récidive (3e fois) : phrases de synthèse qui contredisent les tableaux de la même page. Proposition de test : chaque nombre de l'en-tête et de l'essentiel doit se retrouver dans une cellule de tableau ou un calcul déclaré.
