# Notes du terminal — commentaires déplacés hors du bloc JSX

Déplacés le 19/12/2026 (lot 2) pour rendre de la place sous le seuil de Babel
(`tests/test_seuil_babel.py`) sans perdre leur contenu. Chaque section est citée
dans `terminal.src.html` par une ligne « Note : docs/NOTES_TERMINAL.md § N ».

## § 1 — ⚠️ SUPPORTS ET RÉSISTANCES — DES FAITS DATÉS, 21/10/2026.

(ligne 1095 de terminal.src.html avant le déplacement)

```text
 ⚠️ SUPPORTS ET RÉSISTANCES — DES FAITS DATÉS, 21/10/2026.
   Avant : sommets et creux pris sur TOUTES les séances, sans compter les
   contacts. Or 15 % des séances de pipeline/candles/ ont un volume nul
   (8 588 sur 58 334, relevé du 21/10), et 8 581 d'entre elles sont plates
   (o=h=l=c) : un jour sans échange, ou une séance reconstituée depuis la
   seule clôture du bulletin. Leur « plus-bas » n'a jamais été atteint par
   personne, et il fabriquait des creux.
   Désormais :
   · seules les séances COTÉES (volume > 0) font les sommets et les creux, et
     la fenêtre de 3 séances de chaque côté se compte en séances cotées ;
     les autres restent dessinées. La bougie du jour reconstituée depuis le
     dernier cours (`live`) est écartée aussi : ses extrêmes sont déduits.
     Une séance plate AVEC volume est un vrai échange à prix unique : gardée.
   · un CONTACT est un ÉPISODE : des séances cotées CONSÉCUTIVES dont la
     fourchette bas–haut passe à moins de SR_TOL du niveau n'en font qu'un —
     une séance sans échange au milieu ne le coupe pas. ⚠️ Compter par séance
     donnait « touché 19 fois » sur 57 séances pour IAM : les voisines d'un
     sommet tombent presque toujours dans la tolérance, et la fréquence
     affichée était fausse.
   · le RÔLE se lit sur la clôture de la séance cotée qui PRÉCÈDE l'épisode :
     au-dessus du niveau, le cours arrive par-dessus (rôle de support) ;
     en dessous, par-dessous (rôle de résistance). TENU = dans le bon rôle,
     la clôture de fin d'épisode reste du même côté (au niveau compris). Un
     contact dans l'autre rôle n'est ni tenu ni cassé : compté à part. Sans
     séance précédente dans la fenêtre, ou clôture pile au niveau : rôle
     indéterminé, compté à part aussi. `roles` range les contacts de rôle
     connu en SÉQUENCES chronologiques (support, résistance) : deux séquences
     = une inversion, que la légende date.
   · le MOT suit la position : au-dessus de la dernière clôture, Résistance ;
     au niveau ou en dessous, Support — quelle que soit l'origine du niveau.
   · un niveau ne se trace qu'à partir de SR_MIN_CONTACTS contacts.

   ⚠️ SÉLECTION PAR IMPORTANCE, 21/10/2026 (lot 1 bis). Avant : les 3 creux
   et les 3 sommets les plus PROCHES du cours, à ±3 %. Mesuré sur 78 titres :
   en 3A, les niveaux tracés couvraient 13 % de la plage bas–haut de la
   fenêtre (médiane), et 138 paires de niveaux tracés étaient à moins de
   1,2 % l'une de l'autre. Désormais :
   · les CANDIDATS sont tous les niveaux de la fenêtre : sommets et creux
     mêlés (un même prix peut avoir été l'un puis l'autre), regroupés à
     SR_TOL ;
   · le CLASSEMENT est le nombre de contacts ; à égalité, le contact le plus
     récent, puis le plus proche du cours ;
   · on retient, dans cet ordre, au plus SR_PAR_COTE niveaux au-dessus du
     cours et SR_PAR_COTE au niveau ou en dessous ; un candidat à moins de
     l'ÉCART MINIMAL d'un niveau déjà retenu est ÉCARTÉ, pas fusionné — une
     fusion inventerait un prix jamais touché et un nombre de contacts à
     recompter ;
   · ÉCART MINIMAL = 1 ATR(14) relatif (moyenne des 14 dernières étendues
     vraies des séances cotées, rapportée à la dernière clôture cotée), avec
     un plancher de 2 × SR_TOL : en dessous, les bandes de contact de deux
     niveaux se chevaucheraient et partageraient leurs épisodes. Mesuré : un
     écart fixe de 3 % donne des totaux presque identiques ; l'ATR est
     retenu parce que l'ATR médian vaut 3,1 % mais va de 0,2 à 6,2 % selon
     le titre, et 3 % sépare mal deux niveaux d'un titre qui bouge de 6 % par
     séance ;
   · ⚠️ SR_TOL reste 1,2 % FIXE. Comparé à une tolérance de 0,4 ATR (même
     valeur au titre médian) : les niveaux retenus sont touchés 1,5 à 2,3 fois
     plus qu'un prix quelconque de la fenêtre dans les deux cas — aucun gain
     mesuré, et une règle à un seul chiffre se vérifie à l'œil.
   Aucun n'entre dans la note (R8) et aucun ne dit quoi faire : ce sont des
   séances passées, comptées et datées. Règles publiées dans « Comment lire ».
```

