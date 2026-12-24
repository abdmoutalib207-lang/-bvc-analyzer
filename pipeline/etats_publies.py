#!/usr/bin/env python3
"""États financiers publiés : le fichier COMPACT de la fiche — 11/11/2026.

Demande d'Abd Moutalib (étape 2 de l'enrichissement de la fiche) : montrer
l'historique des états financiers d'un titre — annuel 2016-2025, semestriel
2019-2026 — chaque chiffre avec sa source.

⚠️ CE MODULE NE LIT AUCUN DOCUMENT ET N'INVENTE AUCUN CHIFFRE
──────────────────────────────────────────────────────────────
Il RANGE, pour l'écran, les relevés détaillés `datasets/etats_financiers/
<TICKER>.json` (relus sur pièce, voir leur README) dans un fichier par titre,
`datasets/etats_publies/<TICKER>.json`, plus `index.json` (la liste des titres
couverts : le terminal ne demande jamais un fichier qui n'existe pas).

Les SEULS calculs, étiquetés « calculé » :
  · marge = résultat ÷ chiffre d'affaires (ou PNB) × 100, même période ;
  · variation = période ÷ même période de l'année précédente − 1.
Jamais sur une base nulle ou négative (« n.s. »), jamais d'interpolation : une
cellule non lue reste vide, avec sa raison. La dette nette est UNIQUEMENT celle
que la société publie, avec sa définition quand elle la donne (décision d'Abd
Moutalib du 24/12/2026) : le calcul de contrôle du relevé n'est jamais publié.

⚠️ CE QUI N'EST PAS RECOPIÉ
────────────────────────────
Les relevés gardent, pour le contrôle, les valeurs d'un site tiers
(`controle_ms`) ; certaines raisons de cellule vide les citent. Rien de cela
n'est publié : les raisons sont ramenées à une liste fermée (`_RAISONS`), et
une raison inconnue ARRÊTE la génération plutôt que de passer telle quelle.
Le référentiel comptable n'est publié que s'il a été relu sur la page.

⚠️ STATIQUE, HORS data.json, HORS SCORE (R8)
─────────────────────────────────────────────
Ces fichiers ne changent que lorsqu'un relevé change : ils sont commités, lus
à la demande par la fiche, et ni `update_data.py` ni le Score BVC ne les
lisent. `python3 pipeline/etats_publies.py --verifier` échoue si un fichier
commité n'est plus la sortie exacte du générateur.

FORMAT (`etats_publies/1`) — clés courtes, tables factorisées
──────────────────────────────────────────────────────────────
  documents  [{u: URL, f?: nom du fichier quand l'URL ne le dit pas,
              un?: unité imprimée la plus fréquente du document}]
  textes     [str]                             réserves, raisons, formules,
                                               libellés de composantes
  statuts    {p|c|k|m: libellé}                p publié · c lu dans un document
             ultérieur (comparatif) · k calculé depuis composantes publiées ·
             m calculé (marge)
  lignes     [{cle, libelle, groupe, unite, graphique?, calcul?}]
  normes     {code: libellé} — norme comptable de chaque période (registre)
  vues       {annuel|semestriel: {periodes: [{cle, libelle, cloture, norme?}],
              cellules: {<cle de ligne>: [cellule, …]},
              couverture: {relevees, cellules, documents} — hors marges}}
  cellule    v valeur · s statut · d document (indice) · p page · c citation
             i jeton imprimé · u unité imprimée (seulement si elle diffère de
             celle du document) · rf référentiel lu sur la page
             r [indices de textes] réserves (ce qui rend la valeur incertaine)
             o [indices de textes] précisions (ce qu'est le chiffre)
             g variation en % ou "ns" (absente si la norme comptable ou le périmètre change)
             f formule (indice de texte) · k composantes [{l (indice de
             texte), sg, v, i, d, p, c, r, o}]
             n raison de la cellule vide (indice de texte)
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:          # lancé en script : bvc_config est à la racine
    sys.path.insert(0, str(RACINE))
import bvc_config as C  # noqa: E402

RELEVES = RACINE / "datasets" / "etats_financiers"
SORTIE = RACINE / "datasets" / "etats_publies"
SCHEMA = "etats_publies/1"
SCHEMA_RELEVE = "etats_financiers/1"
# Poids par titre. Ce qui coûte au lecteur est ce qui transite : GitHub Pages sert
# ces fichiers compressés (gzip), mesuré le 12/11/2026 : SOT 44 944 octets bruts,
# 9 472 transmis. Le plafond porte donc sur le poids compressé ; le poids brut
# garde une borne large (lecture JSON). Avant : 40 000 bruts (lot 1), 45 000 (lot 2).
POIDS_GZ_MAX = 15_000         # octets compressés (gzip niveau 6) par titre
POIDS_MAX = 80_000            # octets bruts par titre
CITATION_MAX = 200            # caractères ; au-delà, coupée et marquée « […] »

STATUTS = {
    "p": "publié — lu dans le document de la période",
    "c": "lu dans un document ultérieur (colonne comparative) — peut être une valeur retraitée",
    "k": "calculé depuis des composantes publiées, chacune citée",
    "m": "calculé — rapport entre deux chiffres relevés de la même période",
}
_STATUT_RELEVE = {"publie": "p", "lu_dans_document_ulterieur_comparatif": "c",
                  "calcule_depuis_composantes_publiees": "k"}

UNITES = {"KMAD": "milliers de DH", "MMAD": "millions de DH", "MDH": "millions de DH",
          "milliards MAD": "milliards de DH", "actions": "actions", "DH par action": "DH par action",
          "DH": "DH"}
# Facteur vers l'unité de la ligne (MDH), pour recouper la valeur et le jeton imprimé.
_VERS_MDH = {"KMAD": 1e-3, "MMAD": 1.0, "MDH": 1.0, "milliards MAD": 1e3}

G_RES, G_BIL, G_FLUX, G_ACT = "Compte de résultat", "Bilan", "Flux de trésorerie", "Par action"
# (clé, groupe, libellé, libellé banque, unité, bouton du graphique, variation ?)
LIGNES = (
    ("chiffre_affaires", G_RES, "Chiffre d'affaires", "Produit net bancaire (PNB)", "MDH", True, True),
    ("ebitda_ajuste", G_RES, "EBITDA publié par la société (indicateur de gestion)", None, "MDH", False, True),
    ("ebe", G_RES, "EBE (ligne des états de synthèse)", "Résultat brut d'exploitation (RBE)", "MDH", False, True),
    ("resultat_exploitation_courant", G_RES, "Résultat d'exploitation courant", None, "MDH", False, True),
    ("resultat_exploitation", G_RES, "Résultat d'exploitation", None, "MDH", True, True),
    ("marge_exploitation", G_RES, "Marge d'exploitation", None, "%", False, False),
    ("resultat_net_ensemble", G_RES, "Résultat net de l'ensemble consolidé", None, "MDH", False, True),
    ("resultat_net_part_groupe", G_RES, "Résultat net part du groupe", None, "MDH", True, True),
    ("marge_nette", G_RES, "Marge nette part du groupe", None, "%", False, False),
    ("interets_minoritaires", G_RES, "Intérêts minoritaires", None, "MDH", False, False),
    ("capitaux_propres_part_groupe", G_BIL, "Capitaux propres part du groupe", None, "MDH", False, True),
    ("capitaux_propres_ensemble", G_BIL, "Capitaux propres de l'ensemble (minoritaires compris)", None, "MDH", False, True),
    ("dette_nette_publiee", G_BIL, "Dette nette publiée par la société", None, "MDH", True, False),
    ("dette_nette_societe_seule", G_BIL, "Dette nette publiée (société seule, sans ses filiales)", None, "MDH", True, False),
    ("dette_nette_perimetre_nd", G_BIL, "Dette nette publiée (périmètre non précisé)", None, "MDH", True, False),
    ("flux_exploitation", G_FLUX, "Flux de trésorerie d'exploitation", None, "MDH", False, False),
    ("flux_investissement", G_FLUX, "Flux de trésorerie d'investissement", None, "MDH", False, False),
    ("nombre_actions", G_ACT, "Nombre d'actions", None, "actions", False, False),
    ("dividende_par_action_propose", G_ACT, "Dividende proposé par action", None, "DH", False, True),
)
# Marges : (numérateur, dénominateur) — résultat ÷ chiffre d'affaires, rien d'autre.
MARGES = {"marge_exploitation": ("resultat_exploitation", "chiffre_affaires"),
          "marge_nette": ("resultat_net_part_groupe", "chiffre_affaires")}
# Boutons du graphique quand le libellé de ligne est trop long.
_BOUTON = {"dette_nette_publiee": "Dette nette (publiée)", "dette_nette_societe_seule": "Dette nette (société seule)",
           "dette_nette_perimetre_nd": "Dette nette (publiée)"}
# Une dette nette publiée sur une autre base que le reste du dossier a SA ligne,
# dont le titre dit la base (24/12/2026, lot 3) : Oulmès, Agma, SNEP. Mélangée
# aux chiffres du groupe, elle demandait un avertissement sur chaque case.
DETTE_AUTRE_BASE = {"social": "dette_nette_societe_seule", "consolide_presume": "dette_nette_perimetre_nd"}
LIGNES_DETTE = {"dette_nette_publiee", *DETTE_AUTRE_BASE.values()}
# Grandeurs du relevé gardées pour le contrôle, JAMAIS publiées : notre propre
# soustraction de la dette nette n'est pas un chiffre de la société (24/12/2026).
# `capitaux_propres_pg_somme` : notre addition des lignes du bilan, gardée pour
# le contrôle et pour les ratios des titres dont la part du groupe n'est pas imprimée.
HORS_NORME = {"dividende_par_action_propose", "nombre_actions"}
NON_PUBLIEES = {"dette_nette", "capitaux_propres_pg_somme"}
DETTE_ECARTEE = ("endettement net publié", "endettement publié", "trésorerie nette publiée")
RAISON_SANS_DETTE = ("La société n'a pas publié de dette nette pour cette période dans les documents lus. "
                     "BVC Analyzer n'en calcule pas à sa place.")
R_SANS_DEFINITION = "La société ne détaille pas, dans ce document, ce qu'elle compte dans ce chiffre."

# Raisons de cellule vide : liste FERMÉE. (motif du relevé → texte publié)
_SANS_OBJET = "Sans objet pour une banque : la dette nette n'y est pas définie."
_SANS_OBJET_ASSURANCE = ("Sans objet pour un assureur : ni EBE, ni EBITDA, ni dette nette ne sont définis "
                         "dans les états de synthèse d'une compagnie d'assurance.")
# Archétype « insurance » : libellé de la ligne de chiffre d'affaires (primes émises ou chiffre d'affaires publié).
LIBELLES_ASSURANCE = {"chiffre_affaires": "Primes émises / chiffre d'affaires publié par l'émetteur"}
_RAISONS = (
    # 24/12/2026 : seul un total IMPRIMÉ est publié, nos additions sont retirées
    (r"^part du groupe non imprimée",
     "La société n'imprime que le total des capitaux propres, minoritaires compris : voir la ligne "
     "« Capitaux propres de l'ensemble ». BVC Analyzer ne calcule pas la part du groupe à sa place."),
    (r"^part du groupe imprimée pour cette période",
     "La société imprime la part du groupe pour cette période : voir la ligne « Capitaux propres part du groupe »."),
    (r"^total de l’ensemble non imprimé", "Le document lu n'imprime pas ce total."),
    (r"^seul total imprimé : capitaux propres et assimilés, dettes subordonnées",
     "Non retenu : le seul total imprimé comprend aussi les dettes subordonnées."),
    (r"^seul total imprimé : capitaux propres et assimilés, provisions",
     "Non retenu : le seul total imprimé comprend aussi les provisions réglementées."),
    (r"^total « résultat opérationnel » non imprimé",
     "La société n'imprime pas ce total pour cette période : elle imprime le résultat opérationnel courant, "
     "affiché à sa ligne, et les autres produits et charges opérationnels."),
    (r"^solde du flux non imprimé",
     "La société imprime les emplois et les ressources dans deux colonnes, sans le solde."),
    (r"^sans objet pour une banque", _SANS_OBJET),
    (r"^non relevé dans ce lot",
     "Non relevé dans ce lot : cette ligne n'a pas encore été lue dans les documents "
     "(ce qui ne veut pas dire qu'elle n'est pas publiée)."),
    (r"non retrouvée dans les pièces téléchargées",
     "Non relevé : aucune ligne des documents téléchargés n'a pu être rattachée à cette grandeur "
     "(pièce non lue ou libellé différent)."),
    (r"^total « part du groupe » non imprimé",
     "Non relevé : le total « part du groupe » n'est pas imprimé dans le document "
     "(somme de lignes du bilan), et il n'a pas été reconstitué."),
    (r"^non publié \(constat",
     "Non relevé : donné comme non publié par un relevé tiers, non reconfirmé par nous dans le document."),
    (r"^EBE comptable",
     "Aucune ligne « EBE » lue dans les états de synthèse ; quand l'émetteur publie un indicateur "
     "de gestion, il figure à la ligne « EBITDA publié par la société »."),
    (r"^EBITDA/EBE publié non lu dans ce lot",
     "Non relevé : aucun EBITDA ou EBE publié par l'émetteur n'a été lu pour cette période."),
    (r"^ligne « Dette nette » du tableau consolidé non retrouvée",
     "Non relevé : la ligne « Dette nette » du tableau consolidé n'a pas été retrouvée dans la "
     "colonne de la période."),
    # lot 2 (ADH, CSR, TGCC, MSA)
    (r"^document introuvable",
     "Non relevé : document introuvable, aucun dépôt AMMC de comptes pour cette période."),
    (r"^sans objet : semestre",
     "Sans objet : un dividende se propose au titre d'un exercice, pas d'un semestre."),
    (r"image sans texte",
     "Non relevé : le document déposé est une image sans couche texte, il n'a pas été lu."),
    (r"^tableau des flux au 30/06",
     "Non relevé : pas de tableau des flux publié à cette date (le comparatif du document suivant est celui de fin d'exercice)."),
    (r"^bilan au 30/06",
     "Non relevé : pas de bilan publié à cette date (le comparatif du document suivant est celui de fin d'exercice)."),
    # Trois motifs distincts (relecture #341) : une absence constatée ne se dit que
    # de la ligne qu'elle concerne, et « non lu » ne devient jamais « absent ».
    (r"^(EBE : aucune ligne|aucune ligne.*EBE)",
     "Aucune ligne « EBE » dans les états consolidés de l'émetteur ; quand il publie un indicateur "
     "de gestion, il figure à la ligne « EBITDA publié par la société »."),
    (r"^pas de ligne « résultat d'exploitation courant »",
     "Aucune ligne « résultat d'exploitation courant » dans les comptes consolidés de l'émetteur "
     "(présentation aux normes marocaines)."),
    (r"^aucun EBITDA",
     "Non relevé : aucun EBITDA ou EBE publié par l'émetteur n'a été lu pour cette période."),
    (r"^nombre d'actions non imprimé",
     "Non relevé : le nombre d'actions n'est pas imprimé pour cette période dans le document."),
    # Réalisations Mécaniques 2017 (23/12/2026) : le rapport n'imprime que le total distribué
    (r"^montant du dividende par action non imprimé",
     "Non relevé : le document imprime le total distribué, pas le montant par action."),
    # lot 3 (AKD, SOT, SMI, SNA)
    (r"^sans objet : comptes sociaux",
     "Sans objet : comptes sociaux uniquement, sans part du groupe, sans minoritaires et sans tableau des flux de trésorerie."),
    # Colorado (20/12/2026) : comptes sociaux AVEC tableau des flux aux rapports semestriels
    (r"^sans objet \(comptes sociaux\)",
     "Sans objet : comptes sociaux uniquement, sans part du groupe ni intérêts minoritaires."),
    # Rebab Company (22/12/2026)
    (r"^sans objet : société de participations",
     "Sans objet : société de participations ; son rapport dit que son activité ne génère pas de chiffre d'affaires."),
    # Balima (22/12/2026) : le compte consolidé du semestre n'imprime que les produits d'exploitation
    (r"^chiffre d'affaires consolidé non imprimé",
     "Non relevé : le compte consolidé du semestre n'imprime que « Produits d'exploitation », qui comprend "
     "la variation des stocks ; ce n'est pas le chiffre d'affaires."),
    (r"^aucun endettement net publié",
     "Non relevé : aucun endettement net publié par l'émetteur n'a été trouvé dans le dépôt de cette période."),
    (r"colonne du semestre à « - »",
     "Non relevé : le document du semestre laisse cette colonne vide (« - »)."),
    (r"^endettement publié sans le mot net",
     "Non retenu : la société publie un « endettement » sans dire s'il est net de sa trésorerie. "
     "BVC Analyzer ne le présente pas comme une dette nette."),
    (r"^trésorerie nette publiée",
     "Non retenu : la société publie une « trésorerie nette », pas une dette nette. "
     "BVC Analyzer ne la transforme pas."),
    (r"^endettement net publié.*se contredisent",
     "Non retenu : l'émetteur publie pour cette date deux chiffres d'endettement ou de trésorerie nette qui se "
     "contredisent, sans en donner la définition."),
    (r"^endettement net publié",
     "Non retenu : l'endettement net publié par l'émetteur porte sur une branche ou sur le social, "
     "sans périmètre consolidé établi."),
    # lot 6a (BCP, BOA, CIH, CDM)
    (r"^texte extrait illisible",
     "Non relevé : le texte du document déposé est illisible (police encodée), il n'a pas été lu."),
    # lot 5 (CASH, CFGB, SGTM, VCNE)
    # lot 7 (WAF, SAF, ATL : assurances)
    (r"^sans objet pour une assurance", _SANS_OBJET_ASSURANCE),
    (r"^comptes consolidés non publiés",
     "Non relevé : l'émetteur n'a pas publié de comptes consolidés pour cette période (comptes sociaux seulement)."),
    # lot 10 (EQD, HAL, JET, SBS)
    (r"^aucune ligne « résultat d'exploitation » dans le compte de produits et charges des établissements de crédit",
     "Aucune ligne « résultat d'exploitation » dans le compte de produits et charges d'un établissement de crédit "
     "(produit net bancaire, résultat brut d'exploitation, résultat courant, résultat avant impôts)."),
    (r"^non retenu : divergence entre comparatifs",
     "Non retenu : les comparatifs des documents suivants donnent pour cette période deux chiffres différents, "
     "et aucun dépôt d'origine n'existe pour la trancher."),
    (r"^aucun intérêt minoritaire",
     "Sans objet : aucun intérêt minoritaire (la ligne est imprimée sans montant dans le document)."),
    (r"^aucune ligne « résultat d'exploitation »",
     "Aucune ligne « résultat d'exploitation » dans les comptes consolidés aux normes marocaines d'un assureur "
     "(compte de produits et charges : résultat technique, résultat non technique, résultat avant impôt)."),
    (r"^non relevé : (le dépôt imprime le dividende versé|dividende proposé non retrouvé)",
     "Non relevé : le dépôt de cette période n'imprime pas le dividende proposé au titre de l'exercice."),
    (r"^non relevé : ligne .* imprimée à « - »",
     "Non relevé : la ligne est imprimée à « - » dans le document (aucun montant)."),
    (r"dividende global",
     "Non relevé : l'émetteur publie un dividende global, sans montant par action."),
    # lot 6b (TQA, CIM, GAZ, TMA)
    (r"^ligne « Intérêts ne conférant pas le contrôle » imprimée sans montant",
     "Non relevé : la ligne des intérêts minoritaires est imprimée sans montant dans le document "
     "(aucun minoritaire)."),
    # lot 9 (ARD, DHO, T2S)
    (r"^police encodée",
     "Non relevé : le libellé de cette ligne est illisible dans le texte du document déposé (police encodée), la ligne n'a pas été lue."),
    (r"^EBITDA publié identique",
     "Sans objet : l'EBITDA publié par l'émetteur est son excédent brut d'exploitation, déjà affiché à la ligne EBE."),
    (r"^tableau des flux non publié",
     "Non relevé : le document ne donne pas de tableau des flux de trésorerie pour cette période."),
    (r"^tableau des flux au 31/12/2017",
     "Non relevé : le tableau des flux de cet exercice ne figure dans aucun document déposé (le rapport suivant ne porte que sur les deux exercices les plus récents)."),
    # lot 11 (OUL, MUT, UNI, PPM)
    (r"^aucun tableau des flux de trésorerie dans",
     "Non relevé : le document ne contient pas de tableau des flux de trésorerie."),
    (r"^bilan consolidé au 30/06/2020 non imprimé",
     "Non relevé : les pages intitulées « comptes consolidés » du dépôt portent des états sociaux ; aucun bilan consolidé n'est imprimé à cette date."),
    (r"^aucun dépôt (de comptes consolidés|annuel exploitable)",
     "Non relevé : aucun document de comptes lisible n'est déposé pour cet exercice (page de presse, ou comparatif seulement en pro forma, ou semestres seuls)."),
    (r"^(dépôt en image|dépôt dont les états de synthèse sont des pages image)",
     "Non relevé : les états de synthèse du dépôt sont des pages image sans couche texte, ils n'ont pas été relus."),
    (r"^états consolidés (complets du dépôt 2019|du dépôt semestriel)",
     "Non relevé : les états consolidés du dépôt ne sont pas lisibles en texte, ils n'ont pas été relus."),
    (r"^aucune acquisition d'immobilisations imprimée",
     "Non retenu : le tableau des flux du semestre n'imprime aucune acquisition d'immobilisations et son flux d'investissement est incohérent avec le reste du document."),
    (r"^aucune distribution dans les comptes",
     "Non relevé : aucune décision d'affectation lue ; les comptes de l'exercice suivant ne montrent aucune distribution."),
    (r"^dividende par action non imprimé",
     "Non relevé : le document n'imprime pas le dividende par action (montant global seulement)."),
    # lot 13 (MIC, AFM, MGL, DAR)
    (r"^état des soldes de gestion absent du dépôt",
     "Non relevé : le dépôt ne contient pas l'état des soldes de gestion, la ligne « EBE » n'a donc pas été lue."),
    (r"^aucun dividende proposé : le conseil",
     "Aucun dividende proposé : le conseil d'administration n'a pas statué sur l'affectation du résultat de l'exercice (rapport de gestion)."),
    (r"^comptes consolidés publiés non retenus",
     "Non retenu : des comptes consolidés audités sont publiés à côté des comptes sociaux ; la série reste en comptes sociaux (certifiés sur dix exercices), choix entre deux bases publiées."),
    (r"^comptes consolidés provisoires non retenus",
     "Non retenu : le communiqué publie aussi une situation consolidée provisoire (examen limité, non auditée) ; la série reste en comptes sociaux, la même base pour toutes les périodes."),
    # lot 12 (DSW, AGM, ENK, SLM)
    (r"^aucun état consolidé : la liste AMMC",
     "Non relevé : la liste AMMC de l'émetteur ne porte que des rapports sociaux pour cet exercice ; aucun état consolidé n'est déposé."),
    (r"^aucun état consolidé dans le rapport annuel",
     "Non relevé : le rapport annuel de cet exercice n'imprime que les états sociaux ; aucun état consolidé n'y figure."),
    (r"^aucun état consolidé dans le dépôt semestriel",
     "Non relevé : le dépôt semestriel de cette période ne contient que les comptes sociaux et le rapport de gestion ; aucun état consolidé n'y figure."),
    (r"^états consolidés détaillés non imprimés",
     "Non relevé : le dépôt semestriel ne donne que quatre agrégats consolidés (chiffre d'affaires, résultat d'exploitation courant, résultat net, capitaux propres), pas les états détaillés."),
    (r"non lu|non relevé|non établi|non repris",
     "Non relevé : cette ligne n'a pas été lue pour cette période (ce qui ne veut pas dire "
     "qu'elle n'est pas publiée)."),
)
RAISON_ABSENTE = "Non relevé : cette grandeur n'a pas été lue pour cette période."
RAISON_TERME = "Non calculé : un des deux termes n'est pas relevé pour cette période."
RAISON_BASE = "Non calculé (n.s.) : chiffre d'affaires nul ou négatif, un pourcentage n'a pas de sens."

R_COMPARATIF = ("Pièce d'origine de la période non exploitée : valeur lue dans la colonne comparative "
                "d'un document ultérieur, donc peut-être retraitée.")
R_PRESUME = "Périmètre consolidé présumé : il n'est pas écrit en toutes lettres sur la page."
R_SOCIAL = "Comptes sociaux, et non consolidés."
R_SIGNE = ("Signe à relire : le relevé signale un nombre sans signe accolé sur la ligne "
           "(charge, ou colonne à relire).")


class ReleveInvalide(ValueError):
    """Le relevé sort du contrat connu : on s'arrête plutôt que de publier à l'aveugle."""


# ─────────────────────────── utilitaires ───────────────────────────

def _nombre(x):
    """36699.0 → 36699 (JSON plus court, même valeur)."""
    if isinstance(x, float) and x.is_integer():
        return int(x)
    return x


def _fr(x, d=1) -> str:
    s = f"{abs(x):,.{d}f}".replace(",", " ").replace(".", ",")
    if d and s.endswith("," + "0" * d):
        s = s[: -d - 1]
    return ("−" if x < 0 else "") + s


def marge(num, den):
    """Résultat ÷ chiffre d'affaires × 100, ou None (terme absent, base ≤ 0)."""
    if num is None or den is None or den <= 0:
        return None
    return round(num / den * 100, 1) + 0.0


