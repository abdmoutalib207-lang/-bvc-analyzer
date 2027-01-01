#!/usr/bin/env python3
"""L'état du marché, séance par séance — ce que la source donnait sans qu'on le lise.

⚠️ CE QUE CE MODULE RÉPARE
──────────────────────────
L'endpoint `INDICE-SYNTHESE` de CDG sert **trente champs**. Le moteur en lisait
**trois** : le cours, la variation et la date. Tout le reste partait à la
poubelle à chaque run, quatre fois par jour ouvré, depuis le 28/08.

Le CLAUDE.md le signalait pourtant dès ce jour-là :

    « L'endpoint livre en prime la largeur de marché — hausses, baisses,
      inchangés, nombre de valeurs — NON EXPLOITÉE pour l'instant. »

Un an de données perdu tient dans ce « pour l'instant ».

⚠️ ET UN DÉFAUT DOCUMENTÉ QUE CES CHAMPS CORRIGENT
Le `WeightEngine` porte ce commentaire : « le projet ne stocke aucun historique
de l'indice, donc le YTD réel n'est pas calculable aujourd'hui ». Deux régimes
de pondération — marché baissier sous −5 %, marché haussier au-delà de +10 % —
sont donc **morts depuis l'origine du projet**.

La source fournit l'ancrage : `CoursPremiereCotation` donne la clôture du
31/12/2025. Ce n'était pas incalculable, c'était non lu.

⚠️ **MAIS LE CHAMP TOUT FAIT DE LA SOURCE EST DÉCALÉ D'UNE SÉANCE.**
`VariationAnneeP` décrit `CoursVeille`, pas `Cours` — l'arithmétique de la
charge utile le prouve seule : `CoursPremiereCotation + VariationAnneeV`
redonne `CoursVeille` au dix-millième. Le recopier a fait publier −4,27 %
pour la séance du 24/09, qui est le YTD du **23/09** ; le vrai vaut −5,19 %.
Le module le **recalcule** donc depuis `cours` et l'ancrage (voir `_ytd()`),
et conserve le champ brut sous `ytd_pct_source_veille` pour qu'on puisse
constater l'écart au lieu de le supposer.

⚠️ CE MODULE NE TOUCHE À AUCUN SCORE
Il collecte et il historise. Rien d'autre. Faire entrer la largeur de marché
dans la note exigerait un backtesting et un accord explicite (R8) — et un
historique, qui n'existera que dans quelques semaines. **On ne peut pas mesurer
ce qu'on n'a pas encore enregistré**, et c'est précisément pourquoi il faut
commencer à enregistrer aujourd'hui.

LA LARGEUR DE MARCHÉ, ET POURQUOI ELLE COMPTE
Au 24/09 : 16 hausses, 42 baisses, 10 inchangées sur 68 valeurs traitées. Un
indice peut monter porté par trois grosses capitalisations pendant que le
marché recule — la variation seule ne le dit pas, la largeur si.

C'est le type de mesure sur lequel d'autres terminaux bâtissent un « sentiment
de marché » sans analyser une seule ligne de texte. Elle arrive chaque jour,
sans corpus à exporter et sans question de vie privée.
"""

from __future__ import annotations

import json
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
CHEMIN = RACINE / "pipeline" / "marche_history.json"

# Les champs retenus, et la raison de chacun. On ne stocke pas les trente :
# `PTO`, `PTC`, `Etat` ou `DateJour` ne décrivent pas la séance, et une série
# qui garde tout finit par ne plus rien dire.
CHAMPS = {
    "cours":            "Cours",
    "variation_pct":    "VariationP",
    "variation_val":    "VariationV",
    # ── la largeur de marché : combien de titres montent, baissent, stagnent
    "hausses":          "NbrHausse",
    "baisses":          "NbrBaisse",
    "inchanges":        "NbrInchange",
    "valeurs_traitees": "NbrValeur",
    # ── l'activité réelle
    "transactions":     "NbrTransaction",
    "titres_echanges":  "QteEchange",
    "volume_mad":       "Volume",
    # ── la position dans la séance et dans l'année
    "plus_bas":         "PlusBas",
    "plus_haut":        "PlusHaut",
    "cours_veille":     "CoursVeille",
    "plus_haut_annee":  "PlusHautAnnee",
    "plus_bas_annee":   "PlusBasAnnee",
    # ⚠️ Le YTD servi par la source — celui que le WeightEngine croyait
    # incalculable, et qui neutralisait deux régimes de pondération.
    # ⚠️ `ytd_pct` N'EST PLUS LU DANS LA SOURCE — il est RECALCULÉ par
    # `_ytd()`. Le champ `VariationAnneeP` décrit `CoursVeille`, donc la
    # séance PRÉCÉDENTE, et le recopier décalait le terminal d'une séance.
    # On garde `VariationAnneeP` sous son nom propre pour pouvoir constater
    # l'écart plutôt que de le supposer.
    "ytd_pct_source_veille": "VariationAnneeP",
    "cloture_annee_precedente": "CoursPremiereCotation",
    "capitalisation":   "Capitalisation",
}