## § 2 — ⚠️ CETTE FONCTION ÉTAIT UNE LISTE BLANCHE, ET ELLE A TUÉ QUATRE

(ligne 1306 de terminal.src.html avant le déplacement)

```text
 ⚠️ CETTE FONCTION ÉTAIT UNE LISTE BLANCHE, ET ELLE A TUÉ QUATRE
   FONCTIONNALITÉS EN SILENCE — corrigé le 25/09/2026.

   Elle ne renvoyait que sept champs normalisés. Tout le reste de `_meta`
   était jeté. Or l'écran en lit cinq autres :

     fond_age_jours          la puce de fraîcheur des fondamentaux
     echange_median_dh       le bloc de liquidité
     reprise_recente         la puce « reprise de cotation »
     seances_depuis_reprise  idem
     comptes_plus_recents    l'avertissement de comptes plus récents

   Conséquence mesurée : la puce de fraîcheur affichait « date inconnue » sur
   LES QUATRE-VINGTS TITRES depuis sa livraison du 24/09 — pas seulement sur
   les quatre réellement sans date. Le bloc de liquidité n'a jamais été rendu
   une seule fois. Personne ne l'a vu parce qu'un composant qui rend `null`
   ne laisse aucune trace.

   ⚠️ TROISIÈME FOIS AUJOURD'HUI QU'UNE LISTE NOMMÉE PERD CE QU'ON AJOUTE À
   CÔTÉ D'ELLE : après l'énumération de la fusion (`rang_secteur` invisible)
   et le `git add` du workflow (quatre fichiers jetés à chaque run).

   `_meta` est désormais ÉTALÉ, et les alias normalisés sont posés APRÈS pour
   l'emporter sur une collision (`stale` existe des deux côtés). Un test
   vérifie que tout champ lu via `meta(...)` est effectivement livré.
```

## § 3 — GLOSSAIRE : UNE SOURCE UNIQUE — 20/11/2026 (feuille de route, lot 1.6)

(ligne 1399 de terminal.src.html avant le déplacement)