def variation(avant, apres):
    """Variation en %, "ns" si la base est nulle ou négative, None si un terme manque."""
    if avant is None or apres is None:
        return None
    if avant <= 0:
        return "ns"
    return round((apres / avant - 1) * 100, 1) + 0.0


# Jargon interne jamais publié : numéro de règle (R11), nom de registre ou de
# fichier de configuration, pictogramme (relecture #341).
JARGON = re.compile(r"\bR\d{1,2}\b|bvc_config|SPLITS|HISTORIQUE_ACTIONS|[\u2600-\u27BF\U0001F300-\U0001FAFF]")


def poids_compresse(contenu: str) -> int:
    """Octets transmis par GitHub Pages (gzip), estimés au niveau 6."""
    return len(gzip.compress(contenu.encode("utf-8"), compresslevel=6, mtime=0))


def raison_publique(texte: str) -> str:
    for motif, public in _RAISONS:
        if re.search(motif, texte or ""):
            return public
    raise ReleveInvalide(f"raison de cellule vide inconnue, à ajouter à _RAISONS : {texte!r}")


def _public(texte: str, ou: str) -> str:
    """Un texte du relevé publié tel quel : jamais de renvoi au site tiers ni de nom de champ."""
    t = re.sub(r"\s+", " ", str(texte)).strip()
    if "ms-screener" in t.lower() or "`" in t or JARGON.search(t):
        raise ReleveInvalide(f"{ou} : texte non publiable tel quel ({t[:80]!r})")
    return t


