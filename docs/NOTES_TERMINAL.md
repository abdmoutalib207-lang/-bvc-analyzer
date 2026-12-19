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
