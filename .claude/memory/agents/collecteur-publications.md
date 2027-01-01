# Mémoire de l'agent `collecteur-publications`

Lue en entier au DÉBUT de chaque mission ; complétée à la FIN de chaque mission
(voir la section « Apprendre de son travail » de `.claude/agents/collecteur-publications.md`).
Une entrée = une date, ce qui a coûté, la règle pour la prochaine fois.
Aucun chiffre non mesuré, aucune donnée personnelle.

## 02/12/2026

- Le 27/11, l'avis AV-2026-147 (Label'Vie → Label Vie Groupe, suspension du
  04/12) a été relevé correctement, mais le rapport n'a été lu par la session
  principale que le 30/11. → Règle : un fait qui appelle une décision avant une
  date proche se met en TÊTE du rapport, avec la date limite.
- Le ticker de la nouvelle valeur s'établit sur l'avis ET le prospectus
  (LBG, avis p.2, prospectus p.17), jamais d'après ce qu'on suppose.

## 08/12/2026

- Mission : six titres sans T3-2026 rattaché. SAF : publié mais non rattaché —
  « SanlamAllianz Maroc » (20/11, CP_SANLAMALLIANZ_MAROC_T3_26.PDF) absent de
  `ALIAS_AMMC` après la fusion Sanlam/Allianz. Alias ajouté. → Règle : un
  changement de dénomination (fusion, rebaptême) se vérifie sur la liste AMMC
  dès l'avis ; comparer les noms d'émetteurs non résolus aux tickers cotés.
- Les listes AMMC se filtrent par émetteur (`field_emetteur_target_id_verf`,
  ids lus dans le `<select>`) : 1 requête par émetteur au lieu de balayer.
- AGM, MIC, COL, DTT, INV : aucun T1/T2/T3 en 2025-2026, seulement annuel et S1
  (communiqués et états financiers AMMC). Conclusion de pratique, pas de texte
  réglementaire cité : ne pas écrire « non soumis » sans la pièce.
- Le site Bourse (outil `publications`) n'expose que les derniers dépôts de
  l'accueil : il ne peut pas infirmer un « non publié » sur plusieurs mois.
- node_modules de test sans @babel/standalone : test_terminal_compile échoue
  pour l'environnement ; vérifier `ls node_modules/@babel/standalone` avant.

## 23/12/2026

- L'avis AV-2026-153 (introduction de Watec, première cotation le 24/12) datait
  du 08/12 et n'était dans aucun registre : relevé la veille seulement. L'accueil
  du site ne montre que quatre publications d'émetteurs, jamais les avis de la
  Bourse. → Règle : chaque matin, demander directement les avis SUIVANT le
  dernier numéro connu
  (`https://www.casablanca-bourse.com/sites/default/files/avis/AAAA-MM/av-AAAA-NNN_fr.pdf`,
  avec `tools/telecharger_bulletin_cote.js`) jusqu'au premier 404. Dernier lu : 154.
- Une introduction se prépare AVANT sa première séance : `univers_au` ajoute le
  titre à sa date, et `tools/repetition_evenement.py` dit si la garde passerait.
  Le 23/12, cinq tests auraient refusé la publication du 24.
- `CALENDRIER_BOURSE` (bvc_config) porte les jours fériés 2027 de l'avis
  AV-2026-151. Les fêtes religieuses y sont « mobiles à un jour près » : dans les
  trois jours ouvrés qui précèdent (10-11/03, 17-18/05, 16/08/2027), chercher la
  date officielle et, si elle a bougé, proposer la correction par PR. Chaque
  décembre, chercher l'avis « Publication jours fériés » de l'année suivante.

## 24/12/2026

- Avis de la Bourse : dernier lu 154 ; 155, 156 et 157 répondent 404 (pas encore
  publiés). Reprendre à 155.
- « Avis d'augmentation du capital » de Bank of Africa (AMMC, 18/12) : la même
  attribution gratuite 1 pour 43 que l'avis AV-2026-136, déjà au registre. → Règle :
  comparer le nombre d'actions nouvelles au registre avant de proposer une ligne.
- Cartier Saada, avis modificatif de l'AGM du 09/01/2027 : réduction de capital
  (37 pour 72) et changement d'exercice social (1er février – 31 janvier). Ce sont
  des PROJETS de résolution : rien au registre avant le communiqué post-AGM.

## 25/12/2026