```text
 ── GLOSSAIRE : UNE SOURCE UNIQUE — 20/11/2026 (feuille de route, lot 1.6) ──
   « La lecture doit être simple, facile » (Abd Moutalib). Chaque terme
   technique de la fiche et du classement a sa phrase, ICI et nulle part
   ailleurs : l'infobulle d'un terme (`Terme`, au survol, au clavier ET au
   toucher — un `title` ne s'ouvre pas au doigt) et la section « Glossaire »
   de « Comment lire » lisent ce même objet. Les infobulles `title=` qui
   donnaient une définition (en-têtes du classement, n.c., ⚡, ~hist, OBV,
   confiance, couverture, tranche) y sont fondues ; ce qui est propre à un
   titre (date, motif, valeur) reste à côté, en `detail`.
   Règles, testées par tests/test_glossaire.py : une phrase par terme,
   ≤ 200 caractères, aucun mot d'action. Chaque fait a été relu dans le code
   qui le produit (R12) : RSI, MA, MACD, Bollinger, stochastique, OBV, ADX
   dans update_data.py (calc_*), extrêmes 90 j / 52 s (jours calendaires),
   seuil ⚡ (|var.| ≥ 8 %, update_data.py), couverture minimale 70 %
   (pipeline/score_descriptif.py), semaine close (pipeline/score_bvc.py),
   risque (pipeline/risque.py : 250 séances, VaR historique à 95 %).
   ⚠️ Le sens d'un chiffre ne se change pas ici : une phrase qui dirait
   autre chose que le calcul est un défaut, à corriger dans la phrase.
```

## § 4 — Légende des supports et résistances, sous le graphique — 21/10/2026.

(ligne 2241 de terminal.src.html avant le déplacement)

```text
 Légende des supports et résistances, sous le graphique — 21/10/2026.
   Un paragraphe par niveau tracé, du plus haut au plus bas comme sur l'axe.
   Un contact = un épisode ; « tenu » ne se compte que dans le bon rôle (voir
   calcSR). Le mot suit la position du niveau par rapport à la dernière
   clôture. Deux formes, selon les séquences de rôle (`roles`) :
   · une inversion nette (deux séquences) — « Support 29,10 — 5 contacts :
     résistance jusqu'au 12/06 (2), support depuis (3, tenu 2) » : le rôle
     d'avant, la date de son dernier contact, puis le rôle d'après ; chaque
     séquence porte son nombre de contacts, et « tenu » celle du rôle actuel ;
   · sinon — un seul rôle, ou des rôles alternés — le décompte daté, sans
     nommer de rôle : « Support 34,50 — 20 contacts du 12/11/25 au 12/10/26 :
     12 par-dessus (tenu 8) · 8 par-dessous ».
   ⚠️ Deux lignes au plus à 390 px (lot 1 bis) : l'ancienne rédaction en
   prenait trois par niveau. Mesuré par simulation (chasse fixe, 53 signes à
   10 px) puis dans le navigateur. C'est pourquoi la plage « du … au » cède
   la place aux dates de rôle dans une inversion nette, et pourquoi le corps
   passe à 10 px sous 640 px de large.
   Les dates sont ÉCRITES : une infobulle ne s'ouvre pas au doigt. L'année
   n'apparaît que si la fenêtre affichée chevauche deux années.
```

## § 5 — RED FLAGS

(ligne 1946 de terminal.src.html avant le déplacement, 22/12/2026)

```text
 ── RED FLAGS ───────────────────────────────────────────────────────────────
   « Je veux une réponse sur les red flag, qu'est-ce que ça veut dire » (Noure,
   16/09). La réponse honnête tient en trois lignes, et elle n'est pas
   flatteuse : AUJOURD'HUI, CE NOMBRE N'EST PAS UNE MESURE.

   Il est écrit à la main, titre par titre, dans la table `FOND_DATA` du
   moteur (`update_data.py`) — la même table dont le `pb` s'est révélé être une
   constante tapée dans le code, fausse d'un facteur 3 à 9 sur trois titres.
   Aucun commentaire, aucun document du dépôt ne dit ce que chaque unité
   compte. Relevé le 16/09 sur les 80 titres publiés : 65 à zéro, 7 à un, 4 à
   deux, 2 à trois, 2 à quatre.

   Ce qu'il FAIT, en revanche, est parfaitement défini et vérifiable : au-delà
   de deux, il retire 0,30 point de note v5.3 par unité supplémentaire. Quatre
   titres sont dans ce cas — ADH, RDS, SNA, SRM.

   On l'affiche donc avec sa provenance. Publier un chiffre sans dire d'où il
   vient est exactement ce que l'audit du 09/09 reprochait au `pb_fige` : « une
   constante signalée comme figée reste une constante ». Le corriger demanderait
   de définir les critères ET de rejouer le backtest, puisqu'il entre dans la
   note — R8. Ce n'est pas un travail d'affichage. 
```

