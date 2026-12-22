# Indicateurs trimestriels publiés (lot A ouvert le 08/12/2026)

Les communiqués « indicateurs du 3ᵉ trimestre » déposés à l'AMMC, relevés chiffre par chiffre. Un fichier par
titre : `T3-2026/<TICKER>.json`. Depuis le 19/12/2026, la fiche titre en montre les indicateurs standard
(pli « Dernier trimestre », `pipeline/fiche_trimestre.py`) ; rien n'entre dans le Score BVC (R8).
Les chiffres sont **non audités**, tels que la société les imprime.

## Format `indicateurs_trimestriels/1`

Premier niveau : `schema`, `ticker`, `periode` (`T3-2026`), `trimestre` et `cumul` (`debut`, `fin`, ISO),
`perimetre` (`consolidé` | `social` | `non précisé`), `archetype` (`standard_nonfin` | `bank` | `insurance` |
`real_estate`), `documents` (`d1`… : `url`, `sha256`, `titre`, `date_depot`, plus `fichier`, `pages`),
`indicateurs`. Champs libres : `nom`, `note_exercice` (exercice décalé, nom de fichier trompeur…), `reserves`.

Cellule : `libelle_imprime` (la ligne du communiqué), `periode` (`T3-2026`, `T3-2025`, `9M-2026`, `9M-2025`,
`au AAAA-MM-JJ`), `valeur`, `unite` (telle qu'imprimée), `valeur_mdh` (null si l'unité n'est pas monétaire),
`document`, `page`, `citation`, `statut` (`publie` | `vide`, `raison` obligatoire si vide),
`variation_imprimee_pct` (null si absente), `note`. `lu_sur_image: true` quand le PDF n'a pas de couche texte :
la citation est alors ce qui a été lu sur le rendu de la page.

Clés standard : `chiffre_affaires_trimestre`, `chiffre_affaires_trimestre_n1`, `chiffre_affaires_9m`,
`chiffre_affaires_9m_n1` (PNB pour une banque, primes émises pour un assureur : `libelle_imprime` le dit),
`endettement_net` (date d'arrêté dans `periode`), `investissements_9m`. Exercice
décalé d'avril à mars (Cartier Saada) : le trimestre civil juillet-septembre reste `T3-2026`, le cumul imprimé va dans
`autre_ca_6m` / `autre_ca_6m_n1` (`6M-2026`, `6M-2025`) et les cellules 9 mois sont vides avec leur raison. Tout autre indicateur : `autre_<mot>`
(`autre_investissements_trimestre`, `autre_endettement_net_n1`, `autre_carnet_de_commandes`…).

## Règles de lecture

- Une cellule porte la colonne de SA période : le cumul 2025 est un comparatif, jamais une valeur 2026. Lire l'en-tête
  de chaque tableau (Holcim Maroc imprime « T3.2025 | T3.2026 », l'ancien à gauche).
- Montants convertis en MDH ; `valeur` garde l'unité imprimée (milliers : KMAD ; milliards : « Md MAD »). Un montant en
  milliards imprimé avec une virgule décimale (« 2,124 milliards ») est stocké tel quel, converti.
- Un indicateur non imprimé est une cellule `vide` avec sa raison, jamais une valeur recalculée ou tirée d'un
  commentaire vague. Un « endettement financier » (Ciments du Maroc) ou une « trésorerie nette » (Lesieur) n'est pas un
  endettement net : la cellule `endettement_net` est vide et le chiffre figure sous `autre_…` avec son libellé.
- La variation imprimée est recalculée ; un écart au-delà de l'arrondi doit être dit dans `note` (mot « écart »).

## Règle unique pour `endettement_net` (décision du 08/12/2026)

1. Un montant n'y entre que s'il s'agit d'un endettement diminué de la trésorerie, établi par l'émetteur : soit le mot
   « net(te) » figure dans le libellé, soit l'émetteur imprime une définition qui retranche la trésorerie, soit il publie
   la même série sous le nom « net » dans un autre de ses dépôts (MNG : « endettement consolidé » au T3 2026, « endettement
   net consolidé » 15 881 au communiqué T3 2025, même série que le « endettement financier » 12 674,4 du RFA 2025 p.68).
2. Le signe est celui de l'émetteur, positif = dette. Si l'émetteur signe autrement, la note le dit (TMA : négatif = situation
   créditrice ; IAM : variation signée en favorable/défavorable).
3. Jamais à partir d'une « trésorerie nette » (pas d'inversion de signe : LES), ni d'un endettement brut ou « financier » non
   net (CIM) : ces montants vont dans `autre_<libellé>`.
4. Un recoupement arithmétique seul justifie une note, jamais la cellule.
5. Pour une société de financement, la cellule est « sans objet ». (Banques et assureurs : « sans objet » également.)

## Comparatifs et variations

- Toute `variation_imprimee_pct` a sa base dans une cellule (`<clé>_n1` ou `<clé>_fy25`, avec ou sans préfixe `autre_`) et le
  test la recalcule. Si la base n'est pas imprimée, la variation passe dans la `note` (non recalculable), pas en champ.
- Un montant exact des états (en KMAD) est préféré au chiffre arrondi du texte.
- Un chiffre d'affaires n'est pas un « produit d'exploitation » (TGCC : le produit d'exploitation inclut autres produits et
  reprises, RFS S1 2026 p.14) : clé `autre_produit_exploitation_*`, `chiffre_affaires_*` vide.
- Un comparatif N-1 se vérifie contre le communiqué d'origine de l'an passé (`_26` -> `_25`) et contre S1 + T3 = 9M
  (`datasets/etats_financiers`) ; un écart se note en réserve (LES 1 378 contre 1 227 ; LBV 4 866 contre 4 867 ; AKD +30).
- Le test refuse un solde « au … » identique à deux dates relevées dans le même fichier (copie du trimestre précédent). La
  comparaison avec le T2 relevé ailleurs reste manuelle : pas de jeu T2 dans ce répertoire.

## Titres sans indicateurs du 3e trimestre 2026 (listes de l'AMMC par émetteur, relues le 22/12/2026)

- **Rien de déposé pour ce trimestre** : Agma, Colorado, Disty Technologies, Involys, Microdata. Leur dernière publication
  chiffrée est le 1er semestre 2026.
- **Plus de publication** : Diac Salaf (dernier communiqué 14/01/2013), Delattre Levivier Maroc (16/11/2022), IB Maroc.com
  (31/10/2023).
- **Label Vie Groupe (LBG)** : cotée depuis le 15/12/2026, pas encore d'indicateurs à son nom ; ceux de Label'Vie restent
  sous LBV (décision du 20/12/2026).

## Tests

`tests/test_indicateurs_trimestriels.py` parcourt tous les fichiers : schéma, document/page/citation, valeur présente
dans la citation, unité et conversion en MDH, variation recalculée contre imprimée (marge d'arrondi des valeurs et du
pourcentage), cumul ≥ trimestre, ticker dans `bvc_config.TICKERS_ALL`. Chaque règle a un contrôle négatif.

## Contre-vérification

`tirages/lot-<X>.json` : graine, cellules tirées, résultat de la relecture sur un `pdftotext` neuf de la page citée.
Les PDF ne sont pas versionnés : URL et sha256 sont dans chaque fichier.