# Entiers par nature : un nombre de hausses ne vaut pas 16,0.
ENTIERS = {"hausses", "baisses", "inchanges", "valeurs_traitees",
           "transactions", "titres_echanges"}


def _nombre(v, entier=False):
    """Un nombre, ou None. `None` signifie « la source ne l'a pas donné »."""
    if v is None or isinstance(v, bool):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return int(round(f)) if entier else round(f, 4)


def extraire(ligne: dict) -> dict:
    """Les champs utiles d'une réponse `INDICE-SYNTHESE`. Fonction pure.

    ⚠️ Un champ absent devient `None` et non 0. Zéro hausse est une séance
    de marché réelle — et grave — tandis que « on ne sait pas » n'en est pas
    une. Les confondre ferait passer une panne de source pour un krach.
    """
    if not isinstance(ligne, dict):
        return {}
    etat = {nom: _nombre(ligne.get(src), nom in ENTIERS)
            for nom, src in CHAMPS.items()}
    etat["ytd_pct"] = _ytd(etat)
    if ligne.get("_source"):                 # relais, quand la source de tête est muette
        etat["source"] = ligne["_source"]
    # ⚠️ 14/10/2026 — SYNTHÈSE PAS ENCORE CONSOLIDÉE. Relevé à 09:46, seize
    # minutes après l'ouverture : MASI +0,69 %, 142 transactions comptées, mais
    # `Volume` = 0, `NbrValeur` = 0, `NbrHausse` = `NbrBaisse` = 0 et
    # `QteEchange` absent. À 09:57, la même source servait 2,66 M DH sur 44
    # valeurs. Des opérations ont eu lieu ; ces zéros ne mesurent rien. Les
    # publier faisait lire « 0 DH échangé, aucune valeur traitée » un jour de
    # hausse (R9). Ces champs deviennent inconnus, et on dit pourquoi.
    if partielle(etat):
        for k in ("volume_mad", "titres_echanges", "hausses", "baisses",
                  "inchanges", "valeurs_traitees"):
            etat[k] = None
        etat["synthese_partielle"] = True
    return etat


def partielle(etat: dict) -> bool:
    """Vrai si la source compte des transactions sans servir ni volume ni
    valeurs traitées : la synthèse n'est pas encore consolidée."""
    return bool((etat.get("transactions") or 0) > 0
                and not etat.get("volume_mad")
                and not etat.get("valeurs_traitees"))


def _ytd(etat: dict):
    """La performance annuelle de la clôture QUE NOUS PUBLIONS.

    ⚠️ LE CHAMP `VariationAnneeP` DE LA SOURCE DÉCRIT LA VEILLE, PAS LE JOUR.
    Établi le 25/09/2026 par l'arithmétique de la charge utile elle-même :

        CoursPremiereCotation + VariationAnneeV = CoursVeille   ← exactement
        1485,6472           + (−191,4898)      = 1294,1574      (MASI 20)
        18846,3502          + (−977,2931)      = 17869,0571     (MASI)

    Ce n'est pas `Cours` qui entre dans le calcul, c'est `CoursVeille`.

    **Conséquence, et elle était publiée.** Le terminal affichait −4,27 % pour
    la séance du 24/09. C'est le YTD de la clôture du **23/09** : la base
    annuelle valant 18 846,3502, −4,27 % donne 18 042,45 contre une clôture
    réelle du 23/09 à 18 040,73 — 0,01 % d'écart. Le vrai YTD du 24/09 vaut
    **−5,19 %**. Un décalage d'une séance, invisible et permanent.

    ⚠️ La parade n'est pas de corriger le décalage, c'est de **ne plus recopier
    un champ dérivé quand on a de quoi le calculer**. `CoursPremiereCotation`
    donne l'ancrage au 31/12, `cours` donne la clôture : le quotient est exact
    et porte sur la séance que nous publions, par construction.

    Renvoie `None` si l'ancrage manque — jamais une valeur approchée.
    """
    cours, base = etat.get("cours"), etat.get("cloture_annee_precedente")
    if not cours or not base:
        return None
    return round((cours / base - 1) * 100, 2)