def citation_courte(texte: str | None) -> str | None:
    """La ligne de la valeur elle-même. Le relevé ajoute parfois, après « || », la
    ligne qui a servi à identifier la colonne : elle reste dans le relevé détaillé."""
    if not texte:
        return None
    t = re.sub(r"\s+", " ", texte.split(" || ")[0]).strip()
    if len(t) <= CITATION_MAX:
        return t
    return t[:CITATION_MAX].rsplit(" ", 1)[0] + " […]"


def _jeton(texte: str, virgule_milliers: bool = False):
    """« 1 012 305 », « 2.378,5 », « 1,179 milliard MAD » → nombre (valeur absolue), ou None.
    `virgule_milliers` : états en milliers de DH imprimés à l'américaine (« 400,354 » = 400 354 KMAD)."""
    s = re.sub(r"[^\d,.]", "", str(texte).replace(" ", "").replace("\xa0", ""))
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", s):
        s = s.replace(".", "")
    elif virgule_milliers and re.fullmatch(r"\d{1,3}(,\d{3})+", s):
        s = s.replace(",", "")
    try:
        return float(s.replace(",", "."))
    except ValueError:
        return None


def _periode(cle: str, p: dict) -> dict:
    an = cle[-4:]
    lib = an if p.get("type") == "annuel" else f"S1 {an}"
    if (p.get("cloture") or "")[5:7] in ("03", "09"):   # exercice du 1er avril au 31 mars (Cartier Saada, 22/12/2026)
        lib = f"{an}/{(int(an) + 1) % 100:02d}" if p.get("type") == "annuel" else f"S1 {an[2:]}/{(int(an) + 1) % 100:02d}"
    if p.get("duree_mois", 12) != 12 and p.get("type") == "annuel":
        lib += f" ({p['duree_mois']} mois)"
    return {"cle": cle, "libelle": lib, "cloture": p.get("cloture")}


