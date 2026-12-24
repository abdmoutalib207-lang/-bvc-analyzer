# Journal des décisions d'Abd Moutalib

> Une ligne par décision : la date, ses mots (ou leur résumé fidèle), ce qui en
> découle, la PR. À lire avant d'agir (`docs/METHODE_DE_TRAVAIL.md`, étape 1).
> Le récit détaillé des grandes décisions reste dans le journal de CLAUDE.md ;
> ici, rien ne se perd entre deux sessions.
>
> Ouvert le 20/12/2026. Les décisions antérieures sont dans CLAUDE.md
> (« Journal des décisions ») et `EN_COURS.md`.

| Date | Décision (ses mots) | Ce qui en découle | PR |
|---|---|---|---|
| 19/12/2026 | « fusionne la #424 puis la #425 » | quarantaine par titre et registre des changements de code en service | #424, #425 |
| 19/12/2026 | « A Sanlam » | S1 2026 affiché « Sanlam seul, avant fusion du 02/07 » ; PER et P/B « n.s. » motivés ; hors 12 mois, BPA et Score | #429 |
| 19/12/2026 | « oui LBG » | aucun compte de LBV attribué à LBG ; « n.s. » motivé (8 LBG pour 11 LBV) ; historique et comptes de LBV sous leur nom | #430 |
| 19/12/2026 | « oui Ennakl » | collecte des taux BCT réparée (rattrapage 10 jours), puis ratios en TND | #428, #431 |
| 19/12/2026 | « fusionne #426 puis #427 » | notes du terminal déplacées ; « Dernier trimestre » (T3 2026) sur la fiche | #426, #427 |
| 19/12/2026 | « option 2 » (règle g) | taux BCT du jour du cours, sinon le dernier publié ≤ 7 jours avant, jamais après, date affichée | #431 |
| 19/12/2026 | « fusionne #428, #429 puis #430 » | fusionnées dans cet ordre | — |
| 20/12/2026 | « fusionne la #431, oui pour les 5 points » | méthode consignée (`docs/METHODE_DE_TRAVAIL.md`, ce journal, renvoi dans les 13 agents, test, ligne dans CLAUDE.md) | — |
| 20/12/2026 | revue demandée : couverture des états financiers, rapprochement MS Screener, dette | lots à venir, MS Screener en comparaison seulement | — |
| 20/12/2026 | « fusionne la #432 » | méthode partagée fusionnée | #432 |
| 20/12/2026 | « Oui pour une seule dette nette partout, celle des ratios (crédit-bail et location compris, moins trésorerie et titres de placement), avec le chiffre de la société affiché à côté » | fiche « États financiers » : 105 périodes recalculées en réintégrant le crédit-bail et la location déjà relevés ; les 424 autres portent une réserve jusqu'à relecture de leur pièce ; `tools/dette_definition_unique.py` | PR à suivre |
| 20/12/2026 | « Oui pour l'ordre de la suite » : écarts MS Screener, puis 26 titres sans états financiers, puis pièces de dette manquantes | l'étape des écarts MS était déjà faite (255 sur 255 arbitrés, voir ERRORS famille 37) | — |
| 20/12/2026 | « adopter cette méthode de collecte et de contrôle pour les prochaines publications » | proposition envoyée (section de méthode, 4 agents, test sur les périodes à venir, tâche du matin) | — |
| 20/12/2026 | « fusionne #433 et #434 » | outil de revue et dette nette unique fusionnés, dans cet ordre | #433, #434 |
| 20/12/2026 | « oui pour la méthode et 6h37 » | section « À chaque nouvelle publication de comptes » de la méthode, renvoi dans 4 agents, `tests/test_publications_a_venir.py` ; chaque fusion reste soumise à son accord écrit. Tâche de 06h37 : non créée, deux tâches existantes font déjà ce travail (collecte 07h13, lecture du soir 20h17) — question posée | #436 |
| 20/12/2026 | « option 1 » (tâches programmées) | garder les deux tâches existantes, mettre leurs consignes à la méthode et à `gh api`, avancer la collecte de 07h13 à 06h37, jamais de fusion ; la modification des tâches attend une demande directe dans la session qui les modifie | — |
| 20/12/2026 | « fusionne #435 et #436 » | Colorado et la méthode fusionnés, dans cet ordre | #435, #436 |
| 20/12/2026 | « 1 citer seulement » (crédit-bail en comptes sociaux) | redevances restant à payer de l'état B10 citées à côté de la dette nette, jamais ajoutées ; Colorado passe en « conforme » | PR à suivre |
| 20/12/2026 | « 2 Retail Holding » (LBG) | relever les comptes de Retail Holding pour LBG ; ceux de Label'Vie restent à part sous leur nom | PR à suivre |
| 20/12/2026 | « 3 oui » (LPH, NRJ) | « pas encore de comptes publiés » tant qu'aucune clôture postérieure à leur cotation n'est relevée (règle tirée des données, `tools/revue_fondamentaux.py`) | PR à suivre |
| 20/12/2026 | « Ce qui est judicieux » (PR 1, après les deux audits) | un RSI par usage, chacun daté : RSI du jour daté sur la jauge, la ligne du graphique, la colonne du classement et l'export (`RSI_JOUR`, `DATE_RSI`) ; le détail du score dit « RSI de la semaine close (JJ/MM), utilisé par le score » ; export avec `SEMAINE_SCORE_BVC`. Score inchangé (R8). « Semaine close ou jour » reste à trancher | PR à suivre |
| 20/12/2026 | « fusionne la #440, la #441 puis la #439, 1 fréquences, 2 les 10 à surveiller, 3 oui, 4 oui » | briefing publié en six parties (synthèse, activité, valeurs suivies, scénarios, macro, niveaux) plus « Lecture de la séance » sans mot d'action ; scénarios MASI en fréquences observées (effectif, période), jamais de probabilité subjective ; valeurs suivies = la liste « à surveiller » du jour ; pas de section portefeuille ; marché de blocs « non disponible » tant que la source ne le sépare pas | PR 1 (moteur) ; PR 2 terminal, PR 3 fréquences à suivre |
| 22/12/2026 | « Oui, continue les états financiers puis ajoute l'ACAPS » | bloc « Le secteur de l'assurance » sur les fiches Assurance, depuis data.gov.ma (licence ODbL) ; le site acaps.ma interdit la recopie : simple lien | PR à suivre |
| 22/12/2026 | « Oui, transmets » (méthode économe pour les états financiers) | extraction en texte et rapprochement avec la source tierce d'abord ; image ouverte seulement si l'écart dépasse 2 % ou si le PDF est scanné ; 3 ou 4 chiffres clés vérifiés à la main par société ; le document officiel reste la seule source publiée | prochaines sociétés |
| 22/12/2026 | « Je te demande de faire toujours une contre-lecture avant de fusionner les PR d'états financiers » | règle permanente : tirage au hasard (graine écrite), valeur masquée, lecture dans la pièce ; toute erreur trouvée fait chercher sa cause sur tous les titres du lot avant la fusion | #448 à #452 : 100 valeurs sur 100 identiques, 58 pages citées corrigées ; `datasets/etats_financiers/tirages/lot-pr448-452.json` |
| 23/12/2026 | « Oui, je valide les six exceptions » | exceptions de test des états financiers validées : raccord de trésorerie (Fenie Brossette S1 2026, Stokvis S1 2022), arrondi des pièces en millions (Aluminium du Maroc), minimum de valeurs (DTT, REB, LBG), minimum de variations (STK, DTT, MDP, REB, STR, LBG), chiffre d'affaires vide motivé (Rebab ; semestres consolidés de Balima) | déjà en ligne (#448 à #452) |
| 23/12/2026 | « Inscris les jours fériés 2027 au registre » | `CALENDRIER_BOURSE` dans `bvc_config.py`, sur l'avis AV-2026-151 ; fêtes religieuses marquées mobiles : elles disent quelle séance attendre, jamais quoi effacer | PR à suivre |
| 24/12/2026 | « tous les titres arrivent à la hauteur de Delta Holding » | priorité 2020 → S1 2026, titre par titre ; case vide admise seulement si non publiée, sans objet ou avant cotation ; P/B sur le dernier bilan relevé ; suivi dans `docs/SUIVI_FIABILISATION.md` (`tools/suivi_fiabilisation.py --ecrire`), nombre de titres conformes dit à chaque lot | PR à suivre |
| 24/12/2026 | « Quand j'ai tranché c'est pas pour inventer des chiffres les dettes doivent être relevées d'un document officiel » | chaque montant d'une dette nette (dettes, crédit-bail, trésorerie, titres de placement) est lu dans une pièce officielle, avec sa page ; rien d'estimé ; absent de la pièce = dit et laissé vide ; seule la soustraction est à nous, et la dette nette publiée par la société s'affiche à côté | PR à suivre (lot 14) |
| 24/12/2026 | « Masi Screener sera comme une référence, là où il faut consulter quelles normes adopter pour chaque société » (onglet « À savoir ») | `pipeline/normes_comptables.json` : une norme par société et par exercice, confirmée sur la pièce ; affichée sous le tableau des états financiers ; aucune évolution calculée entre deux normes ou deux périmètres (12 sociétés, dont Addoha et Dar Saada pour la réforme immobilière de 2025). Seule contradiction : Dar Saada 2016 (à trancher) | PR à suivre |