## § 6 — La fiche en trois étages

(ligne 5564 de terminal.src.html avant le déplacement, 22/12/2026)

```text
 Demande d'Abd Moutalib : « faire le nettoyage du bruit sur l'interface, la
   lecture doit être simple facile ». La fiche se lit en trois étages, dans cet
   ordre sur toutes les largeurs :
     1. EN BREF — tient dans le premier écran du téléphone (390 × 844), sous
        l'en-tête : société, cours et variation de la séance, Score BVC de la
        semaine close avec sa tranche, fiabilité, trois chiffres clés ;
     2. COMPRENDRE — composition du score, ratios avec leur source et la date
        d'arrêté des comptes, liquidité, alertes sur les comptes ;
     3. DÉTAIL — graphique, indicateurs, risque, comptes, pièces : replié sur
        téléphone, ouvert sur tablette et ordinateur.
   Mesuré avant (390 px, IAM) : le PER à 1 771 px du haut de l'écran, la date
   du score dans une seconde carte.
   UNE DATE PAR CHIFFRE, au même format (JJ/MM/AAAA), à côté de son chiffre :
   quatre sortes au plus — cours (séance), score (semaine close), comptes
   (date d'arrêté), risque (date de mesure). Aucune n'est déduite : chacune est
   lue telle que le moteur la publie.
   Rien n'est retiré : les blocs changent d'étage ; réserves, motifs d'absence
   et dates suivent leur chiffre. 
```

## § 7 — En-tête de fiche : l'essentiel avant le score (13/11/2026)

(ligne 1556 de terminal.src.html avant le déplacement, 22/12/2026)

```text
 ── EN-TÊTE DE FICHE : L'ESSENTIEL AVANT LE SCORE (13/11/2026) ────────────
   Audit externe du 12/11 : « le gros score coloré attire l'œil avant la date
   du cours, le montant échangé et la réserve principale. Je mettrais ces
   trois informations en haut de chaque fiche. » Elles passent sous le cours,
   AVANT le Score BVC, qui reste tel quel (valeur, couleur, logique).
   Rien n'est calculé ici : date, montant et réserve sont lus tels que le
   moteur les publie. Aucune réserve n'est créée.

   Réserve d'en-tête, UNE seule, la première qui existe :
     suspendu → confiance ≤ 1 → réserve P/B → réserve BPA → réserve principale de la note
     (`reservePrincipale`) → rien. C'est la SEULE réserve principale de la
     fiche : la ligne « Réserve principale » sous le score est retirée.
   ⚠️ La suspension passe AVANT la confiance, comme au classement et sur la
   pastille de la carte : un titre suspendu a une confiance nulle, et
   « Données insuffisantes » y serait un contresens (règle du 24/09). Pour
   la même raison, une reprise récente à confiance ≤ 1 reprend le libellé
   de la pastille. 
```

## § 8 — Tableau de bord de la séance (13/10/2026)

(ligne 4139 de terminal.src.html avant le déplacement, 22/12/2026)

```text
// ── TABLEAU DE BORD DE LA SÉANCE — 13/10/2026 ───────────────────────────────
// Demande d'Abd Moutalib : le détail de la séance « dans le style d'un tableau
// de bord Power BI », sans Power BI ni aucune dépendance nouvelle — React,
// CSS et des <div>. Cartes de chiffres en tête, visuels reliés par un FILTRE
// CROISÉ (un secteur ou une tranche de variation filtre les visuels par titre).
//
// ⚠️ D'OÙ VIENT CHAQUE CHIFFRE. Les cartes et la fourchette du MASI lisent le
// briefing (`b.veille`, `b.trajectoire`), donc la synthèse CDG. Les visuels PAR
// TITRE lisent `data.json` — le briefing ne publie pas la liste complète — et
// ne s'affichent que si les deux décrivent le MÊME relevé : cours datés de la
// séance ET somme des montants par titre égale au volume CDG (à 0,5 % près).
// Mesuré le 13/10 à 11h56 : 56 titres, 113 895 434,97 DH des deux côtés.
// Sinon (lecture de mi-journée relue le soir, archive), ils sont retirés et
// déclarés dans « Ce que cette lecture ne dit pas ». Jamais de mélange de deux
// moments sous une seule date.
//
// ⚠️ CE QUE LE COMPOSANT CALCULE, ET RIEN D'AUTRE : des comptes, des sommes de
// montants publiés, et la MÉDIANE des variations des titres d'un secteur —
// chacune nommée comme telle à l'écran. Aucune note, aucun palier, aucun avis.
```

