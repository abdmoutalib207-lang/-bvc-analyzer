# États financiers publiés — historique par titre (lot 1 : ATW, IAM, ADI, LHM, MNG)

Un fichier par titre, `<TICKER>.json`. Chaque valeur est **relue dans un document officiel** (AMMC) :
document, page, ligne citée. ms-screener ne sert que de **repère** (quel document, quelle page) et de
**contrôle** ; aucune de ses valeurs n'est recopiée sans avoir été retrouvée sur une ligne du PDF.

## Méthode (et sa limite)

1. Les PDF sont téléchargés depuis les listes « États financiers » de l'AMMC par émetteur
   (`/fr/liste-etats-financiers-emetteurs?field_emetteur_target_id_verf=<id>`), sha256 calculé.
2. Pour chaque cellule, le texte des pages (`pdftotext -layout`) est parcouru : on retient la ligne dont
   le **libellé** correspond ET qui porte le nombre attendu (échelle KMAD / MMAD / MAD détectée à la ligne).
   Le document de la période est essayé d'abord, puis celui de la période suivante (colonne comparative).
3. **Limite assumée** : la recherche part de la valeur de ms-screener. Un chiffre de ms-screener qui
   n'est PAS sur une ligne du PDF ressort `non_verifie` (valeur `null`, la valeur ms est gardée dans
   `controle_ms.ms_valeur`), il n'est jamais écrit comme fait. Les erreurs de ms-screener qui restent
   sur une ligne de la pièce ne peuvent donc pas être détectées par cette méthode, sauf pour l'EBE
   (voir ci-dessous) : elles sont à rechercher dans un lot ultérieur par lecture indépendante.
4. Les retraitements ne sont détectés que lorsque la valeur de ms-screener (souvent lue dans la colonne
   comparative du rapport suivant) diffère de celle du document d'origine. Pas de détection systématique.
5. EBE des non-financières : lu sur la ligne **EBITDA / Excédent brut d'exploitation imprimée** par
   l'émetteur, dans la même colonne que le chiffre d'affaires déjà vérifié sur la même table ; ms-screener
   fournit un EBE parfois *dérivé* (écarts consignés avec `controle_ms.resultat = "ecart"`).
6. Dette nette : jamais lue telle quelle sauf si publiée ; sinon calculée comme somme signée de
   **composantes publiées** (chacune avec document/page/citation), formule dans `formule`.

## Schéma

```
{ "schema": "etats_financiers/1", "ticker", "nom", "emetteur_ammc_id", "unite": "MDH",
  "perimetre_principal": "consolide", "archetype": "bank|standard_nonfin|real_estate|…",
  "documents": { "<fichier>": { "fichier", "url", "page_emetteur_ammc", "sha256", "octets", "pages",
                                "type": "FY|H1", "annee_nom_fichier" } },
  "periodes": { "FY2016"…"FY2025", "H1-2019"…"H1-2026": {
      "type": "annuel|semestriel", "cloture": "AAAA-MM-JJ",
      "donnees": { "<metrique>": <cellule> } } },
  "couverture": { "remplies", "attendues", "ecarts" } }
```

