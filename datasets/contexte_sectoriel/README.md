# Contexte sectoriel (ouvert le 22/12/2026)

Les chiffres d'un SECTEUR, à lire à côté de ceux d'une société. Un fichier par secteur ;
`assurance.json` est le premier. La fiche d'un titre du secteur les montre (« Le secteur de
l'assurance ») ; rien n'entre dans le Score BVC ni dans `data.json` (R8).

## Droit de publier — à lire avant toute mise à jour

- **Seule source recopiée : data.gov.ma**, où l'ACAPS dépose ses séries sous licence ouverte
  ODbL. Conditions : citer l'ACAPS et data.gov.ma, garder la même licence pour ce fichier.
- **Le site acaps.ma n'est PAS recopié.** Sa notice légale interdit de reproduire ses données
  sans autorisation (lue le 22/12/2026). Ses statistiques trimestrielles, plus récentes, sont
  donc un simple lien sur la fiche, sans aucun chiffre.

## Format `contexte_sectoriel/1`

`periodes` (exercices), `documents` (page, URL, sha256, date de mise en ligne), `lignes` :
`valeurs` dans l'ordre des périodes, `cellules` du classeur, `libelle_imprime`, `statut`
(`publie` ou `calcule` avec sa `formule`), `variation` du dernier exercice sur le précédent
(en %, ou en points pour une ligne en %). L'ACAPS imprime les taux en fraction (0,099) :
ils sont stockés en %.

Contrôles : `tests/test_contexte_sectoriel.py`.
