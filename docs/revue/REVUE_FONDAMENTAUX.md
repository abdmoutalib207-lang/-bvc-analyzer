# Revue des fondamentaux — mesure du 2026-12-18

> Produit par `tools/revue_fondamentaux.py`, qui lit les fichiers du dépôt et ne modifie rien.
> MS Screener sert de comparaison, jamais de source : chaque chiffre retenu vient du document de la société.

## En bref

- Titres cotés dans data.json : **82** ; avec un dossier d'états financiers : **56** ; sans : **26** (AFI, ALU, BAL, CAR, COL, CTM, DIS, DLM, DTT, FNB, IBM, IMI, INV, LBG, LPH, M2M, MDP, MOX, MRL, NRJ, REB, S2M, SNP, STK, STR, ZLD).
- PER vide : **14** · P/B vide : **15** · RSI vide : **4**.
- Comparaison MS Screener, chiffre par chiffre : absent_ms **1841** · concordant **4171** · ecart **255** · ms_indique_non_publie **1451** · non_verifie **3353**.
- Dette nette, notre calcul face au chiffre de la société : **87** paires, dont **40** concordantes, **12** expliquées par le seul crédit-bail / location, **35** à expliquer à la main.

## 1. Couverture, société par société

Cases vides des états financiers, par cause : SO = sans objet (ex. dette nette d'une banque), IMG = dépôt en image ou texte illisible, ABS = document absent ou chiffre non imprimé, NR = non relevé, AUT = autre.

| Titre | États | Exercices | Semestres | PER | P/B | RSI | Conf. | SO | IMG | ABS | NR | AUT |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ADH | oui | 2016–2025 (10) | 8 | 30.2 | 1.51 | 44.7 | 5 | 8 |  | 14 | 9 | 37 |
| ADI | oui | 2016–2025 (10) | 8 | 16.4 | 1.69 | 32.6 | 4 |  |  | 59 | 19 | 17 |
| AFI | **non** | — | — | 11.3 | 1.92 | 43.9 | 2 |  |  |  |  |  |
| AFM | oui | 2016–2025 (10) | 7 | 15.7 | 17.61 | 44.3 | 2 | 8 |  | 13 | 36 | 46 |
| AGM | oui | 2018–2025 (8) | 4 | 18.0 | — | 47.2 | 2 | 8 |  | 29 | 34 | 128 |
| AKD | oui | 2022–2025 (4) | 4 | 29.1 | 4.84 | 34.8 | 5 | 8 |  | 150 |  | 19 |
| ALU | **non** | — | — | 11.9 | 3.39 | 47.5 | 2 |  |  |  |  |  |
| ARD | oui | 2017–2025 (9) | 8 | 10.9 | 1.03 | 46.3 | 5 | 8 | 4 | 20 | 4 | 51 |
| ATL | oui | 2016–2025 (10) | 8 | 13.8 | 2.67 | 39.4 | 5 | 98 |  | 18 | 2 | 18 |
| ATW | oui | 2016–2025 (10) | 8 | 13.4 | 1.91 | 44.9 | 5 | 18 |  | 37 | 5 |  |
| BAL | **non** | — | — | 23.7 | 2.65 | 51.4 | 2 |  |  |  |  |  |
| BCP | oui | 2016–2025 (10) | 8 | 10.3 | 1.30 | 40.2 | 5 | 26 |  | 4 | 8 |  |
| BMC | oui | 2017–2025 (9) | 8 | 14.6 | 1.06 | 65.5 | 0 | 26 | 11 |  | 17 | 1 |
| BOA | oui | 2016–2025 (10) | 8 | 10.0 | 1.20 | 30.9 | 5 | 26 |  | 5 | 9 |  |
| CAR | **non** | — | — | — | 0.57 | 42.8 | 2 |  |  |  |  |  |
| CASH | oui | 2023–2025 (3) | 2 | 18.5 | 6.21 | 32.7 | 5 | 26 |  | 151 | 2 |  |
| CDM | oui | 2016–2025 (10) | 8 | 10.4 | — | 43.9 | 5 | 26 | 5 | 4 | 5 |  |
| CFGB | oui | 2016–2025 (10) | 8 | 17.1 | 3.22 | 45.4 | 5 | 26 |  | 15 | 8 |  |
| CIH | oui | 2016–2025 (9) | 8 | 9.9 | — | 45.2 | 5 | 26 | 5 | 14 | 1 |  |
| CIM | oui | 2016–2025 (10) | 3 | 14.2 | 5.55 | 30.9 | 5 | 8 | 73 | 3 | 27 | 30 |
| CMGP | oui | 2023–2025 (3) | 2 | 14.9 | 1.48 | 28.6 | 4 | 8 |  | 167 | 9 | 34 |
| CMT | oui | 2016–2025 (10) | 7 | 21.4 | 6.06 | 60.2 | 5 | 8 | 14 | 2 | 45 | 36 |
| COL | **non** | — | — | 16.6 | 3.10 | 38.2 | 2 |  |  |  |  |  |
| CSR | oui | 2016–2025 (10) | 8 | 24.3 | 2.80 | 38.7 | 5 | 8 |  | 18 | 19 | 36 |
| CTM | **non** | — | — | 30.7 | 2.88 | 42.6 | 2 |  |  |  |  |  |
| DAR | oui | 2016–2025 (10) | 8 | 20.5 | 3.22 | 32.3 | 2 | 70 |  | 22 | 54 | 14 |
| DHO | oui | 2016–2025 (10) | 8 | 12.3 | 1.47 | 37.6 | 5 | 8 |  | 18 | 6 | 72 |
| DIS | **non** | — | — | — | — | — | 0 |  |  |  |  |  |
| DLM | **non** | — | — | — | — | — | 0 |  |  |  |  |  |
| DSW | oui | 2016–2025 (10) | 8 | 14.1 | 2.05 | 35.7 | 2 | 8 |  | 12 |  | 79 |
| DTT | **non** | — | — | 11.4 | 1.82 | 42.9 | 2 |  |  |  |  |  |
| ENK | oui | 2019–2025 (7) | 3 | — | — | 34.2 | 1 | 8 |  | 10 | 59 | 92 |
| EQD | oui | 2016–2025 (10) | 8 | 28.4 | 1.65 | 52.0 | 2 | 18 |  | 7 | 22 | 18 |
| FNB | **non** | — | — | 20.1 | 2.38 | 22.4 | 5 |  |  |  |  |  |
| GAZ | oui | 2016–2025 (10) | 8 | 16.4 | 3.92 | 50.7 | 5 | 8 |  | 16 | 55 | 24 |
| HAL | oui | 2016–2025 (9) | 4 | 24.5 | 2.13 | 43.4 | 2 | 22 | 46 | 12 | 30 |  |
| HPS | oui | 2016–2025 (10) | 8 | 19.7 | 4.68 | 38.8 | 5 | 8 |  | 13 | 57 | 40 |
| IAM | oui | 2016–2025 (10) | 7 | 14.3 | 3.95 | 45.9 | 5 |  |  | 59 | 9 | 5 |
| IBM | **non** | — | — | — | — | 38.3 | 1 |  |  |  |  |  |
| IMI | **non** | — | — | 19.3 | 1.02 | 52.0 | 2 |  |  |  |  |  |
| INV | **non** | — | — | — | 0.42 | 39.2 | 2 |  |  |  |  |  |
| JET | oui | 2017–2025 (9) | 8 | 21.8 | 3.10 | 34.0 | 5 | 6 | 29 | 17 | 27 |  |
| LBG | **non** | — | — | — | — | — | 1 |  |  |  |  |  |
| LBV (non coté) | oui | 2016–2025 (10) | 8 | — | — | — | — | 8 | 3 |  | 33 | 22 |
| LES | oui | 2016–2025 (10) | 8 | — | 4.13 | 32.7 | 2 | 8 |  | 18 | 9 | 21 |
| LHM | oui | 2016–2025 (10) | 7 | 17.6 | 3.02 | 43.7 | 5 |  |  | 89 | 16 | 18 |
| LPH | **non** | — | — | — | — | — | 1 |  |  |  |  |  |
| M2M | **non** | — | — | 18.9 | 1.52 | 42.5 | 2 |  |  |  |  |  |
| MDP | **non** | — | — | 17.1 | — | 53.1 | 2 |  |  |  |  |  |
| MGL | oui | 2016–2025 (10) | 8 | 7.7 | — | 48.2 | 2 | 62 |  | 6 | 54 | 21 |
| MIC | oui | 2016–2025 (10) | 8 | 15.3 | 6.28 | 39.1 | 2 | 80 |  | 21 | 54 |  |
| MNG | oui | 2016–2025 (10) | 8 | 21.6 | 8.96 | 36.4 | 5 |  |  | 50 | 23 | 13 |
| MOX | **non** | — | — | 19.1 | 0.87 | 29.4 | 2 |  |  |  |  |  |
| MRL | **non** | — | — | 9.0 | 0.81 | 47.4 | 2 |  |  |  |  |  |
| MSA | oui | 2018–2025 (8) | 8 | 33.1 | 13.55 | 42.7 | 5 | 8 | 22 |  | 53 | 32 |
| MUT | oui | 2017–2025 (9) | 8 | 38.6 | 1.42 | 45.2 | 4 | 8 | 12 | 11 | 29 | 16 |
| NEJ | oui | 2016–2025 (10) | 7 | 21.2 | 4.44 | 76.0 | 2 | 52 | 11 |  | 35 | 18 |
| NRJ | **non** | — | — | — | — | 60.4 | 1 |  |  |  |  |  |
| OUL | oui | 2016–2025 (10) | 8 | 25.0 | 3.20 | 61.9 | 2 | 8 |  | 19 | 58 | 20 |
| PPM | oui | 2016–2025 (7) | 8 | 36.2 | 2.48 | 61.2 | 2 | 80 |  | 28 | 72 | 40 |
| RDS | oui | 2019–2025 (7) | 5 | 235.3 | 1.12 | 38.2 | 5 | 8 | 39 |  | 47 | 48 |
| REB | **non** | — | — | 21.8 | 0.57 | 40.2 | 2 |  |  |  |  |  |
| RIS | oui | 2019–2025 (7) | 6 | 15.4 | 2.72 | 33.9 | 5 | 8 | 29 | 29 | 19 | 32 |
| S2M | **non** | — | — | 9.5 | 2.20 | 32.0 | 2 |  |  |  |  |  |
| SAF | oui | 2016–2025 (10) | 8 | — | — | 51.8 | 1 | 98 |  | 12 | 2 |  |
| SBS | oui | 2016–2025 (10) | 8 | 15.6 | 3.33 | 40.3 | 2 | 8 |  | 9 | 6 | 18 |
| SGTM | oui | 2023–2025 (3) | 2 | 24.2 | 9.53 | 45.7 | 5 | 8 |  | 167 | 5 | 4 |
| SLM | oui | 2016–2025 (10) | 8 | 12.8 | 1.46 | 36.7 | 2 | 80 |  | 20 | 48 | 18 |
| SMI | oui | 2016–2025 (9) | 8 | 9.7 | 3.10 | 14.8 | 5 | 75 |  | 21 | 41 | 51 |
| SNA | oui | 2016–2025 (10) | 8 | 20.3 | 3.49 | 51.1 | 5 | 8 |  | 10 | 10 | 54 |
| SNP | **non** | — | — | — | 1.32 | 46.2 | 2 |  |  |  |  |  |
| SOT | oui | 2018–2025 (8) | 7 | 29.1 | 4.52 | 45.3 | 2 | 8 | 44 | 4 | 10 | 20 |
| SRM | oui | 2019–2025 (7) | — | 47.8 | 0.75 | 30.9 | 2 | 68 | 102 |  | 26 | 29 |
| STK | **non** | — | — | — | — | 27.0 | 1 |  |  |  |  |  |
| STR | **non** | — | — | — | — | 26.6 | 1 |  |  |  |  |  |
| T2S | oui | 2023–2025 (3) | 2 | 22.0 | 2.88 | 28.9 | 5 | 2 |  | 184 | 4 | 25 |
| TGCC | oui | 2020–2025 (6) | 6 | 20.8 | 4.55 | 40.3 | 5 | 6 |  | 76 | 26 | 38 |
| TMA | oui | 2016–2025 (10) | 8 | 13.1 | 7.24 | 35.2 | 5 | 8 |  | 12 | 44 | 49 |
| TQA | oui | 2016–2025 (10) | 8 | 32.8 | 5.21 | 27.6 | 5 | 8 |  | 8 | 39 | 36 |
| UNI | oui | 2019–2025 (7) | 8 | 98.2 | 2.33 | 63.9 | 2 | 8 | 30 | 16 | 60 | 45 |
| VCNE | oui | 2024–2025 (2) | 3 | 17.8 | 2.23 | 33.8 | 4 | 8 |  | 159 | 1 | 5 |
| WAF | oui | 2016–2025 (10) | 6 | 15.8 | 1.16 | 42.5 | 5 | 98 |  | 66 |  | 1 |
| ZLD | **non** | — | — | 7.2 | 1.73 | 48.0 | 2 |  |  |  |  |  |

## 2. MS Screener — les écarts

Pour chaque titre : écarts, dont ceux où le dossier ne dit pas encore quel chiffre est juste.

| Titre | concordant | écart | dont sans arbitrage | absent chez MS | MS dit « non publié » | non vérifié |
|---|---|---|---|---|---|---|
| ADH | 0 | 0 | 0 | 0 | 0 | 270 |
| ADI | 138 | 1 | 0 | 46 | 13 | 38 |
| AFM | 107 | 15 | 15 | 28 | 40 | 43 |
| AGM | 36 | 4 | 4 | 18 | 107 | 64 |
| AKD | 0 | 0 | 0 | 0 | 0 | 93 |
| ARD | 134 | 12 | 0 | 105 | 16 | 3 |
| ATL | 109 | 0 | 0 | 25 | 33 | 13 |
| ATW | 156 | 0 | 0 | 16 | 8 | 18 |
| BCP | 175 | 0 | 0 | 7 | 7 | 1 |
| BMC | 159 | 0 | 0 | 20 | 17 | 20 |
| BOA | 175 | 1 | 0 | 6 | 2 | 6 |
| CASH | 0 | 0 | 0 | 0 | 0 | 37 |
| CDM | 158 | 0 | 0 | 21 | 3 | 8 |
| CFGB | 0 | 0 | 0 | 0 | 0 | 167 |
| CIH | 157 | 0 | 0 | 18 | 1 | 14 |
| CIM | 97 | 13 | 0 | 19 | 0 | 0 |
| CMGP | 0 | 0 | 0 | 0 | 0 | 52 |
| CMT | 0 | 0 | 0 | 0 | 0 | 165 |
| CSR | 0 | 0 | 0 | 0 | 0 | 270 |
| DAR | 23 | 15 | 15 | 72 | 91 | 15 |
| DHO | 120 | 12 | 0 | 75 | 33 | 30 |
| DSW | 111 | 0 | 0 | 60 | 28 | 17 |
| ENK | 24 | 39 | 39 | 38 | 79 | 36 |
| EQD | 86 | 1 | 0 | 80 | 30 | 19 |
| GAZ | 130 | 4 | 0 | 22 | 8 | 3 |
| HAL | 92 | 2 | 0 | 26 | 47 | 56 |
| HPS | 117 | 1 | 0 | 88 | 34 | 30 |
| IAM | 148 | 15 | 0 | 62 | 0 | 26 |
| JET | 114 | 0 | 0 | 13 | 50 | 39 |
| LBV | 128 | 1 | 0 | 10 | 52 | 32 |
| LES | 138 | 16 | 0 | 28 | 16 | 36 |
| LHM | 109 | 17 | 0 | 73 | 19 | 33 |
| MGL | 15 | 0 | 0 | 112 | 80 | 9 |
| MIC | 83 | 0 | 0 | 32 | 98 | 3 |
| MNG | 143 | 21 | 0 | 33 | 14 | 42 |
| MSA | 0 | 0 | 0 | 0 | 0 | 270 |
| MUT | 87 | 19 | 19 | 62 | 44 | 30 |
| NEJ | 44 | 0 | 0 | 113 | 8 | 51 |
| OUL | 116 | 0 | 0 | 49 | 34 | 17 |
| PPM | 48 | 0 | 0 | 2 | 124 | 42 |
| RDS | 0 | 0 | 0 | 0 | 0 | 128 |
| RIS | 0 | 0 | 0 | 0 | 0 | 153 |
| SAF | 117 | 0 | 0 | 41 | 14 | 8 |
| SBS | 122 | 13 | 0 | 19 | 41 | 21 |
| SGTM | 0 | 0 | 0 | 0 | 0 | 38 |
| SLM | 41 | 0 | 0 | 63 | 92 | 20 |
| SMI | 0 | 0 | 0 | 0 | 0 | 82 |
| SNA | 0 | 0 | 0 | 0 | 0 | 188 |
| SOT | 0 | 0 | 0 | 0 | 0 | 184 |
| SRM | 0 | 0 | 0 | 0 | 0 | 45 |
| T2S | 45 | 7 | 0 | 208 | 4 | 6 |
| TGCC | 0 | 0 | 0 | 0 | 0 | 270 |
| TMA | 116 | 7 | 0 | 26 | 8 | 0 |
| TQA | 137 | 14 | 0 | 10 | 12 | 6 |
| UNI | 25 | 5 | 5 | 81 | 81 | 24 |
| VCNE | 0 | 0 | 0 | 0 | 0 | 50 |
| WAF | 91 | 0 | 0 | 14 | 63 | 12 |

Écarts sans arbitrage écrit (97) : AFM dette_nette FY2018 ; AFM dette_nette FY2019 ; AFM dette_nette FY2020 ; AFM dette_nette FY2021 ; AFM dette_nette FY2022 ; AFM dette_nette FY2023 ; AFM dette_nette FY2024 ; AFM dette_nette FY2025 ; AFM resultat_exploitation H1-2020 ; AFM resultat_exploitation H1-2023 ; AFM dette_nette H1-2023 ; AFM resultat_exploitation H1-2024 ; AFM dette_nette H1-2024 ; AFM dette_nette H1-2025 ; AFM dette_nette H1-2026 ; AGM dette_nette FY2019 ; AGM dette_nette FY2020 ; AGM dette_nette FY2021 ; AGM dette_nette FY2022 ; DAR dette_nette FY2016 ; DAR dette_nette FY2017 ; DAR resultat_exploitation FY2020 ; DAR capitaux_propres_part_groupe FY2022 ; DAR resultat_exploitation FY2023 ; DAR resultat_net_ensemble FY2023 ; DAR capitaux_propres_part_groupe FY2023 ; DAR chiffre_affaires FY2024 ; DAR resultat_exploitation FY2024 ; DAR resultat_net_ensemble FY2024 ; DAR capitaux_propres_part_groupe FY2024 ; DAR chiffre_affaires FY2025 ; DAR resultat_exploitation FY2025 ; DAR resultat_net_ensemble FY2025 ; DAR capitaux_propres_part_groupe FY2025 ; ENK resultat_exploitation FY2019 ; ENK resultat_net_ensemble FY2019 ; ENK resultat_net_part_groupe FY2019 ; ENK capitaux_propres_part_groupe FY2019 ; ENK flux_exploitation FY2019 ; ENK dette_nette FY2019 ; ENK resultat_exploitation FY2020 ; ENK resultat_net_ensemble FY2020 ; ENK resultat_net_part_groupe FY2020 ; ENK capitaux_propres_part_groupe FY2020 ; ENK flux_exploitation FY2020 ; ENK dette_nette FY2020 ; ENK resultat_exploitation FY2021 ; ENK resultat_net_ensemble FY2021 ; ENK resultat_net_part_groupe FY2021 ; ENK flux_exploitation FY2021 ; ENK flux_investissement FY2021 ; ENK dette_nette FY2021 ; ENK resultat_exploitation FY2022 ; ENK resultat_net_ensemble FY2022 ; ENK resultat_net_part_groupe FY2022 ; ENK capitaux_propres_part_groupe FY2022 ; ENK flux_exploitation FY2022 ; ENK dette_nette FY2022 ; ENK resultat_exploitation FY2023 ; ENK resultat_net_ensemble FY2023 ; ENK resultat_net_part_groupe FY2023 ; ENK capitaux_propres_part_groupe FY2023 ; ENK flux_exploitation FY2023 ; ENK flux_investissement FY2023 ; ENK dette_nette FY2023 ; ENK resultat_exploitation FY2024 ; ENK resultat_net_ensemble FY2024 ; ENK resultat_net_part_groupe FY2024 ; ENK capitaux_propres_part_groupe FY2024 ; ENK flux_exploitation FY2024 ; ENK flux_investissement FY2024 ; ENK dette_nette FY2024 ; ENK resultat_exploitation FY2025 ; MUT ebe FY2018 ; MUT resultat_exploitation FY2018 ; MUT resultat_net_ensemble FY2018 ; MUT resultat_net_part_groupe FY2018 ; MUT dette_nette FY2018 ; MUT ebe FY2019 ; MUT dette_nette FY2019 ; MUT ebe FY2020 ; MUT dette_nette FY2020 ; MUT ebe FY2021 ; MUT dette_nette FY2021 ; MUT ebe FY2022 ; MUT dette_nette FY2022 ; MUT ebe FY2023 ; MUT ebe FY2024 ; MUT ebe FY2025 ; MUT resultat_exploitation H1-2020 ; MUT resultat_exploitation H1-2021 ; MUT resultat_exploitation H1-2024 ; UNI resultat_exploitation FY2019 ; UNI resultat_exploitation FY2022 ; UNI resultat_exploitation FY2023 ; UNI resultat_exploitation FY2024 ; UNI resultat_exploitation FY2025.

## 3. Dette nette — notre calcul face à la société

« Location retirée » : crédit-bail et dettes de location que notre formule soustrait ; si les réintégrer suffit à retrouver le chiffre de la société (à 1 % ou 2 MDH près), la cause est établie.

| Titre | Période | Notre calcul | Société | Écart | Location retirée | Cause | Pièce de la société |
|---|---|---|---|---|---|---|---|
| ADH | FY2021 | 4 448.2 | 4 400.0 | -48.2 | — | non expliqué automatiquement | Addoha_RFA_2021.pdf, p. 8 |
| ADI | H1-2026 | 1 628.1 | 1 179.0 | -449.1 | — | non expliqué automatiquement | ADI_RFS_S1_2026.pdf, p. 9 |
| AKD | FY2022 | 53.9 | 330.0 | 276.1 | 130.9 | non expliqué automatiquement | Akdital RFA 2022.pdf, p. 18 |
| AKD | FY2023 | 787.6 | 979.0 | 191.4 | 191.7 | crédit-bail / location : retirés par notre formule, comptés par la société | Akdital_RFA_2023_0.pdf, p. 19 |
| AKD | FY2024 | 827.5 | 1 753.0 | 925.5 | 268.0 | non expliqué automatiquement | Akdital_RFA_2024.pdf, p. 21 |
| AKD | H1-2025 | 1 585.1 | 2 886.0 | 1 300.9 | 306.3 | non expliqué automatiquement | Akdital_RFS_S1_25.pdf, p. 4 |
| AKD | H1-2026 | 4 121.6 | 4 858.0 | 736.4 | 289.6 | non expliqué automatiquement | Akdital_RFS_S1_26.pdf, p. 5 |
| ARD | FY2022 | 2 256.9 | 2 438.0 | 181.1 | 181.0 | crédit-bail / location : retirés par notre formule, comptés par la société | Aradei Capital RFA 2022.pdf, p. 5 |
| ARD | FY2023 | 2 506.9 | 2 670.0 | 163.1 | 162.9 | crédit-bail / location : retirés par notre formule, comptés par la société | Aradei_Capital_RFA_2023_0.pdf, p. 5 |
| ARD | FY2024 | 2 384.6 | 2 529.0 | 144.4 | 144.4 | crédit-bail / location : retirés par notre formule, comptés par la société | Aradei_Capital_RFA_2024_0.pdf, p. 5 |
| ARD | FY2025 | 2 682.1 | 2 805.0 | 122.9 | 123.1 | crédit-bail / location : retirés par notre formule, comptés par la société | Aradei_Capital_RFA_2025.pdf, p. 5 |
| ARD | H1-2025 | 2 710.9 | 2 845.0 | 134.1 | 134.1 | crédit-bail / location : retirés par notre formule, comptés par la société | Aradei_Capital_RFS_S1_25.pdf, p. 3 |
| CMGP | FY2023 | 544.6 | 568.0 | 23.4 | 56.7 | non expliqué automatiquement | CMGP_RFA_2024.pdf, p. 24 |
| CMGP | FY2024 | 110.9 | 150.0 | 39.1 | 43.3 | non expliqué automatiquement | CMGP_RFA_2024.pdf, p. 24 |
| GAZ | FY2023 | -61.4 | 347.5 | 408.9 | 408.9 | crédit-bail / location : retirés par notre formule, comptés par la société | AFG_RFA_2024.pdf, p. 132 |
| GAZ | FY2024 | -357.3 | 215.5 | 572.9 | 572.9 | crédit-bail / location : retirés par notre formule, comptés par la société | AFG_RFA_2024.pdf, p. 132 |
| GAZ | FY2025 | -127.6 | 473.5 | 601.2 | 601.2 | crédit-bail / location : retirés par notre formule, comptés par la société | AFG_RFA_2025.pdf, p. 133 |
| MNG | FY2018 | 2 683.2 | 2 792.0 | 108.8 | — | non expliqué automatiquement | Managem_RFA_2019.pdf, p. 16 |
| MNG | FY2019 | 4 454.9 | 4 164.0 | -290.9 | — | non expliqué automatiquement | Managem_RFA_2019.pdf, p. 16 |
| MNG | FY2020 | 5 739.4 | 5 503.0 | -236.4 | — | non expliqué automatiquement | Managem_RFA_2020.pdf, p. 32 |
| MUT | FY2018 | 268.4 | 263.6 | -4.8 | — | non expliqué automatiquement | Mutandis_2018_0.pdf, p. 1 |
| MUT | FY2019 | 252.4 | 311.4 | 58.9 | 62.0 | crédit-bail / location : retirés par notre formule, comptés par la société | Mutandis_RFA_2019.pdf, p. 17 |
| MUT | FY2020 | 366.0 | 422.8 | 56.9 | 63.3 | non expliqué automatiquement | Mutandis_RFA_2021_.pdf, p. 31 |
| MUT | FY2021 | 715.8 | 759.1 | 43.3 | 56.9 | non expliqué automatiquement | Mutandis_RFA_2021_.pdf, p. 31 |
| MUT | FY2022 | 739.5 | 802.2 | 62.7 | 74.8 | non expliqué automatiquement | Mutandis_RFA_2022.pdf, p. 32 |
| MUT | FY2023 | 1 224.5 | 1 201.5 | -22.9 | — | non expliqué automatiquement | Mutandis_RFA_2023.pdf, p. 39 |
| MUT | FY2024 | 995.7 | 851.0 | -144.8 | — | non expliqué automatiquement | Mutandis_RFA_2024.pdf, p. 43 |
| MUT | FY2025 | 989.2 | 828.0 | -161.2 | — | non expliqué automatiquement | Mutandis_RFA_2025.pdf, p. 17 |
| SGTM | FY2025 | -1 179.2 | 156.0 | 1 335.2 | — | non expliqué automatiquement | SGTM_RFS_S1_26.pdf, p. 5 |
| SGTM | H1-2026 | 326.9 | 2 400.0 | 2 073.1 | — | non expliqué automatiquement | SGTM_RFS_S1_26.pdf, p. 5 |
| SOT | FY2020 | 278.0 | 235.0 | -43.0 | 10.7 | non expliqué automatiquement | Sothema_RFA_2021.pdf, p. 159 |
| SOT | FY2021 | 120.6 | 126.9 | 6.4 | 15.0 | non expliqué automatiquement | Sothema_RFA_2021.pdf, p. 159 |
| SOT | FY2022 | 294.3 | 194.0 | -100.3 | 12.7 | non expliqué automatiquement | SOTHEMA_RFA_2022.pdf, p. 156 |
| SOT | FY2023 | 441.0 | 448.0 | 7.0 | 13.0 | non expliqué automatiquement | Sothema_RFA_2023.pdf, p. 156 |
| SOT | FY2024 | 442.0 | 511.0 | 69.0 | 69.4 | crédit-bail / location : retirés par notre formule, comptés par la société | Sothema_RFA_2024.pdf, p. 90 |
| SOT | FY2025 | 760.6 | 833.0 | 72.4 | 67.3 | crédit-bail / location : retirés par notre formule, comptés par la société | Sothema_RFA_2025.pdf, p. 81 |
| SOT | H1-2022 | 191.3 | 118.0 | -73.3 | — | non expliqué automatiquement | Sothema_S1_22_0.pdf, p. 2 |
| T2S | FY2023 | 496.0 | 546.9 | 50.8 | — | non expliqué automatiquement | T2S_IPO_DR_010_2026.pdf, p. 239 |
| T2S | FY2024 | 504.7 | 553.2 | 48.5 | — | non expliqué automatiquement | T2S_IPO_DR_010_2026.pdf, p. 239 |
| T2S | FY2025 | 164.8 | 222.3 | 57.5 | — | non expliqué automatiquement | T2S_IPO_DR_010_2026.pdf, p. 239 |
| T2S | H1-2026 | 794.3 | 781.3 | -13.0 | — | non expliqué automatiquement | T2S_Group_RFS_S1_26.pdf, p. 16 |
| TGCC | FY2024 | 485.9 | 673.0 | 187.1 | 308.2 | non expliqué automatiquement | TGCC_RFA_2024.pdf, p. 25 |
| TGCC | FY2025 | 11.5 | 554.0 | 542.5 | 771.2 | non expliqué automatiquement | TGCC_RFA_2025.pdf, p. 33 |
| TQA | FY2019 | 8 053.2 | 8 345.0 | 291.8 | — | non expliqué automatiquement | Taqa_RFA_2019_0.pdf, p. 30 |
| TQA | FY2023 | 6 758.3 | 5 522.0 | -1 236.3 | 28.4 | non expliqué automatiquement | Taqa_Morocco_RFA_2023.pdf, p. 15 |
| VCNE | H1-2025 | 225.9 | 157.0 | -68.9 | — | non expliqué automatiquement | Vicenne_RFS_S1_25.pdf, p. 4 |
| VCNE | H1-2026 | 227.5 | -211.0 | -438.5 | — | non expliqué automatiquement | Vicenne_RFS_S1_26_0.pdf, p. 4 |
| ADH | FY2019 | 5 208.3 | 5 200.0 | -8.3 | — | concordant | DPGA_RFA_2020.pdf, p. 9 |
| ADH | FY2020 | 4 772.7 | 4 800.0 | 27.3 | — | concordant | DPGA_RFA_2020.pdf, p. 9 |
| ADH | FY2022 | 4 631.1 | 4 600.0 | -31.1 | — | concordant | ADDOHA RFA 2022.pdf, p. 8 |
| ADH | FY2023 | 4 322.9 | 4 300.0 | -22.9 | — | concordant | Addoha_RFA_2023.pdf, p. 8 |
| ADH | FY2024 | 4 119.3 | 4 100.0 | -19.3 | — | concordant | Addoha_RFA_2024.pdf, p. 9 |
| ADH | FY2025 | 4 385.5 | 4 385.0 | -0.5 | — | concordant | Addoha_RFA_2025.pdf, p. 9 |
| ARD | H1-2026 | 3 142.3 | 3 142.0 | -0.3 | — | concordant | CP_Aradei_Capital_RFS_S1_26.pdf, p. 2 |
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
| MSA | FY2021 | 1 027.6 | 1 027.6 | 0.0 | — | concordant | Marsa_Maroc_RFA_2022.pdf, p. 96 |
| MSA | FY2022 | 342.1 | 342.1 | 0.0 | — | concordant | Marsa_Maroc_RFA_2022.pdf, p. 96 |
| MSA | FY2023 | 24.4 | 24.4 | 0.0 | — | concordant | Marsa_Maroc_RFA_2023.pdf, p. 111 |
| MSA | FY2024 | -791.6 | -791.6 | 0.0 | — | concordant | Marsa_Maroc_RFA_2024.pdf, p. 118 |
| MSA | FY2025 | -752.6 | -752.6 | 0.0 | — | concordant | Marsa_RFA_2025.pdf, p. 129 |
| MUT | FY2017 | 495.6 | 491.7 | -4.0 | — | concordant | Mutandis_2018_0.pdf, p. 1 |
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
| SOT | H1-2024 | 487.4 | 487.0 | -0.4 | — | concordant | Sothema_RFS_juin_24.pdf, p. 29 |
| SOT | H1-2025 | 313.0 | 312.0 | -1.0 | — | concordant | Sothema_RFS_S1_25.pdf, p. 27 |
| SOT | H1-2026 | 684.7 | 685.0 | 0.3 | — | concordant | Sothema_RFS_S1_26.pdf, p. 31 |

### Nos deux calculs de dette nette, exercice 2025

La fiche « États financiers » et les ratios publiés (dette nette / EBITDA) calculent chacun la dette. Lignes où ils diffèrent de plus de 1 % ou 2 MDH :

| Titre | Ratios publiés | Fiche états financiers | Société |
|---|---|---|---|
| ADI | 1 361.5 | 1 785.9 | — |
| AKD | 3 370.9 | 3 676.4 | — |
| ARD | 2 805.2 | 2 682.1 | 2 805.0 |
| CMGP | 54.1 | 15.8 | — |
| DAR | -365.7 | -38.4 | — |
| DHO | -341.1 | -388.6 | — |
| DSW | 208.6 | 237.3 | — |
| GAZ | 473.5 | -127.6 | 473.5 |
| HPS | 196.0 | 166.2 | — |
| LES | 4.0 | -290.0 | — |
| MNG | 10 933.2 | 12 641.1 | — |
| NEJ | 181.2 | 544.4 | — |
| SGTM | -84.5 | -1 179.2 | 156.0 |
| SNA | -397.4 | -491.6 | — |
| SOT | 827.9 | 760.6 | 833.0 |
| T2S | 222.3 | 164.8 | 222.3 |
| TGCC | 782.8 | 11.5 | 554.0 |
| TMA | -288.6 | -904.9 | — |
| VCNE | -368.7 | 155.0 | — |
