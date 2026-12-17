# Mémoire de l'agent `relecteur-pipeline`

Lue en entier au DÉBUT de chaque mission ; complétée à la FIN de chaque mission
(voir la section « Apprendre de son travail » de `.claude/agents/relecteur-pipeline.md`).
Une entrée = une date, ce qui a coûté, la règle pour la prochaine fois.
Aucun chiffre non mesuré, aucune donnée personnelle.

## 08/12/2026 — PR #397 (LBV → LBG, bascule par la date)
Ce qui a coûté : le node_modules fourni n'avait pas @babel/standalone (dossier vide), ~20 min perdues ; et la branche avait 46 commits de retard sur main avec un conflit non signalé.
Règles :
1. Avant tout test : mergeable_state et essai de fusion dans une copie ; ne jamais tester une branche seule quand main a avancé.
2. Vérifier `ls node_modules/@babel/standalone` avant de lancer quoi que ce soit (version épinglée dans compiler_terminal.js).
3. Ne pas toucher l'environnement d'une suite en cours.
4. Pour une bascule par la date : rejouer un run complet hors réseau à la date de bascule, source servant puis ne servant pas. C'est ce qui a montré que le cours d'admission n'entrait dans aucun calcul de variation (R9), que le plafond ±20 % court jusqu'au lundi 21/12 et que le Score sort NON_CALCULABLE.
5. Recalculer le jour de la semaine de toute date citée dans une PR.

## 17/12/2026 — T2S ajoutée au registre INTRODUCTIONS (diff non commité)
Ce qui a coûté : rien d'important ; `data.json` est `{"tickers": [liste de dicts à clé "symbol"]}`, pas un dict par ticker — une requête a échoué avant que je le voie.
Règles :
1. Pour une entrée de registre rétroactive : lister TOUS les consommateurs (grep des fonctions dérivées, pas seulement du dict), puis comparer la sortie avant/après (git stash) à des dates dans et hors fenêtre. Ici : plafond 10 → 20 % seulement du 27/07 au 03/08, inchangé après.
2. Vérifier la branche « titre déjà au relevé » : `_actions_introduction` rend None si le ticker est dans ACTIONS_OPERATEUR, donc la capitalisation ne bouge pas.
3. Le PDF de la pièce n'est pas dans le dépôt (seul index.json l'est) : le sha256 ne se recontrôle que contre l'index, pas contre le fichier.