def _splits_apres(ticker: str, cloture: str | None) -> list[dict]:
    return [s for s in C.SPLITS.get(ticker, []) if cloture and s["date"] > cloture]


# ─────────────────────────── construction ───────────────────────────

class _Tables:
    """Documents et textes factorisés : un indice par valeur distincte."""

    def __init__(self, documents: dict):
        self._docs_releve = documents
        self.documents: list[dict] = []
        self._i_doc: dict[str, int] = {}
        self.textes: list[str] = []
        self._i_txt: dict[str, int] = {}

    def doc(self, cle: str, ou: str) -> int:
        if cle not in self._i_doc:
            d = self._docs_releve.get(cle)
            if not d or not str(d.get("url", "")).startswith("https://"):
                raise ReleveInvalide(f"{ou} : document {cle!r} absent de la table ou sans URL https")
            self._i_doc[cle] = len(self.documents)
            doc = {"u": d["url"]}
            if (d.get("fichier") or cle) != unquote(d["url"].rsplit("/", 1)[-1]):
                doc["f"] = d.get("fichier") or cle        # sinon le nom se lit dans l'URL
            self.documents.append(doc)
        return self._i_doc[cle]

    def txt(self, texte: str) -> int:
        if texte not in self._i_txt:
            self._i_txt[texte] = len(self.textes)
            self.textes.append(texte)
        return self._i_txt[texte]


