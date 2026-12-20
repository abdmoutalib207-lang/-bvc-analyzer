# Dette nette : pourquoi notre calcul diffère de celui de la société

> Lecture du 20/12/2026, faite à la main à partir de la mesure de
> `tools/revue_fondamentaux.py` (section 3 de `REVUE_FONDAMENTAUX.md`).
> Chaque explication s'appuie sur la formule enregistrée dans le dossier
> `datasets/etats_financiers/<TITRE>.json` et sur la pièce citée. Quand
> l'arithmétique ne boucle pas, c'est écrit « non expliqué » : la pièce
> reste à relire.

## Ce qui a été mesuré

- **87 périodes** ont à la fois notre calcul et le chiffre publié par la société.
- **40** concordent (écart ≤ 1 % ou 2 MDH).
- **12** sont expliquées par une seule cause, vérifiée par le calcul :
  notre formule **retire le crédit-bail et les dettes de location**, alors
  que la société les **compte**. En les réintégrant, on retombe sur son
  chiffre (ARD 2022 à 2025 et S1 2025, GAZ 2023 à 2025, AKD 2023, MUT 2019,
  SOT 2024 et 2025).
- **35** demandent une lecture à la main. Elles sont rangées ci-dessous.

## Les causes, famille par famille

### 1. Crédit-bail et location (cause principale)

Notre formule les soustrait, pour au moins une période, dans 15 dossiers
(AFM, AKD, ARD, CMGP, CSR, DHO, GAZ, HPS, LES, MUT, SNA, SOT, TGCC, TMA, TQA),
et SGTM les laisse de côté en ne relevant que les dettes hors crédit-bail. Presque toutes les sociétés concernées les
incluent dans leur dette nette ; c'est d'ailleurs la pratique depuis IFRS 16.

| Titre | Période | Notre calcul | + location retirée | Société |
|---|---|---|---|---|
| GAZ | 2025 | −127,6 | 473,5 (+601,2) | 473,5 |
| ARD | 2025 | 2 682,1 | 2 805,0 (+123,1) | 2 805 |
| SOT | 2024 | 442,0 | 511,4 (+69,4) | 511 |
| CMGP | 2024 | 110,9 | 154,2 (+43,3) | 150 |

### 2. Crédit-bail ET titres de placement

TGCC compte le crédit-bail et **retranche les titres de placement** ; notre
formule fait l'inverse sur les deux points.

| Titre | Période | Notre calcul | + crédit-bail | − placements | Société |
|---|---|---|---|---|---|
| TGCC | 2025 | 11,5 | +771,2 → 782,7 | −229,5 → 553,2 | 554 |
| TGCC | 2024 | 485,9 | +308,2 → 794,1 | −120,9 → 673,2 | 673 |

T2S 2023 et 2024 suivent la même logique : la société ajoute le crédit-bail et
retranche les titres de placement (définition écrite dans le document de
référence, tableau III.2.3.12) ; notre formule ne fait ni l'un ni l'autre.
Les montants de crédit-bail ne sont pas relevés dans le dossier :
**l'écart (48,5 et 50,9) n'est pas encore bouclé au dirham.**

### 3. La société prend un périmètre plus large

- **AKD (2022, 2024, S1 2025, S1 2026)** : la société ajoute les dettes
  envers les fournisseurs d'immobilisations et les comptes courants
  d'associés, et retranche les titres de placement. En réintégrant le
  crédit-bail, il reste 657,5 MDH en 2024 et 446,8 MDH au S1 2026 : ces
  postes ne sont pas relevés. **Non bouclé** tant que les deux postes ne
  sont pas lus au bilan.

### 4. La société prend un périmètre plus étroit

- **MUT 2024 et 2025** : la société publie une « dette nette bancaire »
  (828 en 2025), plus basse que la sienne propre « ajustée » des années
  précédentes, que notre formule reproduit (989,2). Le périmètre de cette
  « dette nette bancaire » n'est pas écrit. **Question à la société.**
- **VCNE (S1 2025, S1 2026)** : la société écrit « hors encours leasing »
  et publie −211 MDH au 30/06/2026, contre 227,5 chez nous. Notre formule
  n'enlève pas les titres de placement, car le tableau des flux ne les
  compte pas dans la trésorerie. Un placement du produit de l'introduction
  en Bourse expliquerait l'écart. **Non vérifié : le poste reste à lire.**

### 5. Arrondi du texte

- **ADH 2021** : la société écrit « 4,4 milliards » (4 400) ; notre calcul
  donne 4 448,2. C'est un arrondi du texte, pas une différence de définition.

### 6. Non expliqué — pièce à relire

| Titre | Période(s) | Notre calcul | Société | Ce qui manque |
|---|---|---|---|---|
| SGTM | 2025, S1 2026 | −1 179,2 / 326,9 | 156 / 2 400 | définition non donnée ; même crédit-bail réintégré (2 109,3 avant placements au S1), l'écart reste |
| ADI | S1 2026 | 1 628,1 | 1 179 | définition non donnée |
| MNG | 2018 à 2020 | 2 683 à 5 739 | 2 792 à 5 503 | écart dans les deux sens : définition à lire |
| TQA | 2019, 2023 | 8 053 / 6 758 | 8 345 / 5 522 | composantes non détaillées par la société |
| SOT | 2020, 2022, S1 2022 | 278 / 294 / 191 | 235 / 194 / 118 | dans ces années, la société est plus basse : définition non rappelée |

## Nos deux calculs ne sont pas les mêmes

Le terminal calcule la dette nette à deux endroits :

1. **les ratios publiés** (`ratios_publies.dette_nette`, qui alimente
   « dette nette / EBITDA »). Ils suivent **une seule règle** pour tous les
   titres depuis le 02/10/2026 : dettes financières − trésorerie − titres de
   placement ;
2. **la fiche « États financiers »**, où chaque dossier porte **sa propre
   formule**. Selon le dossier, le crédit-bail est retiré ou pas, et les
   placements sont déduits ou pas.

Pour 2025, les deux calculs diffèrent sur **19 titres**. Quand la société
publie un chiffre, c'est la règle des ratios qui la rejoint : GAZ 473,5 = 473,5 ;
ARD 2 805,2 = 2 805 ; T2S 222,3 = 222,3 ; SOT 827,9 pour 833.

## Proposition (rien n'est appliqué sans accord)

1. **Une seule définition** pour la fiche, la même que celle des ratios :
   dettes financières, **crédit-bail et location compris**, + trésorerie
   passif − trésorerie − titres de placement. Effet : la fiche rejoint le
   chiffre de la société pour GAZ, ARD, SOT, TGCC et T2S. Les ratios
   « dette nette / EBITDA » ne bougent pas, puisqu'ils utilisent déjà cette
   règle. Le Score BVC ne lit pas la dette (vérifié : aucune occurrence dans
   `pipeline/score_bvc.py`), donc R8 n'est pas concerné.
2. **Le chiffre de la société reste affiché à côté** de notre calcul, comme
   aujourd'hui, avec sa définition quand elle est écrite.
3. **Les cas de la famille 6** se traitent un par un, pièce relue, en
   petites PR.