# ── La base annuelle, confrontée à NOTRE clôture du 31 décembre ────────────
# ⚠️ 01/01/2027. `CoursPremiereCotation` est cru sur parole : si la source
# tarde à le remettre à neuf, la première séance de janvier publierait la
# baisse de TOUTE l'année passée (MASI : 18 846,35 → 16 321,97, soit environ
# −13 %) sous « depuis le 1er janvier ». On exige donc qu'il soit la clôture
# de décembre que nous avons enregistrée nous-mêmes.
#
# Écart toléré : 0,01 %, soit au plus 0,01 point sur le chiffre publié.
# Il absorbe l'arrondi (18 846,35 contre 18 846,3502), rien d'autre.
TOLERANCE_BASE = 1e-4
CHEMIN_MASI = RACINE / "pipeline" / "masi_history.json"
MOTIF_BASE_PERIMEE = ("base annuelle de la source différente de la clôture "
                      "de fin décembre enregistrée")
MOTIF_BASE_ABSENTE = "base annuelle non servie par la source"
MOTIF_BASE_INCONNUE = "clôture de fin décembre non enregistrée, base annuelle invérifiable"


def cloture_de_decembre(jour: str, indice: str = "MASI", chemin: Path | None = None):
    """La dernière clôture de l'année qui PRÉCÈDE `jour`, ou None.

    Une dernière séance antérieure au 20 décembre n'est pas une clôture
    d'année : la série s'est arrêtée avant, on ne sait pas."""
    annee = int(str(jour)[:4]) - 1
    if indice == "MASI":
        serie = _charger(Path(chemin) if chemin else CHEMIN_MASI)
    else:
        try:
            p = Path(chemin) if chemin else CHEMIN
            serie = json.loads(p.read_text(encoding="utf-8")).get("clotures_masi20") or {}
        except (OSError, json.JSONDecodeError, AttributeError):
            serie = {}
    jours = [d for d in serie if f"{annee}-12-20" <= d <= f"{annee}-12-31"]
    return _nombre(serie[max(jours)]) if jours else None


def controler_base(base, jour: str, indice: str = "MASI", chemin: Path | None = None):
    """Le motif pour lequel la performance annuelle ne se publie pas, ou None."""
    if not base:
        return MOTIF_BASE_ABSENTE
    attendue = cloture_de_decembre(jour, indice, chemin)
    if not attendue:
        return MOTIF_BASE_INCONNUE
    if abs(base / attendue - 1) > TOLERANCE_BASE:
        return MOTIF_BASE_PERIMEE
    return None


def ytd_controle(etat: dict, jour: str, indice: str = "MASI",
                 chemin: Path | None = None) -> dict:
    """{ytd_pct} si la base est la bonne, sinon {ytd_pct: None, ytd_motif}."""
    motif = controler_base(etat.get("cloture_annee_precedente"), jour, indice, chemin)
    return {"ytd_pct": None, "ytd_motif": motif} if motif else {"ytd_pct": etat.get("ytd_pct")}


def enregistrer_masi20(cours, jour: str, chemin: Path | None = None) -> bool:
    """Garde la dernière clôture du MASI 20 de chaque année — une ligne par an.

    Le MASI a son historique ; le MASI 20 n'en avait aucun, et sa base de
    janvier n'aurait pu être confrontée à rien."""
    p = Path(chemin) if chemin else CHEMIN
    jour, cours = str(jour or "")[:10], _nombre(cours)
    if not cours or len(jour) < 10:
        return False
    try:
        charge = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    serie = charge.get("clotures_masi20") or {}
    if any(d[:4] == jour[:4] and d > jour for d in serie) or serie.get(jour) == cours:
        return False
    serie = {d: v for d, v in serie.items() if d[:4] != jour[:4]}
    serie[jour] = cours
    charge["clotures_masi20"] = dict(sorted(serie.items()))
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(charge, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)
    return True


