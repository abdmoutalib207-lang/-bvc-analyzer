# L'équipe BVC Analyzer — qui fait quoi, et dans quel ordre

Treize agents permanents (quatre recrutés le 19/11/2026 pour la feuille de
route `docs/FEUILLE_DE_ROUTE_9_SUR_10.md`). Chacun a un périmètre **exclusif** : deux agents ne
décident jamais de la même chose. C'est ce qui évite les avis contradictoires
et les corrections qui se marchent dessus.

| Agent | Décide de | Ne décide jamais de |
|---|---|---|
| `gardien-donnees` | publier ou refuser un jeu de données | comment corriger le code |
| `veilleur-sources` | l'état de santé des sources | l'écriture du pipeline |
| `relecteur-pipeline` | la conformité d'un diff aux règles R1–R11 | le contenu fonctionnel |
| `ingenieur-tests` | ce qui est vérifié automatiquement | les règles métier elles-mêmes |
| `quant-backtest` | la mesure de performance | la modification du scoring (R8) |
| `lecteur-comptes` | le chiffre lu dans un dépôt AMMC, avec sa page | la note qui en découle (R8), la fusion |
| `verificateur-finance` | le verdict sur un chiffre ou un ratio : relevé, calcul, définition adaptée au métier | la correction elle-même, la note |
| `chercheur-pieces` | quelle pièce source établit un chiffre (URL, page, période, unité, périmètre, citation) ; la question IR à poser, sans l'envoyer | la règle de calcul, l'intégration dans `faits_financiers.json`, la note |
| `designer-vitrine` | ce qui s'affiche et comment (lisibilité, téléphone) | le moteur, les données, la note |
| `collecteur-publications` | ce qui a été publié (AMMC, Bourse) et dans quel registre cela entre, sur pièce | la lecture détaillée des comptes, la fusion |
| `operateur-production` | l'état du service : à jour ou non, depuis quand, pourquoi | la correction du moteur |
| `gardien-conformite` | ce qui expose le projet hors du code (vie privée, droits, documents publiés, vocabulaire) | la décision juridique, réservée à Abd Moutalib |
| `auditeur-interne` | la note hebdomadaire sur les sept axes de l'audit externe | toute correction (indépendance) |

## Les deux séquences qui structurent le travail

**Séquence « je change du code »**
```
développement → relecteur-pipeline → ingenieur-tests → gardien-donnees → commit
```
Le relecteur vérifie les règles, l'ingénieur vérifie que le filet couvre le
changement, le gardien vérifie qu'aucune donnée ne régresse. **Aucun commit
touchant le moteur ne part sans ces trois avis.**

**Séquence « quelque chose ne va pas en production »**
```
veilleur-sources (est-ce la source ?) → gardien-donnees (qu'est-ce qui a bougé ?)
   → relecteur-pipeline (est-ce nous ?)
```
Toujours dans cet ordre : la cause la plus fréquente est extérieure. Chercher le
bug chez soi d'abord fait perdre des heures.

## Les trois règles de coopération

**1. Un chiffre, ou rien.** Aucun agent ne rend un verdict sans la mesure qui le
porte. « Ça a l'air bon » n'est pas un rapport.

**2. Personne ne corrige hors de son périmètre.** Un agent qui repère un
problème chez un autre le **signale** et passe la main. Le gardien ne réécrit
pas le pipeline ; le veilleur ne modifie pas le parseur.

**3. Tout incident nouveau va dans la mémoire.** `.claude/memory/ERRORS.md` pour
une erreur commise (avec sa cause et son signal), `LEARNINGS.md` pour un fait
durable. Un incident non écrit sera refait — le projet en a la preuve : le piège
`IDB_TICKER_MAP` était documenté et a quand même été retombé dedans.

## Comment l'équipe apprend — 30/09/2026

⚠️ **Un agent n'apprend rien tout seul.** Il repart de zéro à chaque session ;
ce qui persiste est ce qui est ÉCRIT. « Auto-apprentissage » veut donc dire
une boucle, et elle a trois sorties obligatoires :

1. **Une erreur commise** → `.claude/memory/ERRORS.md` (cause + signal).
2. **Une erreur qui peut revenir** → un **test** qui la rattrape. Une leçon
   que seule la mémoire porte sera oubliée ; un test, non.
3. **Un piège propre au métier d'un agent** → une ligne dans SA définition
   (section « Pièges déjà rencontrés »). Une correction d'Abd Moutalib sur une
   PR en est un, par définition.
4. **Une décision d'Abd Moutalib** → une ligne dans `.claude/memory/DECISIONS.md`
   (date, ses mots, PR). Et la façon de travailler elle-même — du relevé sur
   pièce au compte rendu — est écrite une fois pour tous dans
   `docs/METHODE_DE_TRAVAIL.md`, que chaque agent lit avant d'agir (20/12/2026).

Et une chose que la boucle n'automatise pas : **fusionner et publier**. La
détection, la lecture et la préparation s'automatisent ; la décision reste
humaine (consigne permanente, et R8 pour tout ce qui touche la note).

## Ce qui tourne sans personne

| Quoi | Où | Quand |
|---|---|---|
| Collecte des cours et des dépôts AMMC | `update_bvc.yml` | 4 passages par jour ouvré |
| Contrôle de la séance échue (12 contrôles) | `verifier_seance.yml` | 19h32, échec = courriel |
| File des comptes déposés à lire | `verifier_seance.yml`, résumé du run | idem, jamais bloquant |
| Tests + compilation du terminal | `tests.yml` | chaque push |
| Déploiement | GitHub Pages | à chaque fusion sur `main` |
| Collecte des publications AMMC + Bourse → registres (PR) | `collecteur-publications`, tâche planifiée | chaque matin ouvré |
| Lecture des comptes déposés → PR, jamais de fusion | `lecteur-comptes` + `verificateur-finance`, tâche planifiée | 20h17 chaque jour ouvré |
| Rédaction du briefing de clôture | tâche planifiée | 23h40 chaque jour ouvré |
| Auto-audit des sept axes | `auditeur-interne`, tâche planifiée | chaque samedi |

## Priorité actuelle (28/08/2026)

L'ordre de la feuille de route est **délibéré** :

1. `ingenieur-tests` — le filet d'abord. 0 test aujourd'hui ; sans lui, aucun
   refactoring n'est raisonnable et aucune garantie n'est vérifiable.
2. ~~`analyste-nlp`~~ — étape abandonnée. Le pilier NLP a été ramené à un
   poids nul le 25/09/2026, puis supprimé avec le corpus les 28-29/10/2026
   (décision d'Abd Moutalib, PR #312, #314, #316) ; l'agent est retiré.
3. `quant-backtest` — rendre la performance visible. C'est ce qui fait passer de
   « joli » à « crédible ».

`gardien-donnees`, `veilleur-sources` et `relecteur-pipeline` tournent en
continu, dès maintenant : ils protègent l'existant pendant que les trois autres
construisent.

## Feuille de route en cours — 19/11/2026

La référence est `docs/FEUILLE_DE_ROUTE_9_SUR_10.md` : objectif 9/10 au
prochain audit externe, phases, critères de fin, décisions. Chaque agent y
retrouve ses lots ; un lot fini se coche dans la colonne « État ».
