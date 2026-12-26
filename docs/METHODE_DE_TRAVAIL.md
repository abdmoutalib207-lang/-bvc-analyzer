# Méthode de travail — BVC Analyzer

> Demandée par Abd Moutalib le 19/12/2026 : « tous ceux qui travaillent sur ce
> moteur doivent apprendre au fur et à mesure notre travail, comme une seule
> équipe ; tout le monde doit savoir ce qu'il fait et comment il le fait, dans
> les règles de l'art ». Accord sur la mise en place le 20/12/2026.
>
> **À lire avant d'agir** par toute session et par chacun des treize agents
> (`.claude/agents/`), avec le journal `.claude/memory/DECISIONS.md`.
> Ce qui n'est écrit qu'ici s'oublie ; un test garde le renvoi
> (`tests/test_methode_partagee.py`).

## Le cycle d'un lot, dans cet ordre

1. **Lire avant d'écrire.** `EN_COURS.md`, `DECISIONS.md`, puis les fichiers
   touchés. Établir l'état réel (R12) : ce qui est mesuré, pas ce qu'on croit.
2. **Proposer, puis attendre la décision.** Quand un choix appartient au
   métier (traiter Sanlam avant fusion, la règle de change d'Ennakl…), on
   propose deux ou trois options courtes avec leurs conséquences, et une
   recommandation. On ne tranche pas à la place d'Abd Moutalib.
3. **Chaque chiffre a sa pièce.** Document officiel (AMMC, émetteur, Bourse de
   Casablanca, BCT…), page, unité d'origine, date. Un chiffre introuvable
   reste **vide avec sa raison** ; il n'est jamais estimé ni recopié d'un
   agrégateur. MS Screener / MASI Screener servent de **comparaison**, jamais
   de source, et ne sont jamais republiés.
4. **Mieux vaut « n.s. » motivé qu'un chiffre trompeur.** Un ratio qui
   mêlerait deux périmètres, deux monnaies ou deux référentiels comptables
   s'affiche « n.s. » ou « — », et l'explication au toucher dit pourquoi
   (Sanlam avant fusion, LBG après conversion).
5. **Le Score ne bouge pas en passant (R8).** Un nouveau chiffre va dans un
   champ que le Score ne lit pas ; l'y faire entrer est une décision à part,
   mesurée.
6. **Une petite PR par sujet.** Un objectif, un diff relisible, des tests
   nouveaux qui gardent la décision (« ce que ces tests gardent » en tête du
   fichier). Une PR qui dépend d'une autre le dit en première ligne.
7. **Prouver avant de pousser.** Tests ciblés, puis la suite complète ;
   compilation du terminal si la vitrine change ; contrôle dans un vrai
   navigateur à 390 px (zéro erreur console), sur le titre concerné ET sur un
   titre témoin qui ne doit pas changer.
8. **Rendre compte en trois parties.** *Fait* (avec chiffres avant/après et
   sources), *non trouvé* (avec les sources consultées), *questions* pour
   Abd Moutalib. Des phrases simples, en français.
9. **Fusionner seulement sur accord écrit.** Un « oui » dont on ne voit pas à
   quoi il répond n'approuve rien : on redemande. Pas de fusion ni de passage
   du moteur entre 15h30 et 16h00 (Casablanca).
10. **Consigner.** La décision va dans `DECISIONS.md` (date, ses mots, PR) ;
    une erreur dans `ERRORS.md` ; une erreur qui peut revenir devient un test ;
    un piège propre à un agent va dans sa définition.

## À chaque nouvelle publication de comptes

> Demande de Noureddine le 20/12/2026 : « adopter cette méthode de collecte et
> de contrôle pour les prochaines publications et résultats financiers
> officiels des sociétés, à chaque nouvelle publication ». Accord le même jour.
> Garde-fou : `tests/test_publications_a_venir.py` (périodes clôturant après
> le 30/06/2026).

Le collecteur repère la publication (dépôt AMMC, communiqué de l'émetteur,
avis de la Bourse) ; elle est ensuite traitée en six étapes, dans cet ordre :

1. **Relever** chaque chiffre dans `datasets/etats_financiers/<TICKER>.json` :
   document, page, citation, unité de la pièce, périmètre, statut (skill
   `releve-etats-financiers`). Un chiffre introuvable reste vide avec sa raison.
2. **Comparer à MS Screener APRÈS la lecture**, jamais avant : chaque cellule
   porte son `controle_ms`, et chaque écart son arbitrage pièce en main (quel
   chiffre est juste, et pourquoi).
3. **Dette nette : celle que la société publie, jamais la nôtre** (décision du
   24/12/2026, qui remplace celle du 20/12). `dette_nette_publiee` porte le
   montant imprimé, son document, sa page, et `definition_emetteur` : les mots
   de la société sur ce qu'elle y compte (note de bas de page, glossaire,
   tableau). « Trésorerie nette » seule n'est pas une dette nette. La société
   n'en publie pas : la case reste vide et le dit. **Aucune soustraction de
   notre part**, ni sur la fiche, ni dans les ratios.
4. **Expliquer tout écart de plus de 1 %**, avec MS Screener comme avec le
   chiffre de la société, dans la cellule.
5. **Régénérer et relire** : `python3 pipeline/etats_publies.py`, puis
   `python3 pipeline/ratios_financiers.py` ; tests ciblés puis suite complète ;
   contre-vérification à l'aveugle par `verificateur-finance` (au moins 12
   cellules, graine écrite).
6. **Livrer une petite PR** par société avec le compte rendu fait / non
   trouvé / questions. La fusion attend l'accord écrit (étape 9 du cycle).

Les tâches programmées qui collectent ou lisent les comptes suivent cette
section ; elles ouvrent une PR et **ne fusionnent jamais**.

## Apprendre, mémoriser, automatiser

> Consigne d'Abd Moutalib du 26/12/2026 : « il doit apprendre de notre travail
> lui et son équipe, et mémoriser nos chantiers en progressant a chaque fois à
> fin que tous deviennent automatisés ».

1. **Avant un lot** : l'agent lit sa mémoire et les seules entrées d'`ERRORS.md`
   et de `LEARNINGS.md` qui touchent les fichiers du lot.
2. **Avant de clore le lot** : trois lignes au plus par leçon (ce qui a coûté,
   la cause, la règle). Erreur → `ERRORS.md` ; fait durable → `LEARNINGS.md` ;
   savoir-faire → mémoire de l'agent ; décision → `DECISIONS.md`.
3. **Première fois** : une note. **Deuxième fois** : un test, un script ou un
   skill. **Geste stable et contrôlé** : une tâche automatique.
4. Toute automatisation a son test, sa source, sa date et une alerte qui ne
   dépend pas de ce qu'elle surveille. Dans le doute, elle s'arrête et le dit.
5. Les normes propres à chaque société restent ; les points réservés à Abd
   Moutalib (score, PER, prévisions, fusions) le restent aussi.

Le tableau des tâches : `docs/AUTOMATISATION.md`.

## Les interdits permanents (rappel)

Jamais de clé ni de jeton demandé ; jamais de TLS désactivé ; pas de rétro-
ingénierie d'IDBourse ; `ISIN_MAP` seulement complété pour une nouvelle
cotation (R2) ; opérations sur titres constatées sur pièce (R11) ; pas de
réécriture d'historique hors de ses propres branches ; aucune donnée
personnelle ; CLAUDE.md ne change pas sans accord.
