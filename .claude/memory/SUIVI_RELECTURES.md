# Suivi des relectures — les agents progressent-ils ?

Ouvert le 02/12/2026 à la demande d'Abd Moutalib. Une ligne par lot relu. Le
but : mesurer si le taux d'erreur du travail des agents baisse, et savoir
quand une relecture peut être allégée. Seuls des chiffres comptés sur les
rapports de relecture sont inscrits (R12).

« Relevé » = un chiffre lu de travers. « Décision » = un vide déclaré à tort,
une note non ouverte, une définition fausse, un motif inexact.

| Lot | Titres | Cellules tirées (lecteur / relecteur) | Erreurs de relevé | Erreurs de décision corrigées | Nature |
|---|---|---|---|---|---|
| 9 | T2S, DHO, ARD, HPS | 56 / 40 | 0 | 3 | 2 dettes nettes (crédit-bail chiffré dans une note non ouverte), 1 texte (nominal HPS) |
| 10 | SBS, EQD, HAL, JET | 56 / 40 | 0 | 5 | 1 total sur ligne décalée (JET 2017), 1 erreur de signe de l'émetteur prise pour un reclassement (HAL 2024), 1 définition de dette nette (HAL), 2 cellules laissées vides à tort (EQD 2019) |
| 11 | OUL, MUT, UNI, PPM | 56 / 40 | 0 | 7 | 2 exercices déclarés « sans dépôt » à tort (MUT 2017-2018), 2 réserves incomplètes (MUT), 3 motifs ou citations inexacts (UNI) |
| 12 | DSW, AGM, ENK, SLM | 56 / 40 | 4 (une seule cause : dividendes ENK à trois décimales ×1000) | 17 | ENK 13 (4 flux d'investissement, 5 nombres d'actions, dette nette 2023 et capitaux propres S1 2021 vides à tort, résultat d'exploitation 2024 pro forma au lieu de l'origine, motif S1 2024) ; AGM 2 ; DSW 1 (dividende exceptionnel oublié) ; SLM 1 |

**Lecture au 02/12/2026.** Sur 120 cellules tirées par les relecteurs, 0 erreur
de lecture. Les erreurs sont toutes des décisions, et leur nombre n'a pas
baissé d'un lot à l'autre (3, 5, 7 — sur trois lots seulement, dont la
difficulté varie). Rien ne permet encore d'alléger la relecture. La mémoire par
agent (`.claude/memory/agents/`) est en place depuis cette date : c'est sur les
lots suivants qu'on verra si elle fait baisser la colonne « décision ».

| 13 | MIC, AFM, MGL, DAR | 56 / 40 | 3 (1 dans le tirage : MGL H1-2026 colonne 31/12 ; 2 hors tirage par recalcul : MIC H1-2024 colonne 31/12, AFM FY2024 ligne décalée de l'émetteur) | 9 | dividendes MGL (définition de l'état C3, 7 cellules), 9 dividendes DAR vides ou « non proposés » à tort, 10 nombres d'actions MGL au motif faux, 3 cellules MGL H1-2023, réserve de flux MGL incomplète, motif MGL FY2017, base consolidée DAR, date de la division AFM, réserve dividendes en exploitation AFM |
| T3-C | 24 titres (DSW … REB) | 72 / 71 | 0 | 5 | citation PPM mêlant deux lignes ; réserves manquantes sur trois incohérences d'émetteur (ENK, BAL, ALU 2025) ; note ZLD 233/234 à motiver |
| T3-A | 24 titres (MNG … LES) | 72 / 72 (+15 image) | 0 | 4 (8 cellules) | TGCC produit d'exploitation rangé en CA ; MNG note fausse ; BOA 2 variations non recoupées sans note ; LES comparatif ≠ origine sans réserve |
| T3-A | 24 titres (MNG … LES) | 72 / 72 (+15 image) | 0 | 4 (8 cellules) | TGCC produit d'exploitation rangé en CA ; MNG note fausse ; BOA 2 variations non recoupées sans note ; LES comparatif ≠ origine sans réserve |