## § 9 — Carte « Fondamentaux » : liquidité, fraîcheur, rang (25/09/2026)

Déplacé de `terminal.src.html` le 25/12/2026.

⚠️ LA LIQUIDITÉ, AFFICHÉE PARCE QU'ELLE PLAFONNE LA CONFIANCE.
Ajouté le 25/09. Le moteur rabaisse la confiance à 2 sous
100 000 DH échangés par séance — 27 titres sur 80 — sans que
rien ne le dise à l'écran. Un plafond qu'on ne peut pas
vérifier ne se discute pas.
⚠️ En DIRHAMS et non en titres : dix titres de CMT valent
35 670 DH, dix d'Addoha en valent 370.

⚠️ LA FRAÎCHEUR DU BLOC QUI PÈSE LE PLUS — ajouté le 24/09/2026.
Le cours est daté depuis le 10/08 ; ces chiffres-là ne
l'étaient nulle part, alors qu'ils pèsent 47 à 52 % de la
note. Relevé au 24/09 : la date la plus RÉCENTE a 92 jours.
Un terminal qui affiche l'heure du jour en tête de page doit
dire, ici, que cette moitié-ci vient de juin.

⚠️ LE RANG DANS SON SECTEUR — ajouté le 25/09.
« Un P/B de 2,16 n'a pas le même sens dans l'immobilier
que dans les télécoms. » Le chiffre nu laissait le
lecteur faire une comparaison que personne ne fait de
tête sur quatre-vingts titres.
⚠️ Rien n'est affiché sous quatre comparables : un
« rang 1 sur 1 » n'informe de rien, et Télécom ne compte
qu'un titre.

## § 10 — Accueil et fiches sans répétition (25/12/2026)

Demande d'Abd Moutalib, d'après son bilan du 25/12 : chaque chiffre une fois.

- **Accueil** : graphique du MASI ouvert, l'en-tête ne redit plus son niveau, sa
  variation, son volume ni le MASI 20. Le choix « ouvert » n'est mémorisé que
  pour l'accueil : une fiche ne commence plus par le graphique de l'indice.
  Une tuile ne porte que la mesure de sa rangée. Le critère « variation »
  quitte l'accueil (mêmes titres que hausses et baisses) ; il reste au briefing.
- **Fiches** : les 83 titres ont la présentation essayée sur Alliances
  (`fiche_essentiel.js`). Remplace les § 6, 7 et 9, gardés pour l'histoire.
  Chaque société garde son vocabulaire (produit net bancaire, primes émises),
  ses comptes (part du groupe, ou résultat de la société en comptes sociaux ;
  ratios en dinars pour Ennakl) et ses avertissements, dits avant les chiffres.
- **Retiré** : « Scénarios de prix » (vide sur 83 titres sur 83), le ROE 2025,
  les moyennes et les extrêmes écrits deux fois.
- **Gardé** : le grand graphique en haut, P/B et ROE des banques, PER TTM.

## PER après une augmentation de capital — 26/12/2026

`surCapital(r)` : le PER est repris par le moteur sur les actions actuelles quand le
capital a été augmenté depuis le début de l'exercice (`pipeline/per_capital_actuel.py`).
La fiche écrit « sur les N actions actuelles », l'explication donne le calcul et l'ancien
chiffre ; le classement par PER l'indique sous la valeur. Sans `per_bpa` (fichier d'avant le
passage du moteur), rien ne change à l'écran. Le bloc « Prévisionnel IDBourse DATA+ » est retiré.

