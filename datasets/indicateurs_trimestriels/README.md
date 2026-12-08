# Indicateurs trimestriels publiés (lot A ouvert le 08/12/2026)

Les communiqués « indicateurs du 3ᵉ trimestre » déposés à l'AMMC, relevés chiffre par chiffre. Un fichier par
titre : `T3-2026/<TICKER>.json`. Rien n'est affiché dans le terminal et rien n'entre dans le Score BVC (R8).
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
`endettement_net` (date d'arrêté dans `periode`), `investissements_9m`. Tout autre indicateur : `autre_<mot>`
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

## Tests

`tests/test_indicateurs_trimestriels.py` parcourt tous les fichiers : schéma, document/page/citation, valeur présente
dans la citation, unité et conversion en MDH, variation recalculée contre imprimée (marge d'arrondi des valeurs et du
pourcentage), cumul ≥ trimestre, ticker dans `bvc_config.TICKERS_ALL`. Chaque règle a un contrôle négatif.

## Contre-vérification

`tirages/lot-<X>.json` : graine, cellules tirées, résultat de la relecture sur un `pdftotext` neuf de la page citée.
Les PDF ne sont pas versionnés : URL et sha256 sont dans chaque fichier.
