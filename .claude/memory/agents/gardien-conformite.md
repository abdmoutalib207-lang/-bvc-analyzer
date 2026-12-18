# Mémoire de l'agent `gardien-conformite`

Lue en entier au DÉBUT de chaque mission ; complétée à la FIN de chaque mission
(voir la section « Apprendre de son travail » de `.claude/agents/gardien-conformite.md`).
Une entrée = une date, ce qui a coûté, la règle pour la prochaine fois.
Aucun chiffre non mesuré, aucune donnée personnelle.


## 17/12/2026 — relecture de l'étude sur huit introductions en bourse (page HTML, lecture seule)

- Piège : une grande partie du texte (tableaux, sources, limites) est générée par du JavaScript. Extraire le texte
  visible ne suffit pas ; lire aussi les données et les chaînes du script, sinon on rate les sources et les mentions.
- Relevé : « acheteur » / « acheter en bourse » et une phrase à valeur de prévision au futur (« elle cotera sous le
  plafond ») dans une section sur une souscription encore ouverte ; une règle de droit (plafond de 80 % pour des
  actions) citée sans texte officiel dans les sources ; collatéral du courtier présenté comme « relevé sur pièce »
  alors qu'il vient de notifications d'application.
- Règle : pour toute page sur une opération en cours, chercher d'abord les phrases au futur et les verbes d'action,
  puis exiger la date de lecture et la source de chaque donnée tierce non publique. Aucune donnée personnelle trouvée ;
  polices Google externes (adresse IP du lecteur transmise) à signaler.

## 18/12/2026 — dossier public MASI et introductions (lien partagé)
Sur une page de partage public : chercher d'abord l'avertissement du bas caché dans une section repliée, puis tout ce qui touche une opération en cours (calcul maison présenté comme fait de la note, comparaison qui se lit comme un signal, consigne au souscripteur). Vérifier que chaque note d'opération citée a son lien. Une section qui explique comment souscrire avec une garantie en titres se lit comme un mode d'emploi du levier : la réduire aux faits des notes et au rappel « revient à s'endetter ». Ne pas partager une page qui parle d'une offre au public avant sa clôture.