def _source(c: dict, t: _Tables, ou: str) -> dict:
    """document, page, citation, jeton imprimé — exigés pour toute valeur lue."""
    if not c.get("document") or not c.get("page") or not c.get("citation"):
        raise ReleveInvalide(f"{ou} : valeur sans document, page ou citation")
    out = {"d": t.doc(c["document"], ou), "p": c["page"], "c": citation_courte(c["citation"])}
    if c.get("valeur_source") is not None:
        out["i"] = re.sub(r"\s+", " ", str(c["valeur_source"])).strip()
    return out


# Ce qui change la lecture du CHIFFRE : série non comparable, montant incomplet,
# signe, unité ou périmètre non établis, pièce qui se contredit.
_ALERTE = re.compile(
    r"non comparable|pas comparable|rupture de série|à relire|à ajuster avant|non isolée?s dans la pièce"
    r"|n'est pas chiffrée|non publiée ;|non compris|d'avant (?:la|le|l')|avant la division par"
    r"|changement de méthode|republie|retraité (?:rétroactivement|à |au |dans |en IFRS)|retraitée dans"
    r"|reprend 20|reprend le semestre|ne boucle pas|écart non expliqué|deux encours|déduction, pas une lecture"
    r"|différent de celui de|le capital a augmenté|augmentation de capital en|sort du périmètre"
    r"|inclut depuis|imprime une trésorerie|incompatible|erroné|définition différente"
    r"|rupture de définition|hors comptes courants d'associés|non audités|comptes consolidés provisoires"
    r"|avant applic|non les primes émises|retraitement\)|\(retraité\)", re.I)


