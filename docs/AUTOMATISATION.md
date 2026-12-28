# Registre d'automatisation

Une ligne par tâche répétitive. État : manuel, assisté (préparé puis relu) ou automatique.

| Tâche | Fréquence | État | Contrôle qui la surveille | Prochain pas |
|---|---|---|---|---|
| Cours, indicateurs, score | 4 passages par séance | automatique | garde avant publication, contrôle du soir | — |
| Ratios refaits depuis leur formule | chaque passage | automatique (bloque) | `tests/test_regles_donnees.py` | — |
| MASI = veille × (1 + variation) | chaque soir | automatique (alerte) | `pipeline/verifier_seance.py` | veille lue à la source, puis blocage |
| Variation et référence du jour = nos bougies | chaque passage | bloquant (titre écarté, 3 au plus) | `tools/audit_chaine.py::controler_variation` | compter les vraies et fausses alertes |
| 83 clôtures et MASI contre le bulletin de la cote (Bourse) | chaque soir | automatique (alerte dès le premier écart, ou si un bulletin manque encore à la séance suivante) | `pipeline/controle_clotures.py`, contrôle du soir | quantités échangées par titre, lues au même bulletin |
| Montant échangé ÷ quantité dans le plus bas / plus haut | chaque soir | automatique (alerte) | idem | — |
| Limites de cotation gardées après la clôture | chaque passage | automatique, même séance seulement | `tests/test_limites_de_cotation.py` | — |
| Rattachement des actualités | chaque collecte | automatique | `tests/test_rattachement_actualites.py` | — |
| Date des dettes dans les alertes | chaque passage | automatique | `tests/test_dette_recente.py` | — |
| Relevé des nouveaux comptes | chaque soir | assisté (PR jamais fusionnée seule) | contre-lecture | — |
| Reprise après une limite d'usage | toutes les 2 h pendant une mission | automatique | la tâche est supprimée en fin de mission | — |
| PER après une augmentation de capital ou une introduction | chaque passage | automatique, registre rempli sur pièce | `tests/test_per_capital_actuel.py`, garde avant publication | — |
| Taux de la Fed, de la BCE, à 10 ans américain, bons du Trésor marocains | une fois par jour | automatique, dernière valeur gardée et datée si la source est muette | `tests/test_taux_officiels.py`, alerte sur la page après 7 jours sans lecture | — |
| Taux directeur de Bank Al-Maghrib | après chaque réunion du Conseil (4 par an) | manuel : une entrée dans `datasets/taux_maroc.json` | alerte sur la page et « en retard » dans l'état du service dès le lendemain d'une réunion | — |
| Erreurs avalées dans le code | chaque PR | automatique (bloque) | `tests/test_erreurs_visibles.py` | — |