## § 11 — Courbes du graphique = valeurs de la fiche (29/12/2026)

- **Calcul sur la série entière, puis coupe** : `serie.tout` porte toutes les séances (celle du
  jour comprise), `serie.vue` la période choisie. `debutPeriode` est la seule coupe des sept boutons.
- **5J = cinq dernières séances**, comptées et non déduites de sept jours calendaires. Le choix du
  26/12/2026 (#491) reste pour 1M à 1A : un titre qui a moins de cinq séances dans la période en
  montre vingt, l'axe porte leurs dates.
- **MACD** : même amorce que le moteur (première clôture), rien sous 35 clôtures, arrondi à la fin.
- **Bollinger** : écart-type divisé par 20 partout, moteur compris.
- **Reprise à référence neuve (CMT)** : moyennes et bandes absentes tant que leur fenêtre contient
  une séance d'avant la reprise ; aucun trait ne traverse la suspension. Le MACD, moyenne
  exponentielle, garde une trace de l'ancien cours : c'est la valeur de la fiche, inchangée ici.
- **Supports, résistances, Fibonacci et figures** restent calculés sur la période affichée.
- Garde-fou : `tests/test_courbes_egales_fiche.py` (toute la cote, sept périodes).

## § 12 — Titres peu échangés (29/12/2026)

- Titre `technique_neutralise` ou suspendu : une phrase en tête du bloc technique (motif ; montant médian et
  seuil si c'est le montant ; séances échangées sur 60 s'il en manque plus d'une sur six ; date du dernier
  échange si elle est ancienne), et aucun mot sous MACD, stochastique, ADX et RSI.
  Les chiffres restent.
- `echanges_60` (`{n, sur, dernier}`) vient du moteur (`pipeline/technique_fiable.py`). Aucun score ne le lit.
  `technique_neutralise.seances_echangees` ne convient pas : il plafonne à 20, où que soient ces séances.
- OBV : voir § 13.
- Garde : `tests/test_titres_peu_echanges_a_l_ecran.py`, qui exécute la fiche publiée sur les 83 titres.

## § 13 — Volumes de 2023 et OBV (29/12/2026)

- Avant l'export de l'opérateur (25/09 ou 04/10/2023 selon le titre), 29 titres portent des montants en
  dirhams ou le cours recopié. Critère et preuve titre par titre : `pipeline/volumes_lisibles.py`.
- `volumes_ecartes` (`{avant, n}`, ou nul) : aucune barre avant cette date, « non affiché » au survol, une ligne
  sous le graphique. Champ absent : repli au 04/10/2023, la date la plus tardive.
- `obv_20` (`{titres, seances, du, au}`) : titres échangés les jours de hausse moins ceux des jours de baisse, 20
  séances du marché. Titre suspendu : arrêté à sa dernière séance. L'ancien champ `obv` n'est lu par aucun écran.
- Les chandelles ne sont pas réécrites ; `c.vol` reste lu par les supports et résistances (lot 4).
- Qui d'autre lit ces volumes : `docs/revue/VOLUMES_LECTEURS_2026-12-29.md`.
- Garde : `tests/test_volumes_lisibles.py`.

## § 15 — Niveaux (30/12/2026)

- `ecart_cours_pct` = cours ÷ niveau − 1. « + » : le cours est au-dessus. L'écran le recalcule si
  `data.json` date d'avant ce champ ; l'ancien `distance_pct` n'est plus lu.
- Titre suspendu : ni bornes ni pivots (R11, la reprise peut se faire sur une référence neuve). Les moyennes
  et les extrêmes restent, datés par la fiche.
- Pivots : dernière séance TERMINÉE, prise dans la série du passage et non dans le fichier de chandelles.
- En séance, les bornes sont celles de la séance en cours, autour du cours de référence ; après la
  clôture, celles de la prochaine.
- Supports et résistances : avant l'export de la Bourse, une séance dont le volume égale le cours est un jour
  sans échange (`srSansRecopie`). Effet sur la seule période TOUT : 14 titres.

## § 14 — Seuil de liquidité : 100 000 DH (29/12/2026)

- Une seule valeur, `bvc_config.SEUIL_LIQUIDITE_DH`, pour la technique, la règle « non comparable », la confiance
  et l'écran. `tools/compiler_terminal.js` l'écrit dans index.html : recompiler après tout changement.
- **Lecture de la technique : deux bornes.** Un titre devient lisible à partir de 110 000 DH
  (`SEUIL_LISIBLE_DH`), cesse de l'être sous 90 000 DH (`SEUIL_NON_LISIBLE_DH`), garde son état entre les deux.
  L'état est rejoué depuis le début de la série à chaque passage (`technique_fiable.assez_liquide`) : rien n'est
  mémorisé. La phrase de la fiche dit la borne qui joue. La confiance et les listes du jour restent à 100 000 DH.
- **Convention choisie, pas un résultat de mesure.** Le calibrage à 125 947 DH reste en archive
  (`datasets/calibrage_technique/LISEZ_MOI_SEUIL.md`).
- La confiance lit une autre médiane que la technique (`_meta.echange_median_dh`, 20 dernières chandelles, séances
  sans échange comprises ; la technique ne prend que les séances échangées) : même seuil, deux mesures.
- Effets et variantes contre les allers-retours : `docs/revue/SEUIL_LIQUIDITE_100000_2026-12-29.md`.

## § 16 — Périodes et Fibonacci (30/12/2026)

- **Points 0 et 1** (`fibMouvement`) : 0 au dernier des deux extrêmes de la fenêtre, 1 au premier. Dernière
  hausse : 0 en haut, lecture du 04/10/2026 inchangée. Dernière baisse : 0 en bas, 0,382 = 38,2 % de la baisse
  repris. Prix touché deux fois : la dernière fois compte. Même séance : le sens de sa bougie.
  La ligne sous les boutons donne le sens, les deux prix et leurs dates.
- Convention TradingView, ancrage au clic (point 1 puis point 0) et sens des extensions : inchangés.
- **Aucun niveau à zéro ou moins** : filtré dans `calcFib`, au clic comme en automatique ; le nombre de
  niveaux écartés est écrit.
- **Référence remise à neuf (CMT)** : le mouvement automatique ignore les bougies d'avant la reprise.
- **Plus de seuil de cinq séances** : une seule séance se dessine. L'état « trop court » a disparu.
- **Tout bouton allumé trace ou explique** : `vides` liste les courbes sans aucun point sur la fenêtre et le nombre
  de séances qu'il leur faut (compté depuis la reprise pour moyennes et bandes) ; FIG, TEND et GAP disent chacun
  leur vide. Le MACD, dont le cadre est toujours là, s'explique toujours.
- Garde : `tests/test_periodes_et_fibonacci.py` (toutes les séries, sept périodes).

## § 17 — Lecture du bloc technique (31/12/2026)

- **La réponse d'abord** (`syntheseTechnique`) : une phrase datée, quatre faits (cours et moyennes, RSI, MACD, tendance),
  suivie de « Une description, pas une prévision ». Rien sur un titre non lisible : `phraseTechnique` dit pourquoi.
- **Tendance (ADX)** : 20 ou moins, pas de tendance nette, et aucun sens n'est dit ; au-delà, tendance faible, tendance
  (plus de 25), tendance forte (plus de 40), avec le sens donné par +DI et −DI. Seuils inchangés, mots changés.
  Jamais « début » : l'ADX seul ne dit pas s'il monte ou s'il baisse (contrôle du 31/12, quatre fiches).
- **Une couleur par calque** (`COUL`) : écarts OKLab vérifiés deux à deux, 13 au moins, et contre le vert et le rouge des
  cours. Pour un daltonien, MA20 et MA50 restent proches : MA50 est en tirets. Les trous de cotation gardent le vert et le
  rouge, sens d'un saut de cours. Extensions de Fibonacci : même couleur, plus pâle, points espacés.
- **Bulles** : la légende ne nomme que ce qui est tracé ; chaque nom s'ouvre au toucher, plein écran compris (z-index 7000).
- **Replis** : ICHI, FIB, FIG, TEND, GAP derrière « + CALQUES » (un calque allumé garde son bouton) ; stochastique et pivots
  derrière leur titre.
- **Marge à droite** : un sixième des séances affichées, 8 au plus.
- « Critères remplis » devient « Mouvements et publications du jour » (accueil, briefing) et « Mouvements » (texte rédigé).
- Garde : `tests/test_lecture_technique.py`, phrase refaite depuis data.json sur tous les titres.

## § 18 — Une étiquette par niveau de Fibonacci (31/12/2026)

- `createPriceLine` pose deux étiquettes, le nom sur les bougies puis le prix sur l'axe. FIB n'en garde qu'une, sur
  l'axe : « 304,16 · 0,618 » (`creerEtiquettesFib`). Aucune ne couvre celle du cours ni sa voisine (`rangerEtiquettes`).
- L'axe s'élargit : `lockVisibleTimeRangeOnResize` garde les séances affichées, et l'axe du MACD prend la même largeur.
- `minBarSpacing` à 0,1 : sans lui, TOUT coupait les séances les plus anciennes sur téléphone.
- Garde : `tests/test_etiquettes_fibonacci.py`.

## § 19 — TEND seulement quand il a une droite (31/12/2026)

- Au 30/12, 4 titres sur 83 ont une droite (ATL, GAZ, INV, M2M) : ailleurs, le bouton n'est plus proposé (`tendDispo`).
- « + CALQUES » charge le fichier des figures (14 ko compressés) pour le savoir ; rien n'est chargé à l'ouverture.
- La droite est hors de la période affichée : le bouton reste, la légende invite à élargir. Fichier illisible : le bouton
  reste aussi, et la légende dit la panne.
- TEND allumé puis passage à un titre sans droite : le calque se tait (`showTend`), sans légende orpheline.

## § 20 — Une étiquette par niveau de S/R (31/12/2026)

- S/R est allumé à l'ouverture : son nom, posé sur les bougies, cachait les dernières. Il passe sur l'axe, « S 253,16 »,
  dans la même liste que FIB (`creerEtiquettesAxe`) : allumés ensemble, ils s'écartent. Les contacts restent dans la
  légende datée.
- ⚠️ L'élargissement de l'axe faisait sortir les séances récentes du cadre, S/R ou non : Maroc Telecom en TOUT perdait
  les 25 dernières. L'option de la bibliothèque `lockVisibleTimeRangeOnResize` règle tous les cas et remplace le
  rattrapage écrit pour FIB. → Chercher l'option native avant d'écrire un rattrapage.
- Garde : `tests/test_etiquettes_fibonacci.py`.

## § 21 — Dividendes : part exceptionnelle et versements (31/12/2026)

- Aradei affichait 5,4 % sans dire que 17,29 DH sur 23 sont exceptionnels. La ligne « Dividende » le dit, et « Sans
  l'exceptionnel » donne le rendement de la part ordinaire (ARD, CSR, SBS). Le Score BVC et le classement ne changent pas.
- « Versements de 2024 à 2026 » : détachement, paiement, DH par action d'aujourd'hui, et le montant de l'époque quand le
  nombre d'actions a changé (BOA, MNG, SOT).
- `datasets/dividendes_publies.json` est écrit par `pipeline/dividendes_publies.py`, qui s'arrête si le calendrier de la
  Bourse et la pièce de l'AMMC se contredisent. À relancer quand l'un des deux relevés change.
- ⚠️ Immorente : le calendrier dit « ordinaire », l'assemblée « distribution exceptionnelle » sur la prime d'émission. Mais
  la société y puise chaque année : la fiche dit d'où vient l'argent, sans second rendement.
- Sans tableau : les huit titres entrés récemment en bourse ou sans comptes, dont on ne peut rien affirmer.
- Garde : `tests/test_dividendes_fiche.py`.