# Vrai doute ou simple note ? (24/12/2026, lot 3). Le chiffre du document
# d'origine, réimprimé autrement plus tard, reste celui que la société a publié :
# c'est une note, sauf si la société dit avoir changé de méthode ou de périmètre.
_ORIGINE = re.compile(r"valeur du dépôt d'origine|la valeur de ce dépôt d'origine|la valeur d'origine est conservée"
                      r"|sont identiques|libellé imprimé erroné", re.I)
_CHANGEMENT = re.compile(r"changement de méthode|cession|se compare pas|passage aux IFRS|non audités", re.I)


def _est_alerte(texte: str) -> bool:
    if _ORIGINE.search(texte) and not _CHANGEMENT.search(texte):
        return False
    return bool(_ALERTE.search(texte))


def _reserves(cle: str, c: dict, t: _Tables, ticker: str, cloture: str | None, ou: str) -> dict:
    """{"r": réserves, "o": précisions} — indices de textes ; clés absentes si vides.

    Réserve = ce qui rend la valeur incertaine (lue dans un comparatif, périmètre
    présumé, signe ou unité à relire, arrondi, division du nominal). Précision =
    ce qui dit ce qu'est le chiffre (nature de l'indicateur, convention de signe,
    façon dont la colonne a été identifiée)."""
    r: list[str] = []
    o: list[str] = []
    # Une valeur lue dans un comparatif le dit toujours : par la note du relevé
    # quand elle en parle, sinon par la réserve générique.
    n = _public(c["note"], ou) if c.get("note") else ""
    dit_comparatif = "comparati" in n.lower()
    if c.get("statut") == "lu_dans_document_ulterieur_comparatif" and not dit_comparatif:
        r.append(R_COMPARATIF)
    if n:
        (r if dit_comparatif else o).append(n[0].upper() + n[1:] + ("" if n.endswith(".") else "."))
    if cle in LIGNES_DETTE:
        de = c.get("definition_emetteur")
        if not de:
            o.append(R_SANS_DEFINITION)
        else:      # une définition lue ailleurs que dans la pièce du chiffre le dit
            ailleurs = "" if de["document"] == c.get("document") else ", d'après un autre de ses documents"
            o.append(f"Ce que la société y compte{ailleurs} : « {_public(de['texte'], ou)} » "
                     f"({de['document']}, p. {de['page']}).")
    elif c.get("nature"):
        n = _public(c["nature"], ou)
        o.append("Nature : " + n + ".")
    if c.get("reserve"):
        r.append(_public(c["reserve"], ou).rstrip(".") + ".")
    if c.get("perimetre") == "consolide_presume":
        r.append(R_PRESUME)
    elif c.get("perimetre") == "social":
        r.append(R_SOCIAL)
    if c.get("signe_a_verifier"):
        r.append(R_SIGNE)
    if c.get("unite_note"):
        r.append("Unité à relire (réserve du relevé) : " + _public(c["unite_note"], ou) + ".")
    if c.get("convention_signe"):
        o.append("Convention de signe : " + _public(c["convention_signe"], ou) + ".")
    # La valeur du relevé doit se lire sur la ligne citée, à l'unité près.
    f = _VERS_MDH.get(c.get("unite_source"))
    j = _jeton(c["valeur_source"], c.get("unite_source") == "KMAD") if c.get("valeur_source") is not None else None
    if f and j is not None and c.get("valeur_mdh") is not None:
        lu, v = j * f, abs(c["valeur_mdh"])
        if abs(lu - v) > max(1e-6, 5e-7 * v):
            r.append(f"Arrondi à relire : la ligne citée imprime {_fr(lu, 3)} MDH, "
                     f"le relevé retient {_fr(v, 3)}.")
    # R11 : un nombre d'actions ou un montant par action d'avant une division du
    # nominal ne se rapporte pas à un cours postérieur sans ajustement.
    if cle in ("nombre_actions", "dividende_par_action_propose"):
        for s in _splits_apres(ticker, cloture):
            d = s["date"].split("-")
            if s.get("nature") == "attribution":       # BOA, 22/10/2026 : ratio non entier
                quoi = (f"l'attribution gratuite du {d[2]}/{d[1]}/{d[0]} ({s.get('parite') or 'parité non citée'}, "
                        f"nombre d'actions ×{s['ratio']:.4f}".replace(".", ","))
            else:
                quoi = f"la division du nominal du {d[2]}/{d[1]}/{d[0]} (1 action → {s['ratio']}"
            r.append(f"Avant {quoi}, registre des opérations sur titres) : "
                     "à ajuster avant tout rapprochement avec un cours postérieur.")
    # Une réserve affichée est une ALERTE : elle change la lecture du chiffre.
    # Où et comment il a été lu (colonne comparative, page image, comptes
    # sociaux…) est une note de méthode : gardée entière, sans orange.
    # Nombre d'actions et dividende d'avant une division, dette d'une autre base :
    # le fait est dit au toucher (et par le titre de la ligne), sans orange.
    fait = cle in HORS_NORME or cle in DETTE_AUTRE_BASE.values()
    o = [x for x in r if fait or not _est_alerte(x)] + o
    r = [x for x in r if not fait and _est_alerte(x)]
    return {k: [t.txt(x) for x in xs] for k, xs in (("r", r), ("o", o)) if xs}


def _formule(c: dict) -> tuple[str, dict[str, str]]:
    """(formule lisible, signe par composante) — à partir de la formule du relevé."""
    brute = str(c.get("formule") or "")
    tete = brute.split("—")[0]
    termes = re.findall(r"([+-])\s*(\w+)", tete)
    comps = c.get("composantes") or {}
    incl = c.get("composantes_incluses") or {}
    if termes and all(k in comps for _, k in termes) and re.fullmatch(r"(\s*[+-]\s*\w+)+\s*", tete):
        signes = {k: ("+" if s == "+" else "−") for s, k in termes}
        txt = " ".join(f"{signes[k]} {incl.get(k, k.replace('_', ' '))}" for _, k in termes).lstrip("+ ")
        excl = c.get("composantes_exclues") or []
        if excl:
            txt += ". Non inclus : " + ", ".join(excl)
        txt += ". Addition de lignes publiées par la société, faite par BVC Analyzer."
        return txt, signes
    return brute, {}