- Avis de la Bourse : dernier lu 155 (résultats de l'introduction de Watec :
  255,00 MAD, 3 069 402 actions attribuées, conformes au registre) ; 156 et 157
  répondent 404. Reprendre à 156.
- Le volume global affiché par la Bourse pour le 24/12 (1 529 257 304,49 DH)
  contient l'introduction de Watec (782 697 510 DH) ; le marché central seul
  vaut 638 733 553,69 DH. → Règle : ne jamais comparer le volume d'un jour
  d'introduction à celui d'une séance ordinaire sans séparer les marchés.

## 28/12/2026

- Site de la Bourse intermittent depuis ce conteneur (502 sur l'accueil, puis une
  lecture réussie, puis 502) : c'est la chaîne de certificats du site refusée par
  notre relais, pas une panne (ERRORS, famille 47). Le contrôle du soir télécharge
  les bulletins depuis la machine GitHub, qui les lit sans défaut.
- AMMC depuis le 24/12 : Managem (mise à jour du dossier de billets de trésorerie)
  et Cosumar (cession de sa participation dans une coentreprise) ; aucun fait à
  porter aux registres.
- Avis de la Bourse : 156, 157 et 158 répondent 404. Reprendre à 156.
- Quand l'accueil répond 502, les fichiers PDF (`/sites/default/files/avis/…`,
  `/bulletins/…`) se lisent quand même avec `page.request.get` de Playwright, TLS
  vérifié. → Règle : essayer le fichier directement avant de dire le site injoignable.

## 29/12/2026

- Avis de la Bourse : 156, 157 et 158 répondent 404. Reprendre à 156.
- AMMC : aucune publication nouvelle depuis le 25/12 (315 entrées, liste identique
  à celle de la veille) ; aucun compte annuel ou semestriel à lire.
- `tools/telecharger_bulletin_cote.js` échoue si l'accueil répond 502, alors que le
  PDF du bulletin se lit directement (deuxième matin de suite). → Règle : passer à
  la lecture directe du fichier sans attendre ; l'outil devrait le faire seul.

## 30/12/2026

- Avis de la Bourse : 156 à 159 répondent 404 (adresse exacte :
  `/sites/default/files/avis/2026-12/av-2026-<n>_fr.pdf` ; toute autre forme répond 404 même
  pour un avis existant). → Règle : lire d'abord 155 comme témoin. Reprendre à 156.
- `tools/telecharger_bulletin_cote.js` : troisième matin d'échec sur l'accueil en 502, bulletin
  lu directement du premier coup. Proposition à transformer en correctif de l'outil.
- AMMC : un seul document nouveau, l'avis d'AGO d'Eqdom (29/01/2027), uniquement des mandats
  d'administrateurs : ni dividende ni opération sur titres, rien aux registres.

## 31/12/2026

- Avis de la Bourse : 156, 157 et 158 répondent 404. Reprendre à 156.
- Watec, communiqué des résultats de l'introduction (30/12) : 255 DH, 3 069 402 actions dont
  1 132 040 nouvelles, 782 697 510 DH. Conforme au registre, rien à ajouter.
- L'outil de téléchargement répond encore 502 depuis ce conteneur ; les fichiers se lisent en Python avec le
  certificat intermédiaire fourni (`pipeline.bourse_officielle.INTERMEDIAIRE`), TLS vérifié. → Règle : lire ainsi
  du premier coup, sans attendre les trois essais de l'outil (une minute chacun).
- Une PR de bulletin encore ouverte la veille : ajouter la séance suivante sur sa branche plutôt qu'en ouvrir une
  seconde, les deux écrivant au même endroit du fichier.
- AMMC du 30/12 : Marsa Maroc finalise l'achat de la SNTL (100 %) et de la SOSIPO (environ 88,7 %), prix non donné ;
  Label'Vie Groupe, taux révisés de l'emprunt de décembre 2024. Aucun fait à porter aux registres. Le périmètre de
  Marsa Maroc change après le S1 2026 : à dire dans la prochaine lecture de ses comptes.

## 01/01/2027 — férié, rien à lire hors le bulletin du 31/12
- Bulletin du 31/12 (n° 244) relevé, additions bouclées : marché central 1 214,75 MDH, transferts 0,91 MDH, aucun bloc.
- `tools/bourse_casablanca.js publications` répond de nouveau. Aucun avis au-delà du n° 2026-155 (156 à 164 et 2027-001 : 404).
- File des comptes vide. Cartier Saada (31/12) est relevé depuis la PR #532.
