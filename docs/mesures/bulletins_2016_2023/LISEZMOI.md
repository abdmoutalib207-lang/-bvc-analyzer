# Bulletins de la cote 2016-2023 : mesures à 60 séances

Mesure seule, rien n'est branché au moteur ni au site. Les bulletins (PDF) et les cours lus restent
hors du dépôt : la Bourse interdit de les republier. Seuls des comptes et des pourcentages sont ici.

- `lire.py` lit un bulletin ; `cache.py` les lit tous ; `controle.py` compare chaque volume au total imprimé.
- `mesurer.py` : règles fixées avant les résultats (en-tête du fichier), sortie `resultats.json`.
- `ecart_ic.py` : écart avec l'ensemble des titres, ajouté après la première lecture ; sortie `ecarts.txt`.
- `verif.py` : relecture indépendante des définitions sur 4 000 tirages.

Les PDF se placent dans le dossier donné par la variable `BULLETINS` (sous-dossier `pdf/`).