def _cellule(cle: str, c: dict | None, t: _Tables, ticker: str, cloture: str | None, ou: str,
             unite_ligne: str) -> dict:
    v = (c or {}).get("valeur_mdh")
    if v is None and cle in LIGNES_DETTE:
        rn = (c or {}).get("raison_null") or ""        # chiffre publié mais écarté (contradiction, branche) : dit
        return {"n": t.txt(raison_publique(rn) if rn.startswith(DETTE_ECARTEE) else RAISON_SANS_DETTE)}
    if c is None:
        return {"n": t.txt(RAISON_ABSENTE)}
    if v is None:
        return {"n": t.txt(raison_publique(c.get("raison_null")))}
    if c.get("statut") not in _STATUT_RELEVE:
        raise ReleveInvalide(f"{ou} : statut inconnu {c.get('statut')!r}")
    out: dict = {"v": _nombre(v), "s": _STATUT_RELEVE[c["statut"]]}
    if c.get("composantes"):
        if out["s"] != "k":
            raise ReleveInvalide(f"{ou} : composantes sans statut « calculé »")
        formule, signes = _formule(c)
        out["f"] = t.txt(_public(formule, ou))
        incl = c.get("composantes_incluses") or {}
        out["k"] = []
        for k, cv in c["composantes"].items():
            if cv.get("valeur_mdh") is None:
                raise ReleveInvalide(f"{ou}/{k} : composante sans valeur")
            comp = {"l": t.txt(incl.get(k, k.replace("_", " ")))}
            if k in signes:
                comp["sg"] = signes[k]
            if unite_ligne == "MDH":
                comp["v"] = _nombre(cv["valeur_mdh"])
            comp.update(_source(cv, t, f"{ou}/{k}"))
            comp.update(_reserves(k, cv, t, ticker, cloture, f"{ou}/{k}"))
            out["k"].append(comp)
    else:
        out.update(_source(c, t, ou))
        if c.get("unite_source"):
            if c["unite_source"] not in UNITES:
                raise ReleveInvalide(f"{ou} : unité imprimée inconnue {c['unite_source']!r}")
            out["u"] = c["unite_source"]
        if c.get("referentiel") and not c.get("referentiel_source"):
            out["rf"] = c["referentiel"]
    out.update(_reserves(cle, c, t, ticker, cloture, ou))
    return out


_REGISTRE_NORMES = json.loads((RACINE / "pipeline" / "normes_comptables.json").read_text(encoding="utf-8"))
LIBELLES_NORMES = _REGISTRE_NORMES["libelles"]


def normes_du_titre(ticker: str) -> dict:
    """{période: code de norme} du registre `pipeline/normes_comptables.json`."""
    return (_REGISTRE_NORMES["titres"].get(ticker) or {}).get("periodes", {})


