# Revue des fondamentaux — mesure du 2026-12-22

> Produit par `tools/revue_fondamentaux.py`, qui lit les fichiers du dépôt et ne modifie rien.
> MS Screener sert de comparaison, jamais de source : chaque chiffre retenu vient du document de la société.

## En bref

- Titres cotés dans data.json : **82** ; avec un dossier d'états financiers : **77** ; sans : **5** (DIS, DLM, IBM, LPH, NRJ), dont **2** pas encore de comptes publiés car cotés après la dernière clôture relevée (LPH, NRJ).
- PER vide : **14** · P/B vide : **15** · RSI vide : **3**.
- Comparaison MS Screener, chiffre par chiffre : absent_ms **5208** · concordant **5977** · ecart **257** · ms_indique_non_publie **1457** · non_verifie **3780**.
- Écarts avec MS Screener sans arbitrage écrit : **0** sur 257.
- Dette nette, notre calcul face au chiffre de la société : **107** paires, dont **70** concordantes, **0** expliquées par le seul crédit-bail / location, **37** à expliquer à la main.

## 1. Couverture, société par société

Cases vides des états financiers, par cause : SO = sans objet (ex. dette nette d'une banque), IMG = dépôt en image ou texte illisible, ABS = document absent ou chiffre non imprimé, NR = non relevé, AUT = autre.

| Titre | États | Exercices | Semestres | PER | P/B | RSI | Conf. | SO | IMG | ABS | NR | AUT |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ADH | oui | 2016–2025 (10) | 8 | 29.5 | 1.48 | 40.1 | 5 | 8 |  | 14 | 9 | 37 |
| ADI | oui | 2016–2025 (10) | 8 | 16.8 | 1.73 | 40.5 | 4 |  |  | 59 | 19 | 17 |
| AFI | oui | 2016–2025 (10) | 8 | 11.5 | 1.94 | 54.9 | 2 | 80 |  | 16 |  | 54 |
| AFM | oui | 2016–2025 (10) | 7 | 15.2 | 17.05 | 31.7 | 2 | 8 |  | 13 | 36 | 46 |
| AGM | oui | 2018–2025 (8) | 4 | 18.0 | — | 47.2 | 2 | 8 |  | 29 | 34 | 128 |
| AKD | oui | 2022–2025 (4) | 4 | 29.2 | 4.86 | 36.5 | 5 | 8 |  | 150 |  | 19 |
| ALU | oui | 2016–2025 (10) | 8 | 11.8 | 3.38 | 46.6 | 2 | 28 |  | 16 |  | 67 |
| ARD | oui | 2017–2025 (9) | 8 | 10.8 | 1.02 | 42.6 | 5 | 8 | 4 | 20 | 4 | 51 |
| ATL | oui | 2016–2025 (10) | 8 | 13.8 | 2.67 | 39.4 | 5 | 98 |  | 18 | 2 | 18 |
| ATW | oui | 2016–2025 (10) | 8 | 13.4 | 1.92 | 47.6 | 5 | 18 |  | 37 | 5 |  |
| BAL | oui | 2016–2025 (10) | 8 | 23.7 | 2.65 | 51.4 | 2 | 24 |  | 28 |  | 82 |
| BCP | oui | 2016–2025 (10) | 8 | 10.2 | 1.28 | 34.8 | 5 | 26 |  | 4 | 8 |  |
| BMC | oui | 2017–2025 (9) | 8 | 14.6 | 1.06 | 65.5 | 0 | 26 | 11 |  | 17 | 1 |
| BOA | oui | 2016–2025 (10) | 8 | 9.9 | 1.19 | 27.3 | 5 | 26 |  | 5 | 9 |  |
| CAR | oui | 2016–2025 (10) | 7 | — | 0.55 | 37.1 | 2 | 80 |  | 20 |  | 54 |
| CASH | oui | 2023–2025 (3) | 2 | 18.6 | 6.24 | 36.0 | 5 | 26 |  | 151 | 2 |  |
| CDM | oui | 2016–2025 (10) | 8 | 10.5 | — | 48.7 | 5 | 26 | 5 | 4 | 5 |  |
| CFGB | oui | 2016–2025 (10) | 8 | 17.1 | 3.22 | 46.0 | 5 | 26 |  | 15 | 8 |  |
| CIH | oui | 2016–2025 (9) | 8 | 9.9 | — | 47.3 | 5 | 26 | 5 | 14 | 1 |  |
| CIM | oui | 2016–2025 (10) | 3 | 14.1 | 5.51 | 29.6 | 5 | 8 | 73 | 3 | 27 | 30 |
| CMGP | oui | 2023–2025 (3) | 2 | 14.9 | 1.48 | 29.8 | 4 | 8 |  | 167 | 9 | 34 |
| CMT | oui | 2016–2025 (10) | 7 | 21.6 | 6.12 | 61.2 | 5 | 8 | 14 | 2 | 45 | 36 |
| COL | oui | 2016–2025 (10) | 8 | 16.6 | 3.10 | 39.5 | 2 | 44 |  | 24 | 54 | 10 |
| CSR | oui | 2016–2025 (10) | 8 | 24.3 | 2.81 | 40.6 | 5 | 8 |  | 18 | 19 | 36 |
| CTM | oui | 2016–2025 (10) | 8 | 30.3 | 2.85 | 39.5 | 2 | 8 |  | 8 |  | 69 |
| DAR | oui | 2016–2025 (10) | 8 | 20.5 | 3.22 | 32.3 | 2 | 70 |  | 22 | 54 | 14 |
| DHO | oui | 2016–2025 (10) | 8 | 12.3 | 1.47 | 37.6 | 5 | 8 |  | 18 | 6 | 72 |
| DIS | **non** | — | — | — | — | — | 0 |  |  |  |  |  |
| DLM | **non** | — | — | — | — | — | 0 |  |  |  |  |  |
| DSW | oui | 2016–2025 (10) | 8 | 14.6 | 2.12 | 50.7 | 2 | 8 |  | 12 |  | 79 |
| DTT | oui | 2021–2025 (5) | 6 | 11.4 | 1.82 | 43.4 | 2 | 50 |  | 113 |  | 29 |
| ENK | oui | 2019–2025 (7) | 3 | en TND | — | 39.9 | 1 | 8 |  | 10 | 59 | 92 |
| EQD | oui | 2016–2025 (10) | 8 | 28.4 | 1.65 | 52.0 | 2 | 18 |  | 7 | 22 | 18 |
| FNB | oui | 2016–2025 (10) | 8 | 20.6 | 2.44 | 32.2 | 2 | 24 |  | 24 |  | 71 |
| GAZ | oui | 2016–2025 (10) | 8 | 16.1 | 3.85 | 46.5 | 2 | 8 |  | 16 | 55 | 24 |
| HAL | oui | 2016–2025 (9) | 4 | 24.6 | 2.15 | 46.2 | 2 | 22 | 46 | 12 | 30 |  |
| HPS | oui | 2016–2025 (10) | 8 | 19.6 | 4.64 | 37.7 | 5 | 8 |  | 13 | 57 | 40 |
| IAM | oui | 2016–2025 (10) | 7 | 15.0 | 4.12 | 59.5 | 5 |  |  | 59 | 9 | 5 |
| IBM | **non** | — | — | — | — | 38.3 | 1 |  |  |  |  |  |
| IMI | oui | 2016–2025 (10) | 8 | 19.2 | 1.01 | 45.8 | 2 | 8 |  | 13 | 27 | 65 |
| INV | oui | 2016–2025 (10) | 8 | — | 0.42 | 40.6 | 2 | 80 |  | 18 |  | 54 |
| JET | oui | 2017–2025 (9) | 8 | 21.3 | 3.04 | 30.6 | 5 | 6 | 29 | 17 | 27 |  |
| LBG | oui | 2023–2025 (3) | 2 | — | — | — | 1 | 8 |  | 197 |  | 11 |
| LBV (non coté) | oui | 2016–2025 (10) | 8 | — | — | — | — | 8 | 3 |  | 33 | 22 |
| LES | oui | 2016–2025 (10) | 8 | — | 4.13 | 32.7 | 2 | 8 |  | 18 | 9 | 21 |
| LHM | oui | 2016–2025 (10) | 7 | 17.4 | 2.99 | 41.2 | 5 |  |  | 89 | 16 | 18 |
| LPH | pas encore de comptes publiés (cotée le 25/11/2026) | — | — | — | — | 76.8 | 1 |  |  |  |  |  |
| M2M | oui | 2016–2025 (10) | 8 | 16.8 | 1.35 | 27.2 | 2 | 8 |  | 18 |  | 72 |
| MDP | oui | 2016–2025 (10) | 8 | 15.9 | — | 42.1 | 2 | 80 |  | 14 |  | 54 |
| MGL | oui | 2016–2025 (10) | 8 | 7.7 | — | 47.7 | 2 | 62 |  | 6 | 54 | 21 |
| MIC | oui | 2016–2025 (10) | 8 | 15.8 | 6.45 | 48.6 | 2 | 80 |  | 21 | 54 |  |
| MNG | oui | 2016–2025 (10) | 8 | 21.3 | 8.84 | 35.0 | 5 |  |  | 50 | 23 | 13 |
| MOX | oui | 2016–2025 (10) | 8 | 19.4 | 0.89 | 36.3 | 2 | 8 |  | 11 |  | 73 |
| MRL | oui | 2016–2025 (10) | 8 | 8.5 | 0.76 | 40.2 | 2 | 116 |  | 14 |  | 18 |
| MSA | oui | 2018–2025 (8) | 8 | 32.9 | 13.48 | 41.7 | 5 | 8 | 22 |  | 53 | 32 |
| MUT | oui | 2017–2025 (9) | 8 | 39.2 | 1.44 | 49.7 | 4 | 8 | 12 | 11 | 29 | 16 |
| NEJ | oui | 2016–2025 (10) | 7 | 21.2 | 4.44 | 76.0 | 2 | 52 | 11 |  | 35 | 18 |
| NRJ | pas encore de comptes publiés (cotée le 16/11/2026) | — | — | — | — | 61.5 | 1 |  |  |  |  |  |
| OUL | oui | 2016–2025 (10) | 8 | 23.5 | 3.01 | 54.3 | 2 | 8 |  | 19 | 58 | 20 |
| PPM | oui | 2016–2025 (7) | 8 | 35.1 | 2.40 | 54.4 | 2 | 80 |  | 28 | 72 | 40 |
| RDS | oui | 2019–2025 (7) | 5 | 236.0 | 1.12 | 39.8 | 5 | 8 | 39 |  | 47 | 48 |
| REB | oui | 2016–2025 (10) | 8 | 21.0 | 0.55 | 38.6 | 2 | 98 |  | 20 |  | 54 |
| RIS | oui | 2019–2025 (7) | 6 | 15.5 | 2.75 | 39.9 | 5 | 8 | 29 | 29 | 19 | 32 |
| S2M | oui | 2016–2025 (10) | 8 | 10.4 | 2.40 | 45.6 | 2 | 20 |  | 26 |  | 69 |
| SAF | oui | 2016–2025 (10) | 8 | — | — | 51.8 | 1 | 98 |  | 12 | 2 |  |
| SBS | oui | 2016–2025 (10) | 8 | 16.2 | 3.45 | 46.9 | 2 | 8 |  | 9 | 6 | 18 |
| SGTM | oui | 2023–2025 (3) | 2 | 23.2 | 9.13 | 36.3 | 5 | 8 |  | 167 | 5 | 4 |
| SLM | oui | 2016–2025 (10) | 8 | 12.8 | 1.46 | 36.7 | 2 | 80 |  | 20 | 48 | 18 |
| SMI | oui | 2016–2025 (9) | 8 | 9.3 | 2.99 | 13.5 | 5 | 75 |  | 21 | 41 | 51 |
| SNA | oui | 2016–2025 (10) | 8 | 20.2 | 3.46 | 48.1 | 5 | 8 |  | 10 | 10 | 54 |
| SNP | oui | 2016–2025 (10) | 8 | — | 1.36 | 52.2 | 2 | 8 |  | 16 |  | 90 |
| SOT | oui | 2018–2025 (8) | 7 | 29.0 | 4.50 | 44.0 | 2 | 8 | 44 | 4 | 10 | 20 |
| SRM | oui | 2019–2025 (7) | — | 47.5 | 0.75 | 29.9 | 2 | 68 | 102 |  | 26 | 29 |
| STK | oui | 2016–2025 (10) | 8 | — | — | 30.8 | 1 | 8 |  | 29 |  | 73 |
| STR | oui | 2016–2025 (10) | 8 | — | — | 27.2 | 1 | 80 |  | 21 |  | 54 |
| T2S | oui | 2023–2025 (3) | 2 | 22.4 | 2.93 | 34.8 | 5 | 2 |  | 184 | 4 | 25 |
| TGCC | oui | 2020–2025 (6) | 6 | 20.3 | 4.45 | 35.7 | 5 | 6 |  | 76 | 26 | 38 |
| TMA | oui | 2016–2025 (10) | 8 | 13.2 | 7.32 | 38.1 | 5 | 8 |  | 12 | 44 | 49 |
| TQA | oui | 2016–2025 (10) | 8 | 32.2 | 5.12 | 25.7 | 5 | 8 |  | 8 | 39 | 36 |
| UNI | oui | 2019–2025 (7) | 8 | 96.9 | 2.30 | 60.6 | 2 | 8 | 30 | 16 | 60 | 45 |
| VCNE | oui | 2024–2025 (2) | 3 | 18.0 | 2.25 | 37.3 | 4 | 8 |  | 159 | 1 | 5 |
| WAF | oui | 2016–2025 (10) | 6 | 15.8 | 1.16 | 42.5 | 4 | 98 |  | 66 |  | 1 |
| ZLD | oui | 2016–2025 (10) | 8 | 6.9 | 1.66 | 43.9 | 2 | 24 |  | 18 |  | 68 |

## 2. MS Screener — les écarts

Pour chaque titre : écarts, dont ceux où le dossier ne dit pas encore quel chiffre est juste.

| Titre | concordant | écart | dont sans arbitrage | absent chez MS | MS dit « non publié » | non vérifié |
|---|---|---|---|---|---|---|
| ADH | 0 | 0 | 0 | 0 | 0 | 270 |
| ADI | 138 | 1 | 0 | 46 | 13 | 38 |
| AFI | 79 | 0 | 0 | 175 | 0 | 16 |
| AFM | 108 | 14 | 0 | 28 | 40 | 43 |
| AGM | 40 | 0 | 0 | 18 | 107 | 64 |
| AKD | 0 | 0 | 0 | 0 | 0 | 93 |
| ALU | 121 | 8 | 0 | 119 | 0 | 22 |
| ARD | 146 | 0 | 0 | 105 | 16 | 3 |
| ATL | 109 | 0 | 0 | 25 | 33 | 13 |
| ATW | 156 | 0 | 0 | 16 | 8 | 18 |
| BAL | 56 | 5 | 0 | 198 | 0 | 11 |
| BCP | 175 | 0 | 0 | 7 | 7 | 1 |
| BMC | 159 | 0 | 0 | 20 | 17 | 20 |
| BOA | 175 | 1 | 0 | 6 | 2 | 6 |
| CAR | 27 | 18 | 0 | 198 | 0 | 27 |
| CASH | 0 | 0 | 0 | 0 | 0 | 37 |
| CDM | 158 | 0 | 0 | 21 | 3 | 8 |
| CFGB | 0 | 0 | 0 | 0 | 0 | 167 |
| CIH | 157 | 0 | 0 | 18 | 1 | 14 |
| CIM | 97 | 13 | 0 | 19 | 0 | 0 |
| CMGP | 0 | 0 | 0 | 0 | 0 | 52 |
| CMT | 0 | 0 | 0 | 0 | 0 | 165 |
| COL | 97 | 0 | 0 | 90 | 6 | 15 |
| CSR | 0 | 0 | 0 | 0 | 0 | 270 |
| CTM | 147 | 2 | 0 | 102 | 0 | 19 |
| DAR | 23 | 15 | 0 | 72 | 91 | 15 |
| DHO | 132 | 0 | 0 | 75 | 33 | 30 |
| DSW | 111 | 0 | 0 | 60 | 28 | 17 |
| DTT | 58 | 1 | 0 | 207 | 0 | 4 |
| ENK | 24 | 39 | 0 | 38 | 79 | 36 |
| EQD | 86 | 1 | 0 | 80 | 30 | 19 |
| FNB | 82 | 0 | 0 | 165 | 0 | 23 |
| GAZ | 134 | 0 | 0 | 22 | 8 | 3 |
| HAL | 92 | 2 | 0 | 26 | 47 | 56 |
| HPS | 118 | 0 | 0 | 88 | 34 | 30 |
| IAM | 148 | 15 | 0 | 62 | 0 | 26 |
| IMI | 109 | 6 | 0 | 128 | 0 | 27 |
| INV | 35 | 10 | 0 | 201 | 0 | 24 |
| JET | 114 | 0 | 0 | 13 | 50 | 39 |
| LBG | 23 | 0 | 0 | 246 | 0 | 1 |
| LBV | 128 | 1 | 0 | 10 | 52 | 32 |
| LES | 138 | 6 | 0 | 28 | 16 | 46 |
| LHM | 109 | 17 | 0 | 73 | 19 | 33 |
| M2M | 104 | 0 | 0 | 148 | 0 | 18 |
| MDP | 43 | 2 | 0 | 205 | 0 | 20 |
| MGL | 15 | 0 | 0 | 112 | 80 | 9 |
| MIC | 83 | 0 | 0 | 32 | 98 | 3 |
| MNG | 143 | 21 | 0 | 33 | 14 | 42 |
| MOX | 143 | 0 | 0 | 119 | 0 | 8 |
| MRL | 112 | 0 | 0 | 129 | 0 | 29 |
| MSA | 0 | 0 | 0 | 0 | 0 | 270 |
| MUT | 87 | 15 | 0 | 62 | 44 | 34 |
| NEJ | 44 | 0 | 0 | 113 | 8 | 51 |
| OUL | 116 | 0 | 0 | 49 | 34 | 17 |
| PPM | 48 | 0 | 0 | 2 | 124 | 42 |
| RDS | 0 | 0 | 0 | 0 | 0 | 128 |
| REB | 18 | 7 | 0 | 225 | 0 | 20 |
| RIS | 0 | 0 | 0 | 0 | 0 | 153 |
| S2M | 105 | 1 | 0 | 144 | 0 | 20 |
| SAF | 117 | 0 | 0 | 41 | 14 | 8 |
| SBS | 122 | 13 | 0 | 19 | 41 | 21 |
| SGTM | 0 | 0 | 0 | 0 | 0 | 38 |
| SLM | 41 | 0 | 0 | 63 | 92 | 20 |
| SMI | 0 | 0 | 0 | 0 | 0 | 82 |
| SNA | 0 | 0 | 0 | 0 | 0 | 188 |
| SNP | 126 | 0 | 0 | 104 | 0 | 40 |
| SOT | 0 | 0 | 0 | 0 | 0 | 184 |
| SRM | 0 | 0 | 0 | 0 | 0 | 45 |
| STK | 123 | 2 | 0 | 119 | 0 | 26 |
| STR | 77 | 1 | 0 | 167 | 0 | 25 |
| T2S | 45 | 7 | 0 | 208 | 4 | 6 |
| TGCC | 0 | 0 | 0 | 0 | 0 | 270 |
| TMA | 123 | 0 | 0 | 26 | 8 | 0 |
| TQA | 137 | 8 | 0 | 10 | 12 | 12 |
| UNI | 25 | 5 | 0 | 81 | 81 | 24 |
| VCNE | 0 | 0 | 0 | 0 | 0 | 50 |
| WAF | 91 | 0 | 0 | 14 | 63 | 12 |
| ZLD | 80 | 0 | 0 | 178 | 0 | 12 |

## 3. Dette nette — notre calcul face à la société

« Location retirée » : crédit-bail et dettes de location que notre formule soustrait ; si les réintégrer suffit à retrouver le chiffre de la société (à 1 % ou 2 MDH près), la cause est établie.

| Titre | Période | Notre calcul | Société | Écart | Location retirée | Cause | Pièce de la société |
|---|---|---|---|---|---|---|---|
| ADH | FY2021 | 4 448.2 | 4 400.0 | -48.2 | — | non expliqué automatiquement | Addoha_RFA_2021.pdf, p. 8 |
| ADI | H1-2026 | 1 628.1 | 1 179.0 | -449.1 | — | non expliqué automatiquement | ADI_RFS_S1_2026.pdf, p. 9 |
| AKD | FY2022 | 184.8 | 330.0 | 145.2 | — | non expliqué automatiquement | Akdital RFA 2022.pdf, p. 18 |
| AKD | FY2024 | 1 095.5 | 1 753.0 | 657.5 | — | non expliqué automatiquement | Akdital_RFA_2024.pdf, p. 21 |
| AKD | H1-2025 | 1 891.4 | 2 886.0 | 994.6 | — | non expliqué automatiquement | Akdital_RFS_S1_25.pdf, p. 4 |
| AKD | H1-2026 | 4 411.2 | 4 858.0 | 446.8 | — | non expliqué automatiquement | Akdital_RFS_S1_26.pdf, p. 5 |
| CMGP | FY2023 | 601.2 | 568.0 | -33.2 | — | non expliqué automatiquement | CMGP_RFA_2024.pdf, p. 24 |
| CMGP | FY2024 | 154.2 | 150.0 | -4.2 | — | non expliqué automatiquement | CMGP_RFA_2024.pdf, p. 24 |
| CTM | FY2025 | 309.5 | 335.0 | 25.5 | — | non expliqué automatiquement | CTM_RFA_2025.pdf, p. 6 |
| FNB | FY2019 | 124.8 | 135.0 | 10.2 | — | non expliqué automatiquement | Fenie_Brossette_2020.pdf, p. 1 |
| MNG | FY2018 | 2 683.2 | 2 792.0 | 108.8 | — | non expliqué automatiquement | Managem_RFA_2019.pdf, p. 16 |
| MNG | FY2019 | 4 454.9 | 4 164.0 | -290.9 | — | non expliqué automatiquement | Managem_RFA_2019.pdf, p. 16 |
| MNG | FY2020 | 5 739.4 | 5 503.0 | -236.4 | — | non expliqué automatiquement | Managem_RFA_2020.pdf, p. 32 |
| MUT | FY2018 | 268.4 | 263.6 | -4.8 | — | non expliqué automatiquement | Mutandis_2018_0.pdf, p. 1 |
| MUT | FY2020 | 429.3 | 422.8 | -6.5 | — | non expliqué automatiquement | Mutandis_RFA_2021_.pdf, p. 31 |
| MUT | FY2021 | 772.7 | 759.1 | -13.7 | — | non expliqué automatiquement | Mutandis_RFA_2021_.pdf, p. 31 |
| MUT | FY2022 | 814.3 | 802.2 | -12.1 | — | non expliqué automatiquement | Mutandis_RFA_2022.pdf, p. 32 |
| MUT | FY2023 | 1 224.5 | 1 201.5 | -22.9 | — | non expliqué automatiquement | Mutandis_RFA_2023.pdf, p. 39 |
| MUT | FY2024 | 995.7 | 851.0 | -144.8 | — | non expliqué automatiquement | Mutandis_RFA_2024.pdf, p. 43 |
| MUT | FY2025 | 989.2 | 828.0 | -161.2 | — | non expliqué automatiquement | Mutandis_RFA_2025.pdf, p. 17 |
| SGTM | FY2025 | -1 179.2 | 156.0 | 1 335.2 | — | non expliqué automatiquement | SGTM_RFS_S1_26.pdf, p. 5 |
| SGTM | H1-2026 | 326.9 | 2 400.0 | 2 073.1 | — | non expliqué automatiquement | SGTM_RFS_S1_26.pdf, p. 5 |
| SOT | FY2020 | 288.7 | 235.0 | -53.8 | — | non expliqué automatiquement | Sothema_RFA_2021.pdf, p. 159 |
| SOT | FY2021 | 135.5 | 126.9 | -8.6 | — | non expliqué automatiquement | Sothema_RFA_2021.pdf, p. 159 |
| SOT | FY2022 | 307.0 | 194.0 | -113.0 | — | non expliqué automatiquement | SOTHEMA_RFA_2022.pdf, p. 156 |
| SOT | FY2023 | 454.0 | 448.0 | -6.0 | — | non expliqué automatiquement | Sothema_RFA_2023.pdf, p. 156 |
| SOT | H1-2022 | 191.3 | 118.0 | -73.3 | — | non expliqué automatiquement | Sothema_S1_22_0.pdf, p. 2 |
| T2S | FY2023 | 496.0 | 546.9 | 50.8 | — | non expliqué automatiquement | T2S_IPO_DR_010_2026.pdf, p. 239 |
| T2S | FY2024 | 504.7 | 553.2 | 48.5 | — | non expliqué automatiquement | T2S_IPO_DR_010_2026.pdf, p. 239 |
| T2S | FY2025 | 164.8 | 222.3 | 57.5 | — | non expliqué automatiquement | T2S_IPO_DR_010_2026.pdf, p. 239 |
| T2S | H1-2026 | 794.3 | 781.3 | -13.0 | — | non expliqué automatiquement | T2S_Group_RFS_S1_26.pdf, p. 16 |
| TGCC | FY2024 | 794.0 | 673.0 | -121.0 | — | non expliqué automatiquement | TGCC_RFA_2024.pdf, p. 25 |
| TGCC | FY2025 | 782.8 | 554.0 | -228.8 | — | non expliqué automatiquement | TGCC_RFA_2025.pdf, p. 33 |
| TQA | FY2019 | 8 053.2 | 8 345.0 | 291.8 | — | non expliqué automatiquement | Taqa_RFA_2019_0.pdf, p. 30 |
| TQA | FY2023 | 6 786.7 | 5 522.0 | -1 264.7 | — | non expliqué automatiquement | Taqa_Morocco_RFA_2023.pdf, p. 15 |
| VCNE | H1-2025 | 225.9 | 157.0 | -68.9 | — | non expliqué automatiquement | Vicenne_RFS_S1_25.pdf, p. 4 |
| VCNE | H1-2026 | 227.5 | -211.0 | -438.5 | — | non expliqué automatiquement | Vicenne_RFS_S1_26_0.pdf, p. 4 |
| ADH | FY2019 | 5 208.3 | 5 200.0 | -8.3 | — | concordant | DPGA_RFA_2020.pdf, p. 9 |
| ADH | FY2020 | 4 772.7 | 4 800.0 | 27.3 | — | concordant | DPGA_RFA_2020.pdf, p. 9 |
| ADH | FY2022 | 4 631.1 | 4 600.0 | -31.1 | — | concordant | ADDOHA RFA 2022.pdf, p. 8 |
| ADH | FY2023 | 4 322.9 | 4 300.0 | -22.9 | — | concordant | Addoha_RFA_2023.pdf, p. 8 |
| ADH | FY2024 | 4 119.3 | 4 100.0 | -19.3 | — | concordant | Addoha_RFA_2024.pdf, p. 9 |
| ADH | FY2025 | 4 385.5 | 4 385.0 | -0.5 | — | concordant | Addoha_RFA_2025.pdf, p. 9 |
| AKD | FY2023 | 979.3 | 979.0 | -0.3 | — | concordant | Akdital_RFA_2023_0.pdf, p. 19 |
| ARD | FY2022 | 2 437.9 | 2 438.0 | 0.1 | — | concordant | Aradei Capital RFA 2022.pdf, p. 5 |
| ARD | FY2023 | 2 669.7 | 2 670.0 | 0.3 | — | concordant | Aradei_Capital_RFA_2023_0.pdf, p. 5 |
| ARD | FY2024 | 2 529.0 | 2 529.0 | 0.0 | — | concordant | Aradei_Capital_RFA_2024_0.pdf, p. 5 |
| ARD | FY2025 | 2 805.2 | 2 805.0 | -0.2 | — | concordant | Aradei_Capital_RFA_2025.pdf, p. 5 |
| ARD | H1-2025 | 2 844.9 | 2 845.0 | 0.1 | — | concordant | Aradei_Capital_RFS_S1_25.pdf, p. 3 |
| ARD | H1-2026 | 3 142.3 | 3 142.0 | -0.3 | — | concordant | CP_Aradei_Capital_RFS_S1_26.pdf, p. 2 |
| DTT | FY2023 | 139.5 | 139.5 | -0.0 | — | concordant | DISTY_RFA_2024.pdf, p. 10 |
| DTT | FY2024 | 95.4 | 95.4 | -0.0 | — | concordant | DISTY_RFA_2024.pdf, p. 10 |
| DTT | H1-2025 | 98.7 | 98.0 | -0.7 | — | concordant | Disty_RFS_S1_25.pdf, p. 4 |
| DTT | H1-2026 | 153.6 | 153.6 | -0.0 | — | concordant | Disty_technolgies_RFS_S1_26_0.pdf, p. 4 |
| FNB | FY2020 | 84.2 | 84.0 | -0.2 | — | concordant | Fenie_Brossette_2020.pdf, p. 1 |
| FNB | FY2022 | 46.5 | 47.0 | 0.5 | — | concordant | Fenie_Brossette_2022_CP_RFA_2022.pdf, p. 2 |
| FNB | FY2023 | 54.5 | 55.0 | 0.5 | — | concordant | Fenie_Brossette_2023.pdf, p. 2 |
| FNB | FY2024 | 67.7 | 68.0 | 0.3 | — | concordant | Fenie_Brossette_2024_CP_RFA_2024.pdf, p. 2 |
| FNB | FY2025 | 59.4 | 59.0 | -0.4 | — | concordant | Fenie_Brossette_RFA_2025_0.pdf, p. 4 |
| FNB | H1-2021 | 62.2 | 62.0 | -0.2 | — | concordant | Fénie_Brossette_S1_21.pdf, p. 2 |
| FNB | H1-2023 | 53.0 | 53.0 | 0.0 | — | concordant | Fenie_Brossette_S1_23.pdf, p. 1 |
| FNB | H1-2024 | 52.4 | 52.0 | -0.4 | — | concordant | Fenie_Brossette_S1_24.pdf, p. 2 |
| FNB | H1-2025 | 98.8 | 99.0 | 0.2 | — | concordant | Fenie_Brossette_S1_25.pdf, p. 2 |
| FNB | H1-2026 | 98.6 | 99.0 | 0.4 | — | concordant | Fenie_Brossette_S1_26.pdf, p. 2 |
| GAZ | FY2023 | 347.5 | 347.5 | 0.0 | — | concordant | AFG_RFA_2024.pdf, p. 132 |
| GAZ | FY2024 | 215.5 | 215.5 | 0.0 | — | concordant | AFG_RFA_2024.pdf, p. 132 |
| GAZ | FY2025 | 473.5 | 473.5 | 0.0 | — | concordant | AFG_RFA_2025.pdf, p. 133 |
| HAL | FY2023 | 3 136.4 | 3 136.4 | -0.0 | — | concordant | AutoHall_RFA_2024.pdf, p. 40 |
| HAL | FY2024 | 2 927.1 | 2 927.1 | -0.0 | — | concordant | AutoHall_RFA_2024.pdf, p. 40 |
| HAL | FY2025 | 3 122.4 | 3 122.4 | 0.0 | — | concordant | Auto_Hall_RFA_2025_1.pdf, p. 42 |
| IAM | FY2018 | 13 904.0 | 13 872.0 | -32.0 | — | concordant | IAM_RFA_2019.pdf, p. 9 |
| IAM | FY2019 | 17 443.0 | 17 350.0 | -93.0 | — | concordant | IAM_RFA_2019.pdf, p. 9 |
| IAM | FY2020 | 17 670.0 | 17 619.0 | -51.0 | — | concordant | Maroc_Telecom_doc_enregistrement_universel_2020.pdf, p. 142 |
| IAM | FY2021 | 14 420.0 | 14 397.0 | -23.0 | — | concordant | Maroc_Telecom_Document_Enregistrement_universel_2021.pdf, p. 142 |
| IAM | FY2022 | 16 373.0 | 16 355.0 | -18.0 | — | concordant | Maroc_Telecom_document_enregistrement_universel_2022.pdf, p. 142 |
| IAM | FY2023 | 16 395.0 | 16 367.0 | -28.0 | — | concordant | Maroc_Telecom_Document_enregistrement_universel_2023.pdf, p. 147 |
| IAM | FY2024 | 22 463.0 | 22 436.0 | -27.0 | — | concordant | Maroc_Teecom_Document_enregistrement_universel_2024.pdf, p. 157 |
| IAM | FY2025 | 17 637.0 | 17 610.0 | -27.0 | — | concordant | Maroc_Telecom_Document_enregistrement_universel_2025.pdf, p. 172 |
| IAM | H1-2026 | 18 223.0 | 18 194.0 | -29.0 | — | concordant | Maroc_Telecom_RFS_S1_26.pdf, p. 11 |
| LBG | FY2023 | 5 320.0 | 5 320.0 | 0.0 | — | concordant | Fusion_LBV_RH_034_2026.pdf, p. 320 |
| LBG | FY2024 | 6 005.0 | 6 006.0 | 1.0 | — | concordant | Fusion_LBV_RH_034_2026.pdf, p. 320 |
| LBG | FY2025 | 7 394.0 | 7 395.0 | 1.0 | — | concordant | Fusion_LBV_RH_034_2026.pdf, p. 320 |
| LBG | H1-2026 | 7 691.0 | 7 690.0 | -1.0 | — | concordant | Fusion_LBV_RH_034_2026.pdf, p. 365 |
| MSA | FY2021 | 1 027.6 | 1 027.6 | 0.0 | — | concordant | Marsa_Maroc_RFA_2022.pdf, p. 96 |
| MSA | FY2022 | 342.1 | 342.1 | 0.0 | — | concordant | Marsa_Maroc_RFA_2022.pdf, p. 96 |
| MSA | FY2023 | 24.4 | 24.4 | 0.0 | — | concordant | Marsa_Maroc_RFA_2023.pdf, p. 111 |
| MSA | FY2024 | -791.6 | -791.6 | 0.0 | — | concordant | Marsa_Maroc_RFA_2024.pdf, p. 118 |
| MSA | FY2025 | -752.6 | -752.6 | 0.0 | — | concordant | Marsa_RFA_2025.pdf, p. 129 |
| MUT | FY2017 | 495.6 | 491.7 | -4.0 | — | concordant | Mutandis_2018_0.pdf, p. 1 |
| MUT | FY2019 | 314.5 | 311.4 | -3.1 | — | concordant | Mutandis_RFA_2019.pdf, p. 17 |
| RIS | FY2019 | 1 459.5 | 1 459.5 | 0.0 | — | concordant | RISMA_RFA_2020.pdf, p. 44 |
| RIS | FY2020 | 1 532.8 | 1 532.8 | 0.0 | — | concordant | RISMA_RFA_2020.pdf, p. 44 |
| RIS | FY2021 | 1 790.1 | 1 790.1 | 0.0 | — | concordant | RISMA - RFA 2021.pdf, p. 39 |
| RIS | FY2022 | 1 445.7 | 1 445.7 | 0.0 | — | concordant | Risma_RFA_2022.pdf, p. 41 |
| RIS | FY2023 | 1 327.6 | 1 327.6 | 0.0 | — | concordant | Risma_RFA_2023.pdf, p. 47 |
| RIS | FY2024 | 1 085.7 | 1 085.7 | 0.0 | — | concordant | Risma_RFA_2024.pdf, p. 47 |
| RIS | FY2025 | 1 968.4 | 1 968.4 | -0.0 | — | concordant | Risma_RFA_2025.pdf, p. 45 |
| RIS | H1-2022 | 1 720.1 | 1 720.1 | 0.0 | — | concordant | Risma_RFS_juin_22.pdf, p. 11 |
| RIS | H1-2023 | 1 447.1 | 1 447.1 | -0.0 | — | concordant | RISMA_RFS_S1_23_0.pdf, p. 9 |
| RIS | H1-2024 | 1 178.0 | 1 178.0 | 0.0 | — | concordant | Risma_RFS_juin_2024.pdf, p. 9 |
| RIS | H1-2025 | 1 184.0 | 1 184.0 | 0.0 | — | concordant | Risma_RFS_S1_25.pdf, p. 9 |
| RIS | H1-2026 | 1 030.0 | 1 029.0 | -1.0 | — | concordant | Risma_RFS_S1_2026_0.pdf, p. 10 |
| SOT | FY2024 | 511.4 | 511.0 | -0.4 | — | concordant | Sothema_RFA_2024.pdf, p. 90 |
| SOT | FY2025 | 827.9 | 833.0 | 5.1 | — | concordant | Sothema_RFA_2025.pdf, p. 81 |
| SOT | H1-2024 | 487.4 | 487.0 | -0.4 | — | concordant | Sothema_RFS_juin_24.pdf, p. 29 |
| SOT | H1-2025 | 313.0 | 312.0 | -1.0 | — | concordant | Sothema_RFS_S1_25.pdf, p. 27 |
| SOT | H1-2026 | 684.7 | 685.0 | 0.3 | — | concordant | Sothema_RFS_S1_26.pdf, p. 31 |

### Nos deux calculs de dette nette, exercice 2025

La fiche « États financiers » et les ratios publiés (dette nette / EBITDA) calculent chacun la dette. Lignes où ils diffèrent de plus de 1 % ou 2 MDH :

| Titre | Ratios publiés | Fiche états financiers | Société |
|---|---|---|---|
| ADI | 1 361.5 | 1 785.9 | — |
| AKD | 3 370.9 | 3 972.6 | — |
| BAL | -5.6 | 1.2 | — |
| DAR | -365.7 | -38.4 | — |
| DSW | 208.6 | 237.3 | — |
| MNG | 10 933.2 | 12 641.1 | — |
| NEJ | 181.2 | 544.4 | — |
| SGTM | -84.5 | -1 179.2 | 156.0 |
| T2S | 222.3 | 164.8 | 222.3 |
| VCNE | -368.7 | 155.0 | — |