def largeur(etat: dict) -> dict:
    """Ce que la largeur de marché dit, sous une forme comparable.

    `ratio` va de −1 (tout baisse) à +1 (tout monte). Les inchangés comptent
    dans le dénominateur : un marché où rien ne bouge n'est pas un marché
    haussier, et les exclure gonflerait le ratio des séances calmes.
    """
    if etat.get("synthese_partielle"):
        return {"ratio": None,
                "_lecture": (f"synthèse de séance pas encore consolidée : "
                             f"{etat.get('transactions')} transactions comptées, "
                             f"largeur et volume non encore servis")}
    h, b, i = (etat.get(k) for k in ("hausses", "baisses", "inchanges"))
    if h is None or b is None:
        return {"ratio": None, "_lecture": "largeur non servie par la source"}
    total = h + b + (i or 0)
    if not total:
        return {"ratio": None, "_lecture": "aucune valeur traitée"}
    ratio = (h - b) / total
    return {
        "ratio": round(ratio, 4),
        "participation_pct": round(100 * (h + b) / total, 1),
        "_lecture": (f"{h} hausses contre {b} baisses sur {total} valeurs — "
                     + ("marché porteur" if ratio > 0.2 else
                        "marché en repli" if ratio < -0.2 else
                        "marché partagé")),
    }