def construire(releve: dict) -> dict | None:
    """Le fichier compact d'un titre, ou None si le relevé ne porte aucune valeur."""
    if releve.get("schema") != SCHEMA_RELEVE:
        raise ReleveInvalide(f"schéma de relevé inattendu : {releve.get('schema')!r}")
    if releve.get("unite") != "MDH":
        raise ReleveInvalide(f"unité de relevé inattendue : {releve.get('unite')!r}")
    ticker = releve["ticker"]
    banque = releve.get("archetype") == "bank"
    assureur = releve.get("archetype") == "insurance"
    t = _Tables(releve.get("documents") or {})
    connues = {l[0] for l in LIGNES} | NON_PUBLIEES
    vues, presentes = {}, set()
    normes = normes_du_titre(ticker)
    for k, p in releve["periodes"].items():
        if p.get("type") not in ("annuel", "semestriel"):
            raise ReleveInvalide(f"{ticker} {k} : type de période inconnu {p.get('type')!r}")
        inconnues = set(p["donnees"]) - connues
        if inconnues:
            raise ReleveInvalide(f"{ticker} {k} : grandeur(s) inconnue(s) {sorted(inconnues)}, "
                                 "à déclarer dans LIGNES")
        presentes |= set(p["donnees"]) - NON_PUBLIEES
    periodes = {k: dict(p) for k, p in releve["periodes"].items()}
    if not banque and not assureur:
        presentes.add("dette_nette_publiee")      # la ligne existe toujours : une absence se dit
        for p in periodes.values():
            c = p["donnees"].get("dette_nette_publiee") or {}
            ligne = DETTE_AUTRE_BASE.get(c.get("perimetre")) if c.get("autre_perimetre") else None
            if ligne and c.get("valeur_mdh") is not None:
                p["donnees"] = {**p["donnees"], ligne: p["donnees"]["dette_nette_publiee"], "dette_nette_publiee": None}
                presentes.add(ligne)
        if presentes & set(DETTE_AUTRE_BASE.values()) and not any(
                (p["donnees"].get("dette_nette_publiee") or {}).get("valeur_mdh") is not None for p in periodes.values()):
            presentes.discard("dette_nette_publiee")      # rien pour le groupe : une seule ligne, la bonne
    for nom, typ in (("annuel", "annuel"), ("semestriel", "semestriel")):
        pers = sorted(((k, p) for k, p in periodes.items() if p.get("type") == typ),
                      key=lambda kp: kp[1].get("cloture") or kp[0])
        cellules = {}
        for cle, _g, _lib, _libb, unite, _gr, _var in LIGNES:
            if cle in MARGES or cle not in presentes:
                continue
            cellules[cle] = [_cellule(cle, p["donnees"].get(cle), t, ticker, p.get("cloture"),
                                      f"{ticker} {k} {cle}", unite) for k, p in pers]
        vues[nom] = {"periodes": [_periode(k, p) | ({"norme": normes[k]} if k in normes else {})
                                  for k, p in pers], "cellules": cellules}

    # Lignes sans objet partout (dette nette d'une banque) : retirées.
    i_so = {i for i in (t._i_txt.get(_SANS_OBJET), t._i_txt.get(_SANS_OBJET_ASSURANCE)) if i is not None}
    for cle in list(vues["annuel"]["cellules"]):
        if i_so and all(c.get("n") in i_so
                        for v in vues.values() for c in v["cellules"][cle]):
            for v in vues.values():
                del v["cellules"][cle]

    # Calculs : marges, puis variations d'une période à la même période précédente.
    varier = {l[0] for l in LIGNES if l[6]}
    for v in vues.values():
        cel = v["cellules"]
        for cle, (num, den) in MARGES.items():
            if num not in cel or den not in cel:
                continue
            ligne = []
            for a, b in zip(cel[num], cel[den]):
                m = marge(a.get("v"), b.get("v"))
                if m is not None:
                    ligne.append({"v": _nombre(m), "s": "m"})
                else:
                    ligne.append({"n": t.txt(RAISON_TERME if a.get("v") is None or b.get("v") is None
                                             else RAISON_BASE)})
            cel[cle] = ligne
        annee = {int(p["cle"][-4:]): i for i, p in enumerate(v["periodes"])}
        court = {int(k[-4:]) for k, p in releve["periodes"].items()
                 if v is vues["annuel"] and p.get("type") == "annuel" and p.get("duree_mois", 12) != 12}
        for cle in varier & set(cel):
            for an, i in annee.items():
                # Exercice de transition (Laprophan 2024, neuf mois) : pas de variation avec une
                # année pleine, ni l'année courte ni la suivante — elle lirait la durée, pas l'activité.
                # Changement de norme ou de périmètre : la variation lirait la règle, pas l'activité.
                # Le dividende et le nombre d'actions n'en dépendent pas.
                if (an - 1 in annee and not court & {an, an - 1}
                        and (cle in HORS_NORME or v["periodes"][i].get("norme")
                             == v["periodes"][annee[an - 1]].get("norme"))):
                    g = variation(cel[cle][annee[an - 1]].get("v"), cel[cle][i].get("v"))
                    if g is not None:
                        cel[cle][i]["g"] = _nombre(g)
        v["cellules"] = {l[0]: cel[l[0]] for l in LIGNES if l[0] in cel}      # ordre d'affichage
        vals = [c for cle, cs in cel.items() if cle not in MARGES for c in cs]
        docs = {s["d"] for c in vals for s in [c, *c.get("k", [])] if "d" in s}
        v["couverture"] = {"relevees": sum("v" in c for c in vals), "cellules": len(vals),
                           "documents": len(docs)}

    if not any(v["couverture"]["relevees"] for v in vues.values()):
        return None
    lignes = []
    for cle, groupe, lib, lib_banque, unite, graphique, _var in LIGNES:
        if cle not in vues["annuel"]["cellules"]:
            continue
        libelle = lib_banque if (banque and lib_banque) else lib
        if assureur and cle in LIBELLES_ASSURANCE:
            libelle = LIBELLES_ASSURANCE[cle]
        l = {"cle": cle, "libelle": libelle, "groupe": groupe, "unite": unite}
        if graphique:
            l["graphique"] = _BOUTON.get(cle, libelle)
        if cle in MARGES:
            l["calcul"] = {"num": MARGES[cle][0], "den": MARGES[cle][1]}
        lignes.append(l)
    lues = [c for v in vues.values() for cs in v["cellules"].values() for c in cs if "u" in c]
    unites = sorted({c["u"] for c in lues})
    # L'unité imprimée la plus fréquente d'un document se dit une fois, sur le document.
    for i, doc in enumerate(t.documents):
        us = [c["u"] for c in lues if c["d"] == i]
        if us:
            doc["un"] = max(sorted(set(us)), key=us.count)
    for c in lues:
        if c["u"] == t.documents[c["d"]].get("un"):
            del c["u"]
    statuts = sorted({c["s"] for v in vues.values() for cs in v["cellules"].values() for c in cs if "s" in c})
    return {
        "schema": SCHEMA, "ticker": ticker, "nom": releve.get("nom"),
        "archetype": releve.get("archetype"), "unite": "MDH",
        "perimetre": releve.get("perimetre_principal"),
        "releve": f"datasets/etats_financiers/{ticker}.json",
        "statuts": {s: STATUTS[s] for s in statuts},
        "unites": {u: UNITES[u] for u in unites},
        "normes": {n: LIBELLES_NORMES[n] for n in sorted(set(normes.values()))},
        "documents": t.documents, "textes": t.textes, "lignes": lignes, "vues": vues,
    }


def serialiser(obj: dict) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n"


def generer(releves: Path | None = None) -> dict[str, str]:
    """{nom de fichier: contenu} pour tous les relevés, index compris."""
    src = Path(releves) if releves else RELEVES
    sorties, titres = {}, []
    for f in sorted(src.glob("*.json")):
        releve = json.loads(f.read_text(encoding="utf-8"))
        if releve.get("devise") not in (None, "MAD"):
            # Relevé en devise étrangère (ENK, dinars tunisiens) : l'écran affiche « millions de DH »
            # en dur, le publier mentirait sur l'unité. Il reste relevé, il n'est pas publié.
            continue
        compact = construire(releve)
        if compact is None:
            continue
        sorties[f"{compact['ticker']}.json"] = serialiser(compact)
        titres.append(compact["ticker"])
    sorties["index.json"] = serialiser({
        "schema": "etats_publies_index/1",
        "_lecture": "Titres dont l'historique des états financiers est publié "
                    "(datasets/etats_publies/<TICKER>.json), produit par pipeline/etats_publies.py.",
        "titres": titres})
    return sorties


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--verifier", action="store_true",
                    help="n'écrit rien ; échoue si un fichier commité diffère de la sortie du générateur")
    a = ap.parse_args(argv)
    sorties = generer()
    ecarts = []
    if a.verifier:
        for nom, contenu in sorties.items():
            f = SORTIE / nom
            if not f.exists() or f.read_text(encoding="utf-8") != contenu:
                ecarts.append(nom)
        ecarts += [f.name for f in SORTIE.glob("*.json") if f.name not in sorties]
    else:
        SORTIE.mkdir(parents=True, exist_ok=True)
        for nom, contenu in sorties.items():
            (SORTIE / nom).write_text(contenu, encoding="utf-8")
        # Un fichier dont le relevé a disparu n'est pas supprimé ici (on archive,
        # on ne supprime pas) : il est signalé, et l'index ne le cite plus.
        ecarts += [f.name for f in SORTIE.glob("*.json") if f.name not in sorties]
    for nom, contenu in sorted(sorties.items()):
        o = len(contenu.encode("utf-8"))
        z = poids_compresse(contenu)
        trop = o > POIDS_MAX or z > POIDS_GZ_MAX
        print(f"  {nom:<12} {o:>6} octets, {z:>6} compressés" + ("  ⚠ au-dessus du plafond" if trop else ""))
    if ecarts:
        print(("À RÉGÉNÉRER (python3 pipeline/etats_publies.py) : " if a.verifier
               else "SANS RELEVÉ, à archiver à la main : ") + ", ".join(sorted(ecarts)))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
