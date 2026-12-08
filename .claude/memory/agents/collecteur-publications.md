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