Champs supplémentaires (hors des 12 métriques) : `resultat_exploitation_courant` (ligne « Résultat d'exploitation courant », avant éléments non courants ; `resultat_exploitation` est la ligne « Résultat d'exploitation » / « Résultat des activités opérationnelles » APRÈS non courant), `ebitda_ajuste` (indicateur de gestion non audité publié au rapport de gestion — EBITDA parfois « ajusté » d'IAM, EBE de gestion d'ADI et de Managem « * » ; `ebe` ne contient que l'EBE des états de synthèse, donc `null` pour ces titres), `dette_nette_publiee` (endettement net tel que l'émetteur l'écrit, quand il le publie ; `dette_nette` reste le calcul du projet sur composantes citées, avec `composantes_incluses` / `composantes_exclues`).

Métriques : `chiffre_affaires` (PNB pour une banque), `ebe` (RBE pour une banque), `resultat_exploitation`,
`resultat_net_ensemble`, `resultat_net_part_groupe`, `interets_minoritaires`, `capitaux_propres_part_groupe`,
`dette_nette` (sans objet pour une banque), `flux_exploitation`, `flux_investissement`, `nombre_actions`,
`dividende_par_action_propose`.

Cellule renseignée : `valeur_mdh` (MDH, signe selon la « Convention de signe » ci-dessous ; les montants par action ou en nombre de
titres gardent leur unité propre), `unite_source` (unité RÉELLE de la pièce, déduite du rapport jeton imprimé / valeur : KMAD, MMAD ou MDH, DH, milliards MAD, `actions`, `DH par action`), `valeur_source`
(jeton imprimé), `document` (clé de `documents`), `page` (page du PDF, 1 = première), `citation` (ligne),
`entete_colonnes` (ligne d'en-tête de dates la plus proche, pour justifier la colonne), `perimetre`
(`consolide`, `social`, `consolide_presume` = non écrit en toutes lettres sur la page), `referentiel`
(IFRS / CNC… ; `referentiel_source` dit s'il vient de ms-screener faute de mention sur la page), `statut` :
`publie` (document de la période), `lu_dans_document_ulterieur_comparatif` (pièce d'origine non retrouvée :
valeur lue dans la colonne comparative d'un rapport suivant — c'est potentiellement une valeur retraitée),
`calcule_depuis_composantes_publiees`. `signe_a_verifier` signale une valeur négative chez ms-screener
dont la ligne ne porte aucun signe. `controle_ms` : `concordant` | `ecart` (avec `ms_valeur`, `arbitrage`)
| `non_verifie` | `absent_ms` | `ms_indique_non_publie`.

Cellule vide : `valeur_mdh: null` + `raison_null` — jamais une estimation. Les raisons « non relevé dans ce
lot » signifient **non lu**, pas **non publié** ; seul « non publié » (constat de ms-screener, non reconfirmé
dans la pièce) et « sans objet » ont un autre sens.

Test : `tests/test_etats_financiers_schema.py` (toute valeur non nulle a document + page + citation).

## Convention de signe

Une seule règle : `valeur_mdh` suit la convention de ms-screener, pas l'impression de la pièce. Les **intérêts
minoritaires** sont stockés positifs (part des minoritaires), alors que le CPC les imprime en déduction : ATW H1-2023,
`-744 852` imprimé, `+744,852` stocké. Les flux d'investissement sont négatifs quand ils sont des emplois, même si une
pièce les imprime en positif (LHM FY2016, rapproché de la variation de trésorerie, signalé par `signe_a_verifier`).
`citation` montre toujours la ligne telle qu'imprimée.

## Indicateurs non comparables

`ebitda_ajuste` regroupe des **indicateurs de gestion non audités, de définitions différentes selon l'émetteur**
(« EBITDA ajusté » d'IAM, « EBE » de Managem et d'ADI) : ils ne sont **pas comparables entre sociétés** et ne
remplacent pas un EBE des états de synthèse. De même, la `dette_nette` calculée par le projet ne s'affiche **jamais
seule** quand l'émetteur publie sa dette nette (`dette_nette_publiee`) : écarts mesurés IAM +0,2 % (31/12/2018),
MNG +7 % (31/12/2019), ADI +38 % (30/06/2026).

## Réserves connues de ce lot

* IAM : l'EBITDA est celui du tableau « Résultats consolidés [ajustés] du Groupe » du rapport de gestion (indicateur de
  gestion). Les écarts avec l'EBE de ms-screener (dérivé) sont consignés dans `ebitda_ajuste.controle_ms`.
* ADI et Managem : l'EBE publié est un indicateur de gestion (rapport de gestion / d'activité), logé dans `ebitda_ajuste`.
  LHM : aucun EBE ni EBITDA lu.
* ATW : total « part du groupe » des capitaux propres (somme de lignes du bilan) et dividende proposé non lus pour
  plusieurs exercices ; semestres 2023 et 2025 : PDF d'origine sans couche texte (images), valeurs lues dans la colonne
  comparative du semestre suivant.
* Dette nette : les valeurs `dette_nette` sont des calculs du projet (définition propre) ; elles diffèrent de la dette
  nette publiée (IAM FY2024 22 463 contre 22 436 publiée ; ADI H1-2026 1 628 contre 1 179 ; MNG FY2019 4 455 contre 4 164).
* Managem : `nombre_actions` FY2025 (11 864 676) est AVANT la division par 10 du 27/07/2026 (118 646 760 actions
  aujourd'hui) — R11 : ne pas rapporter à un cours postérieur sans ajuster ; les montants en MDH ne changent pas.
* LHM FY2025 : 23 431 240 actions émises (23 319 589 hors autodétention). LHM H1-2026 : aucun dépôt dans la liste AMMC.
* `lu_dans_document_ulterieur_comparatif` : pièce d'origine non exploitée par la recherche automatique (fichier image,
  nom inattendu ou libellé différent) ; potentiellement valeur retraitée, à relire pièce en main.

## Lot 7 — assurances (WAF, SAF, ATL)

Archétype `insurance` (comme `bank`, seul le générateur en tient compte : libellé de la ligne de chiffre d'affaires et
raisons « sans objet »). `chiffre_affaires` = **primes émises** (WAF, SAF jusqu'à 2024 ; ATL : primes émises brutes Vie + Non-Vie,
ou « Primes émises » de l'état de soldes de gestion en 2016-2018) ou, en IFRS 17, le chiffre d'affaires que l'émetteur publie :
WAF 2025 / S1 2026 = « Produits des activités d'assurance » (aucun total de primes au compte de résultat consolidé ; 15 226 MDH de primes
émises au rapport de gestion 2025), SAF 2025 / S1 2025 / S1 2026 = « Chiffre d'affaires » du total de l'information sectorielle
(le produit des activités d'assurance est en note de cellule). **Rupture de série à l'IFRS 17** (WAF : 2025 ; SAF : 2025) : le
dépôt d'origine 2024 / S1 2024 est conservé, sa version « retraitée » est en réserve. `ebe`, `dette_nette` et indicateurs : sans objet.
`resultat_exploitation` = « Résultat opérationnel » (IFRS) ; **ATL (normes marocaines)** n'a aucune ligne équivalente : cellule vide motivée.
Intérêts minoritaires : ligne imprimée quand elle boucle (SAF 2016-18, ATL 2016-18), sinon ensemble − part du groupe (calcul cité).

* WAF : comptes consolidés publiés pour la première fois au 31/12/2021 (RFA 2021 p.16) : FY2016-2019 et S1 2019-2020 vides
  (« comptes consolidés non publiés ») ; FY2020 et S1 2021 = colonnes comparatives ; S1 2025 = comparatifs du S1 2026 (le dépôt d'origine est une
  présentation sans états de synthèse). Nombre d'actions non imprimé (3 500 000 selon ms-screener, non retenu).
  FY2025 : la ligne des flux d'investissement porte le libellé « activités opérationnelles » (coquille, identifiée par sa position).
* SAF : Saham Assurance puis Sanlam Maroc ; la fusion-absorption d'Allianz Maroc est actée le 02/07/2026, **après** la clôture du S1 2026
  (« indicateurs … avant la fusion », S1 2026 p.1-2) : aucune période relevée ne contient Allianz, rien n'est raccordé. Le nombre d'actions
  (4 116 874) est d'avant la fusion.
* ATL : le tableau des flux 2025 du RFA est décalé (valeurs et libellés non alignés) : flux 2025 lus dans la colonne comparative du S1 2026.
  Dépôts consolidés 2016-2018 en image : lus sur le rendu.
* Contre-vérification : graine 20261124 + somme des codes des lettres du ticker, 14 cellules non nulles tirées par titre, relues sur le rendu de la page ;
  0 erreur. Comparaison ms-screener : 0 écart numérique (l'écart de définition du chiffre d'affaires IFRS 17 est traité ci-dessus).

## Lot 9 — T2S, DHO (Delta Holding), ARD (Aradei Capital), HPS

BCI (code du tiers pour BMCI) n'existe pas comme ticker interne distinct : c'est `BMC`, traité au lot 8 ; remplacé par DHO.
Archétype `real_estate` pour ARD (immeubles de placement à la juste valeur), `standard_nonfin` pour les trois autres.

* **T2S** (introduit en bourse le 27/07/2026) : aucun dépôt avant le S1 2026 ; FY2023-FY2025 lus dans le document de référence de l'introduction
  (visa AMMC EN/EM/010/2026), FY2016-FY2022 « document introuvable ». S1 2025 = colonne comparative du rapport semestriel 2026 (pas de bilan au 30/06/2025).
  `nombre_actions` imprimé par période, **sans ajustement** (nominal 100 MAD ; fractionnement 2 pour 1 et augmentation de capital postérieurs à la clôture).
  Le tableau d'endettement du rapport semestriel est étiqueté « 30/06/2025 | 30/06/2026 » mais sa colonne de gauche porte les valeurs du 31/12/2025.
  Dette nette : FY2023-FY2025 hors dettes de crédit-bail isolées par l'émetteur (p.239, p.49) et OPCVM retranchés en 2025 (comptés en trésorerie au tableau des flux) ;
  S1 2026 : dettes de location non isolées (aucune note), titres non retranchés. L'endettement net publié par l'émetteur est à `dette_nette_publiee`. **Rupture** : retrait des dettes de location en FY2023-25, aucun au S1 2026 ; une identification par égalité de montants donnerait 729,733 MDH, non retenue (déduction, pas lecture).
* **DHO** : comptes consolidés CNC en dirhams exacts. FY2017 = colonne comparative du dépôt 2018 (aucun dépôt annuel 2017, S1 2017 en image) ; FY2016 et FY2018 :
  dépôts de une à deux pages à mise en page dense. Pas de ligne EBE ni EBITDA publié. Dette nette = dettes de financement + trésorerie passif − trésorerie actif ;
  crédit-bail (retraité en immobilisations, donc dans les dettes de financement) retiré quand une note « Emprunts à long terme » le chiffre (FY2019 à FY2025 — FY2019 lu dans la colonne comparative de la note du rapport 2020 —, S1 2022 à S1 2026),
  sinon compris : **rupture de définition** entre FY2016-FY2018 / S1 2019-S1 2021 (inclus) et les autres périodes (retiré). Titres de placement non retranchés : la trésorerie de clôture du tableau des flux = trésorerie actif − trésorerie passif, vérifiée sur 15 périodes.
  Nombre d'actions non imprimé (capital seul). Dividende relevé FY2022-FY2025.
* **ARD** : IFRS, KMAD (communiqué S1 2026 en MMAD à points de milliers). FY2017-FY2018 = colonnes comparatives du rapport 2019, identiques au dépôt 2018 dont le texte est encodé
  (rendu de sa p.1 relu). S1 2019 : lignes part du groupe, minoritaires, investissement et dettes encodées, non lues. S1 2020 : l'état s'arrête au « résultat net global ».
  `ebe` = ligne « Excédent brut d'exploitation » des états. Définition de foncière retenue pour la dette nette : dettes financières (part courante et non courante) − trésorerie et équivalents
  (valeurs mobilières comprises, comptées au tableau des flux), dettes de location-financement retirées quand la note les isole ; l'« endettement net » publié (qui les inclut, comme son ratio LTV) est la référence de l'émetteur et se lit à `dette_nette_publiee`. **Ruptures** : FY2018 (location 138 959 KMAD, note 25 du rapport 2019, ouverture) et FY2019-FY2025 avec retrait ; FY2017, S1 2019 et S1 2026 sans retrait.
  Le nombre d'actions est celui de la phrase du capital social, avec la date qu'elle indique.
* **HPS** : CNC. Le tiers marque « pro forma » 2020, 2021, 2023, 2024 : les valeurs relevées sont celles des états de chaque exercice. S1 2025 : dépôt = page de couverture, compte de résultat lu en comparatif du S1 2026.
  FY2023 : bilan à libellés décalés (« trésorerie passif 1 466 472 » est un montant d'impôts différés ; trésorerie passif nulle, établie par l'arithmétique du passif et la trésorerie de clôture).
  `nombre_actions` : 703 599 (nominal 100 DH) jusqu'en 2022, 7 406 190 ensuite (nominal 10 DH) = 7 035 990 (division par dix, RFA 2023 p.31) + 370 200 titres de l'augmentation de capital 2023 (p.40) — **imprimé, rien déduit ni ajusté** (R11) ; dividendes 2019-2022 par action d'avant la division du 10/2023. ⚠️ La division HPS de 2023 n'est PAS déclarée dans `bvc_config.SPLITS` (lot séparé, avec accord). Crédit-bail retiré seulement en FY2025 (≈ 18 % de la dette nette) : rupture de définition.
* Contre-vérification : graine 9 (tirage de 14 cellules non nulles par titre dans les 4 relevés, relues sur un `pdftotext` neuf de la page citée : libellé, jeton et page) ;
  pages rendues et relues : DHO 2018 p.1, ARD 2018 p.1, ARD S1 2026 p.3, HPS 2023 p.39 et p.63 de 2025 ; identité résultat ensemble − part du groupe − minoritaires vérifiée sur toutes les périodes.

## Lot 10 — SBS (Société des Boissons du Maroc), EQD (Crédit Eqdom), HAL (Auto Hall), JET (Jet Contractors)

Couverture (cellules cibles remplies sur 216) : **SBS 175**, **EQD 151**, **HAL 106** (+ 6 indicateurs de gestion), **JET 137**. Tout ce qui n'est pas lu est une cellule vide motivée (« non relevé dans ce lot » veut dire non lu, pas non publié).

* **EQD** : établissement de crédit (crédit à la consommation et crédit-bail), comptes consolidés au plan comptable des établissements de crédit. Archétype `bank`, comme BMC et BOA (le projet n'a pas de relevé SLM ni MGL) : `chiffre_affaires` = PNB, `ebe` = RBE, dette nette sans objet, et **aucune ligne « résultat d'exploitation »** (cellule vide motivée : PNB, RBE, résultat courant). RNPG = ligne « 33. Part du groupe » ; la ligne « XI. Résultat net du groupe » est le résultat de l'ENSEMBLE. Capitaux propres part du groupe = primes + capital + réserves (part du groupe) + résultat (part du groupe) (aucun total imprimé). FY2022, FY2023, FY2024 (flux, RFA 2024 p.53), S1 2023 et S1 2024 sont des pages image, lues sur le rendu (RBE et flux du S1 2023, RBE du S1 2024 non lus). FY2019 : aucun dépôt consolidé (la page AMMC du RFA 2019 n'a aucune pièce jointe), colonne comparative du RFA 2020 ; **flux 2019 = 132,916 / −14,548** (RFS 2020 p.56, colonne 31/12/2019 ; RFA 2021 p.84, colonne mal étiquetée « 31/12/2020 ») : la colonne 31/12/2019 du RFA 2020 p.73 a les détails de 2019 mais les totaux de 2018 (141 096 et −6 200, identiques au consolidé 2018 p.2) ; la version retenue boucle (132 916 − 14 548 − 130 281 = −11 913, trésorerie 12 455 → 542). Flux 2016 : consolidé 2016 p.2. S1 2025 : aucun dépôt, colonne comparative du S1 2026 ; le tableau des flux de ce document est étiqueté 30/06/2025 mais porte l'exercice 2025. PNB 2023 : 553 344 au CPC, 553 296 à l'état des soldes de gestion (ligne 4 « produits sur titres de propriété », 48 KMAD).
* **HAL** : comptes consolidés présentés IFRS, en dirhams (flux en KMAD), aucun minoritaire (RNPG = résultat consolidé). Pas de ligne EBE aux états : l'EBITDA du rapport de gestion (FY2022-FY2025) est en `ebitda_ajuste`. Dette nette = « Endettement » au sens de l'émetteur : autres passifs non courants + autres passifs financiers à court terme − trésorerie, qui coïncide à 1 KMAD près avec l'indicateur publié (`dette_nette_publiee` : 3 136 365, 2 927 090 et 3 122 429 KMAD pour 2023, 2024, 2025). Les titres du fonds de titrisation FT Auto Mobility (consolidé depuis 2023 ; RFA 2023 p.47 : 574 719 176,44 DH dans les autres passifs non courants) et les dettes de location IFRS 16 (RFA 2025 p.60) y sont compris, non chiffrés ; les actifs du fonds (« autres instruments financiers ») ne sont pas retranchés ; **rupture de série entre 2022 et 2023**. **Flux 2024** : erreur de signe du dépôt d'origine (RFA 2024 p.56 : 1 319,513 / −755,815, « produits de cession » 257 500 positif dans l'exploitation et « encaissements liés aux cessions » −257 500 dans l'investissement), corrigée par l'émetteur au S1 2025 p.13 et au RFA 2025 p.59 : valeurs corrigées publiées (805,812 / −242,114, statut comparatif), somme inchangée (563,698). Même présentation non corrigée en FY2021 à FY2023, S1 2023 et S1 2024 (valeurs d'origine conservées, dite en note) ; **flux 2025** : vrai reclassement (431 248 au S1 2026), convention du dépôt d'origine. EBITDA 2025 : tableau titré « résultats consolidés provisoires » (RFA 2025 p.42), non rapproché des états audités (résultat net 104 436 contre 99 832). Colonnes de S1 2026 mal étiquetées : le CPC « 31 décembre 2025 » porte le S1 2025. FY2016-FY2017 et S1 2019-S1 2022 non lus (polices encodées, pages multi-colonnes ou images). `nombre_actions` 50 294 528 : **avant l'augmentation de capital du 02/09/2026** (54 140 578 titres), déjà au registre de `bvc_config`, non touché.
* **JET** : comptes consolidés CNC en dirhams exacts. Trois colonnes au RFA 2024 (2024, 2023, 2023 **proforma**) : 2023 est lu à la colonne « exercice 2023 », jamais la proforma ; les S1 impriment « S1 N, S1 N-1, exercice N-1 ». Format comptable « - … F- » (S1 2024, S1 2025) : le tiret initial n'est pas un signe, flux non lus. FY2019, FY2020, S1 2019 et S1 2022 : seul le compte de produits et charges est lu, en colonne comparative. FY2016 (images) et FY2018 (aucun fichier au catalogue) non lus. FY2025 : RFA en texte superposé, jetons relus dans le texte de la page, flux non lus. Capitaux propres part du groupe = total (A) − intérêts hors groupe ; EBE = ligne de l'état des soldes de gestion consolidé. **Flux 2017 = 40,974** : la colonne 2017 du tableau est décalée d'une ligne, le total d'exploitation (40 974 318,40) est imprimé sur la ligne d'en-tête des flux d'investissement et la ligne « flux net généré par l'activité » porte la variation du BFR (−9 809 255,19) ; il boucle au centime (40 974 318,40 − 12 528 217,90 − 16 040 402,64 = 12 405 697,86, variation de trésorerie imprimée). Nombre d'actions : 2 400 000 au 31/12/2018 (capital 120 000 000, RFA 2019 p.31), 2 972 380 de 2019 à 2020 (capital 148 619 000, nominal 50 DH ; RFA 2019 p.31, RFA 2021 p.145), puis 3 029 522 depuis l'augmentation de capital de 2021 (capital 151 476 100) : ne jamais étendre 3 029 522 en arrière.
* **SBS** : comptes consolidés CNC en KMAD. Dette nette = dettes de financement + trésorerie passif − trésorerie actif − titres et valeurs de placements (la trésorerie de clôture du tableau des flux les compte : vérifié sur 17 périodes, 5 KMAD d'écart au S1 2019) ; le tiers ne les retranche pas (13 écarts, tous arbitrés sur cette cause, dont un total « part du groupe » du S1 2022 que le tiers prend minoritaires compris ; la pièce se contredit de 4 KMAD au S1 2022 : résultat 110 178 au bilan, 110 174 au compte de produits et charges). Aucune note des dettes de financement dans les comptes consolidés. Aucun EBE consolidé. Nombre d'actions et dividende : projets d'affectation 2019-2025 (127 DH en 2025 = 107 ordinaire + 20 exceptionnel). FY2016 : texte superposé, lu sur le rendu.
* Aucune division de nominal non déclarée constatée (R11) ; `bvc_config.SPLITS` non touché.
* Contre-vérification : graine 10 (14 cellules non nulles par titre, relues sur un `pdftotext` neuf de la page citée : jeton et libellé), 53 cellules sur 56 relues au texte, 0 erreur ; les 5 autres (pages image) ont été lues sur le rendu à la lecture. Identité résultat ensemble − part du groupe − minoritaires vérifiée sur toutes les périodes lues (SBS 18, EQD 18, HAL 12, JET 16), 0 écart.

## Lot 11 — OUL (Oulmès), MUT (Mutandis SCA), UNI (Unimer), PPM (Promopharm)

Identités vérifiées dans `COMPANY_NAMES` puis dans la liste des émetteurs AMMC : OUL = OULMES (2811), **MUT = MUTANDIS SCA (13911), jamais MSA**, UNI = UNIMER (2838), PPM = PROMOPHARM (2812).
**Exercices et périmètres** : les quatre clôturent au 31 décembre, aucun exercice décalé (Unimer : « toutes les entités clôturent leurs comptes au 31 décembre », RFA 2021-2025).
Mutandis : Season Brand entre au périmètre en 2021 (« 5 mois d'activité », RFA 2021) et l'activité bouteilles et bouchons est cédée en 2024 ; le RFA 2024 **retraite 2023** (résultat net total 92,958 contre 112,648 publié ; comptes pro forma excluant les bouteilles et incluant l'activité Eau « consolidée rétroactivement au 1er janvier 2023 », p.42-43) : FY2023 garde la valeur du dépôt d'origine, le retraité est en réserve. Promopharm ne dépose que des comptes **sociaux** (`perimetre_principal` = social ; pas de part du groupe ni de flux).

* **OUL** : CNC consolidé, KMAD. 165 cellules cibles sur 216. FY2016 = « situation provisoire » examinée (image, attestation du 15/03/2017) ; FY2020 lu sur la page image du RFA 2020 (rotation −90°) avec flux en comparatif du RFA 2021 ; S1 2020 : les pages « comptes consolidés » du dépôt (p.15-17) sont des états **sociaux**, le consolidé vient du communiqué, du tableau des flux (p.18) et du tableau de variation (p.19), pas de bilan consolidé ; S1 2023 : couches de texte superposées, lu sur le rendu (le texte extrait donne 660 441 pour 660 554 de capitaux propres). Dette nette = emprunts et dettes financières + trésorerie passif − disponibilités, valeurs mobilières non retranchées (le tableau des flux ne les compte pas), aucune note de dettes consolidée ni crédit-bail chiffré.
* **MUT** : IFRS, KMAD, 168 cellules cibles + 26 supplémentaires (dette nette publiée). FY2016 vide : aucun dépôt annuel consolidé (un semestriel en image seulement). **FY2017 et FY2018 lus au dépôt consolidé 2018** (publication légale du 25/02/2019, page de journal ; `pdftotext -raw`, le `-layout` est brouillé) : comptes IFRS **avant IFRS 16**, FY2017 = colonne comparative (statut comparatif) ; la colonne 2018 du RFA 2019 est **pro forma IFRS 16** (résultat net total 70 294 contre 70 617 au dépôt d'origine, retenu). L'ordre des colonnes change d'un état à l'autre d'un même rapport (RFA 2019 : CPC et bilan « 2019 | 2018 », agrégats « 2018 | 2019 » ; RFA 2021 : CPC « 2020 | 2021 », flux « 2021 | 2020 ») : chaque colonne est choisie sur l'en-tête de son état. Dette nette = emprunts non courants + emprunts à moins d'un an + banques créditrices − trésorerie − VMP (comptées en trésorerie au tableau des flux : 25 126 = 200 480 + 59 248 − 222 429 − 12 173) ; contrats de location et crédit-bail retirés quand l'émetteur les chiffre (2019 : 62,0 ; 2020 : 63,3 ; 2021 : 56,9 ; 2022 : 74,8), **rupture de définition** à partir de 2023 et pour tous les semestres (aucun montant publié, locations comprises ; pour FY2023-FY2025 la note « Dettes par échéance » est citée et ne porte aucune ligne de location, d'où « non isolées » ; pas de note de dettes aux semestriels). L'écart avec la dette nette ajustée publiée est, en 2023, exactement les intérêts courus non échus (22,944, RFA 2023 p.53) que l'émetteur déduit ; en 2024-2025 la publiée est inférieure de 130,5 et 149,0 MDH à la formule, proche des droits d'utilisation nets (145,6 ; 158,0) : DÉDUCTION, pas lecture, l'émetteur retirerait probablement les locations sans les chiffrer. La « dette nette ajustée » de l'émetteur est à `dette_nette_publiee` (FY2025 : 828, « dette nette bancaire », arrondie, périmètre non dit).
* **UNI** : CNC consolidé, KMAD, 114 cellules. FY2016-FY2018 et FY2019 (hors agrégats du rapport de gestion) en image ; FY2020 : agrégats du RFA 2020 + comparatif du RFA 2021 ; S1 2021, S1 2023, S1 2024 : états consolidés sans couche texte, seul le capital propre part du groupe se lit au tableau de variation ; S1 2022 : flux d'exploitation lu (−68,701 ; la colonne boucle : clôture −475 233,57 = 133 087 − 608 321) mais flux d'investissement laissé vide (aucune acquisition d'immobilisations imprimée, −15 KDH contre −123 738 en 2021). Capitaux propres part du groupe : le bilan (963 761 au 31/12/2024) est retenu, le tableau de variation imprime 971 884. `nombre_actions` = total de l'état de répartition du capital social (11 413 880 titres de 10 DH, capital 114 138 800 ; FY2023-FY2025), FY2021 au tableau du résultat par action ; vide pour FY2022 et les semestres (seul le nombre moyen y est imprimé). S1 2026 : +146 MDH de capitaux propres part du groupe malgré −10,5 de résultat, expliqués par le tableau de variation (RFS 2026 p.30, note 4.3 a) : 919 333 − 10 489 + 257 + 156 178 [entités mises en équivalence] + 44 = 1 065 323).
* **PPM** : comptes sociaux CNC en dirhams exacts, 50 cellules (couverture partielle : FY2017 sans dépôt, FY2020-FY2021 et états des semestres 2021-2025 en image). FY2025 et S1 2026 lus sur le rendu ; S1 2026 : « 6.79m » au tableau de synthèse, 6 798 807,88 au bilan et 6 798 808 à l'attestation d'examen limité.
* **Comparaison MASI Screener (après lecture)** : OUL 116 concordantes, 0 écart ; MUT 87 concordantes, 19 écarts arbitrés sur pièce (dont FY2018 : le tiers lit la colonne pro forma IFRS 16 du RFA 2019) (EBE du tiers = EBE imprimé moins « autres produits et charges d'exploitation » ; dette nette du tiers sans retrait des VMP ni des contrats de location, écart = VMP + location ; « résultat d'exploitation » du tiers = résultat opérationnel COURANT) ; UNI 25 concordantes, 5 écarts (le tiers retranche la DEA des écarts d'acquisition de 27,2 MDH du résultat d'exploitation) ; PPM 48 concordantes, 0 écart. Aucune valeur du tiers n'a été recopiée.
* **Contre-vérification** (graine 11, 14 cellules non nulles par titre, composantes comprises, relues sur un `pdftotext` neuf de la page citée : libellé et jeton sur la même ligne) : 56 cellules, 50 retrouvées en texte, 6 lues sur le rendu (OUL FY2020 ×2, OUL S1 2023 ×2, PPM S1 2026 ×2, relues sur les rendus déjà ouverts, donc non indépendantes), 0 erreur. Identité résultat ensemble − part du groupe − minoritaires vérifiée sur les périodes consolidées (minoritaires imprimés ou calculés avec citation).

## Lot 12 — DSW (Disway), AGM (Agma), ENK (Ennakl, TND), SLM (Salafin)

Identités vérifiées dans `COMPANY_NAMES` (DSW Disway, AGM Agma, ENK Ennakl, SLM Salafin) puis dans la liste des émetteurs AMMC (DISWAY 2770, AGMA 2729, ENNAKL AUTOMOBILES 2772, SALAFIN 2815). Cellules cibles remplies (sur 216) : **DSW 171**, **SLM 102**, **ENK 90**, **AGM 57** (+ 12 indicateurs : EBITDA de communiqué, résultat d'exploitation courant). Les cellules vides portent un motif ; « non relevé dans ce lot » veut dire non lu, pas non publié.

**Contrôle de trésorerie (nouveau, `tests/test_etats_financiers_schema.py`)** : la cellule `flux_exploitation` peut porter `tresorerie` = {ouverture, cloture} (chacune avec document, page, citation, unité) ; le test exige ouverture(N) = clôture(N-1) à 0,0025 près, d'un exercice à l'autre et du semestre à l'exercice précédent. Portent ces valeurs : DSW (18 périodes, 17 paires contrôlées), SLM (12 périodes, 11 paires), ENK (10 périodes, 9 paires), AGM (FY2019-FY2022, 3 paires). Aucun relevé antérieur ne les porte : aucune violation existante, `OUVERTURE_A_RELIRE` est vide.

* **DSW** : comptes consolidés CNC en dirhams exacts, texte lisible de FY2019 et FY2021 à FY2025 et des S1 2019-2022, 2024-2026 ; pages image ou presse lues sur le rendu : FY2016 (L'Économiste du 17/03/2017), FY2017 (colonne comparative du dépôt consolidé 2018, aucun dépôt annuel 2017 dans la liste AMMC), FY2018, FY2020 (RFA 2020 en image, recoupé sur le comparatif du RFA 2021) et S1 2023 (pages 10-12 en image). Dette nette = emprunts et dettes financières + trésorerie-passif − disponibilités : les titres et valeurs de placement ne sont pas retranchés parce que la trésorerie de clôture du tableau des flux est exactement disponibilités − trésorerie-passif (vérifié sur les 18 périodes) ; aucun retraitement de crédit-bail en dette dans les comptes consolidés (règles de consolidation RFA 2025 p.24-25). Pas de ligne EBE ni EBITDA. Nombre d'actions : 1 885 762 (état de répartition du capital, annexe sociale, FY2019 et FY2021-FY2025 ; FY2020 en comparatif), non imprimé aux exercices de presse et aux semestres. Dividende : proposition d'affectation de chaque rapport (28, 35, 40, 35, 35, 40, 44 DH) et résolutions de presse 2016 (23) et 2018 (15). RFA 2022 : l'en-tête de droite du passif est imprimé « 31/12/2022 » (coquille) ; ligne « Résultat minoritaire » : seule la colonne 2021 est imprimée, 2022 = aucun minoritaire (ensemble = part du groupe).
* **SLM** : établissement de crédit, archétype `bank` comme EQD (PNB, RBE, pas de résultat d'exploitation ni de dette nette). **Aucun compte consolidé n'est déposé** (`perimetre_principal` social) : pas de part du groupe ni de minoritaires ; capitaux propres = somme des lignes du bilan passif (réserves et primes liées au capital + capital + report à nouveau + résultat), aucun total imprimé. Flux : libellés sur deux lignes (montants sous le libellé) ; « - 1 511 » (S1 2021) = −1 511. FY2020 : perte réelle de 16,367 MDH. FY2019 = comparatif du RFA 2020 ; FY2017 = comparatif de la publication 2018. Nombre d'actions (3 124 119) et dividende total par action (28,5 ; 29,5 ; 30) : projet d'affectation des RFA 2023-2025 seulement. Non lus : capitaux propres et flux des publications 2016-2018 et S1 2019, bilans et flux antérieurs à 2019.
* **AGM** : courtier en assurance, consolidé IFRS (agrégats en KDH, séparateur de milliers = point). **Colonnes** : dans le RFA 2020 (p.55-57) bilan et compte de résultat sont corrects (2019 | 2020) mais les colonnes du tableau des flux sont dans l'ordre inverse de leur en-tête (la colonne « 2019 » porte l'exercice 2020), établi par la chaîne de trésorerie 19 736 → 41 806 → 72 118 (RFA 2022), que le contrôle d'ouverture/clôture encode désormais ; le RFA 2021 (p.47-48) reprend les tableaux bilan et compte de résultat 2019 | 2020 sans l'exercice 2021 (lu en comparatif du RFA 2022, p.42-44, ancien à gauche). **Ce qui n'est pas dans les dépôts** (vérifié) : les RFA 2023, 2024 et 2025 n'impriment que des états SOCIAUX (annexes CPC, bilan actif et passif sociaux : texte sans le mot « consolidé » en 2023-2024, rendu des p.13-15 en 2025) ; les dépôts semestriels 2019-2024 n'ont ni états ni agrégats consolidés (toutes les pages ont une couche texte, aucun « consolidé ») ; la liste AMMC porte des rapports sociaux seulement pour 2016-2018. Pour FY2023-FY2025 et les semestres 2024-2026 : RNPG et agrégats lus aux rapports semestriels 2025 et 2026 (p.7, tableau « principaux agrégats après consolidation » : chiffre d'affaires, résultat d'exploitation, résultat net, capitaux propres consolidés ; lu sur le rendu) et aux communiqués de presse (le tableau des communiqués 2023, 2024 et S1 2023-2025 mélange un chiffre d'affaires SOCIAL et le RNPG consolidé : seul le RNPG est relevé ; ceux de FY2025 et S1 2026 portent un tableau « Comptes consolidés » lu sur le rendu). Dette nette = dettes financières non courantes − dettes de location (ligne « Dont dettes liées aux contrats à droit d'usage ») − trésorerie (négative : trésorerie nette). Résultat d'exploitation = « résultat des activités opérationnelles », le résultat d'exploitation courant est à sa ligne. Nombre d'actions : non imprimé (200 000 selon le référentiel de l'opérateur, non retenu). Dividende : résolution ou rapport de chaque exercice (225, 235, 250, 255, 275, 300, 310 DH).
* **ENK** : société TUNISIENNE cotée à Casablanca, états consolidés aux normes comptables tunisiennes (NCT) en **dinars tunisiens**, relevés tels qu'imprimés : `unite` = `MTND`, `devise` = `TND`, la clé `valeur_mdh` porte des **millions de TND** (pas de MDH), `unite_source` = `TND`, aucune conversion en MAD. **Relevé non publié** par `pipeline/etats_publies.py` (l'écran dit « millions de DH » en dur) ; il est dans la liste des relevés et hors de l'index. Lus : FY2019 à FY2025 (RFA 2020, 2022, 2023, 2025 ; FY2019 et FY2021 en comparatif des RFA 2020 et 2022, aucun rapport annuel 2021 dans la liste AMMC ; FY2024 en comparatif du RFA 2025, identique aux pages 36-37 du RFA 2024), S1 2021 (NCT), S1 2025 (comparatif du S1 2026) et S1 2026. Dividendes en TND par action : FY2020 0,650, FY2022 0,650, FY2023 0,700, FY2024 0,880, FY2025 1 (projets de résolutions des rapports ; FY2021 non lu). Dette nette = emprunts + concours bancaires et autres passifs financiers − liquidités (aucune dette de location imprimée) ; vide en FY2023 (« Emprunts » imprimé sur une seule colonne). **Flux d'investissement vides** en FY2019, FY2020, FY2021 et S1 2021 : le libellé est coupé sur deux lignes, le montant lu ne boucle pas avec le flux d'exploitation, le financement et la variation de trésorerie ; non attribué. Les rapports 2023 et 2024 impriment deux états côte à côte par ligne (colonne lue sur la ligne du libellé, bouclage vérifié). **Deux référentiels** : le rapport semestriel 2022 est en IFRS (capitaux propres au 31/12/2021 : 179 686 332 contre 179 870 673 aux états NCT du RFA 2022) : il n'est pas relevé. Non lus : FY2016-FY2018 et S1 2019-2020 (pages image), S1 2022 (IFRS), S1 2023-2024.
* **Comparaison MASI Screener (après lecture)** : DSW 111 concordantes, 0 écart ; SLM 41 concordantes, 0 écart ; AGM 36 concordantes, 4 écarts (dette nette : le tiers ne retire pas les dettes de location IFRS 16, écart = ces dettes) ; ENK 22 concordantes, 37 écarts consignés (le tiers donne des valeurs en millions de dinars dont l'EBE 85,5 et le résultat d'exploitation 77,0 sont dérivés ; la base de ses autres lignes n'est pas établie, il lit peut-être les états IFRS ; valeur de la pièce NCT retenue, aucune conversion). Aucune valeur du tiers n'a été recopiée.
* **Contre-vérification** (graine 12, 14 cellules non nulles par titre, composantes comprises, relues sur un `pdftotext` neuf de la page citée : jeton et premier mot du libellé) : voir le rapport de PR ; les cellules lues sur rendu sont recoupées par les identités (résultat ensemble − part du groupe − minoritaires, trésorerie de clôture = disponibilités − trésorerie-passif, chaîne ouverture/clôture) et par les comparatifs des documents suivants.