def _charger(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8")).get("seances") or {}
    except (OSError, json.JSONDecodeError, AttributeError):
        return {}


def enregistrer(ligne: dict, asof: str, chemin: Path | None = None,
                aujourd_hui: str | None = None) -> bool:
    """Ajoute ou rafraîchit l'état d'une séance.

    ⚠️ MÊME RÈGLE QUE POUR L'INDICE, ET POUR LA MÊME RAISON. Une séance PASSÉE
    est gravée ; la séance DU JOUR se rafraîchit. Le 24/09, `masi_history`
    appliquait la règle inverse — « ajout seulement » — et gardait la valeur du
    run de 11h40 : trois séances sur cinq en sont sorties fausses, jusqu'à
    256 points d'écart. On ne refait pas l'erreur ici.

    Renvoie True si la série a changé.
    """
    p = Path(chemin) if chemin else CHEMIN
    etat = extraire(ligne)
    if not etat.get("cours") or not asof or len(str(asof)) < 10:
        return False
    jour = str(asof)[:10]
    etat.update(ytd_controle(etat, jour))

    if aujourd_hui is None:
        import sys
        from datetime import datetime, timedelta, timezone
        sys.path.insert(0, str(RACINE))
        from bvc_config import decalage_maroc
        n = datetime.now(timezone.utc)
        aujourd_hui = (n + timedelta(hours=decalage_maroc(n.date()))).strftime("%Y-%m-%d")

    seances = _charger(p)
    connu = seances.get(jour)
    if connu is not None:
        # ⚠️ 17/11/2026 — UNE SÉANCE ÉCHUE GRAVÉE SUR UN RELEVÉ DE MI-SÉANCE.
        # Le 16/11, le run de 14h56 a enregistré 48,3 M DH ; les runs suivants
        # ont été refusés par la garde, et passé minuit la séance était
        # « passée », donc gravée à 48,3 M quand CDG en servait 135,6 M. Le
        # verrou s'entretenait lui-même : la garde comparait les titres à ce
        # chiffre faux et refusait chaque passage. Un volume cumulé ne recule
        # jamais dans une séance : la DERNIÈRE séance enregistrée accepte
        # donc, même échue, un état de volume STRICTEMENT plus grand. Une
        # clôture définitive ne peut pas être dépassée ; elle n'est plus réécrite.
        derniere = jour == max(seances)
        plus_avance = (etat.get("volume_mad") or 0) > (connu.get("volume_mad") or 0)
        if jour != aujourd_hui and not (derniere and plus_avance):
            return False
        for k in ("hors_registre", "volume_hors_registre_dh"):
            if k in connu and k not in etat:
                etat[k] = connu[k]
        if connu == etat:
            return False
        # ⚠️ 09/10/2026 : CDG a servi, d'un run à l'autre, deux relevés de la
        # même séance close — 122,65 puis 129,04 M DH, puis de nouveau 122,65
        # (bulletin : 129,04). Un volume cumulé ne recule pas dans une
        # séance : un état qui en annonce moins est plus ancien que celui
        # déjà enregistré, on garde ce dernier EN ENTIER (largeur comprise,
        # pour ne pas mélanger deux relevés).
        if (connu.get("volume_mad") or 0) > (etat.get("volume_mad") or 0):
            return False
    seances[jour] = etat

    charge = {}
    if p.exists():
        try:
            charge = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            charge = {}
    charge.update({
        "_note": ("État du marché par séance, depuis INDICE-SYNTHESE (CDG). "
                  "Une séance PASSÉE n'est jamais réécrite ; celle DU JOUR se "
                  "rafraîchit jusqu'au dernier run. ⚠️ Ces champs ne sont PAS "
                  "utilisés par le score : ils sont collectés pour qu'une "
                  "mesure devienne possible — on ne peut pas mesurer ce qu'on "
                  "n'a pas enregistré."),
        "_champs": {
            "hausses/baisses/inchanges": "largeur de marché — un indice peut "
                                         "monter porté par trois valeurs "
                                         "pendant que le marché recule",
            "ytd_pct": "⚠️ servi par la source. Le WeightEngine le croyait "
                       "incalculable et neutralisait deux régimes de "
                       "pondération depuis l'origine.",
        },
        "seances": dict(sorted(seances.items())),
    })
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(charge, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)
    return True


def annoter_hors_registre(jour: str, lignes: list, chemin: Path | None = None,
                          connus=None) -> bool:
    """Inscrit, sur la DERNIÈRE séance enregistrée, les titres cotés que notre
    registre ne connaît pas encore, avec leur montant (`Volumes` de CDG).

    ⚠️ 17/11/2026 — JET ENERGY (NRJ), introduite le 16/11, a échangé 17,15 M DH
    dès sa première séance. La synthèse de CDG la compte, nos 80 fiches non :
    la somme des titres ne recoupait plus le volume de la séance et la garde a
    refusé toutes les publications. L'écart n'était pas une erreur, c'était un
    titre nouveau : on le DIT, chiffré, au lieu de le subir. Ajouter le titre
    au registre reste une décision à part (R2).
    """
    p = Path(chemin) if chemin else CHEMIN
    seances = _charger(p)
    if not seances or jour not in seances or jour != max(seances):
        return False
    propres = [{"code": l.get("code"), "libelle": l.get("libelle"),
                "echange_dh": round(float(l.get("echange_dh") or 0), 2),
                "qte": int(l.get("qte") or 0)} for l in (lignes or [])
               if (l.get("echange_dh") or 0) > 0]
    # Une liste vide n'efface pas une annotation existante : elle peut venir
    # d'un passage où CDG n'a pas répondu (relecture du 17/11). Le titre ne
    # disparaît pas de la séance qu'il a déjà cotée — SAUF s'il est entré au
    # registre (`connus`, codes officiels) : il est alors compté parmi nos
    # fiches, et le garder ici le compterait deux fois (NRJ, 17/11/2026).
    if not propres and seances[jour].get("hors_registre"):
        connus = set(connus or ())
        propres = [l for l in seances[jour]["hors_registre"] if l.get("code") not in connus]
        if len(propres) == len(seances[jour]["hors_registre"]):
            return False
    etat = dict(seances[jour])
    etat["hors_registre"] = propres
    etat["volume_hors_registre_dh"] = round(sum(l["echange_dh"] for l in propres), 2)
    if etat == seances[jour]:
        return False
    seances[jour] = etat
    charge = json.loads(p.read_text(encoding="utf-8"))
    charge["seances"] = dict(sorted(seances.items()))
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(charge, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)
    return True


def dernier(chemin: Path | None = None) -> dict | None:
    """L'état de la dernière séance enregistrée, largeur comprise."""
    s = _charger(Path(chemin) if chemin else CHEMIN)
    if not s:
        return None
    jour = max(s)
    return {"date": jour, **s[jour], "largeur": largeur(s[jour])}


def profondeur(chemin: Path | None = None) -> int:
    return len(_charger(Path(chemin) if chemin else CHEMIN))


def main() -> int:
    d = dernier()
    print(json.dumps({"profondeur": profondeur(), "derniere_seance": d},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
