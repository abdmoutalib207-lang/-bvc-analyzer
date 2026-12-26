#!/usr/bin/env python3
"""Contrôle qu'une séance cotée a bien été enregistrée, et alerte sinon.

Le critère de succès du projet est « un run J+1 réussi chaque soir, publié
avant 8h00, trente jours consécutifs sans échec ». Ce critère n'était pas
mesurable : rien ne prévenait quand un run manquait. Il fallait que quelqu'un
regarde.

Ce script est ce quelqu'un. Il tourne après le filet de sécurité de 18h, et
sort en code 1 si la séance du jour n'est pas correctement gravée — ce qui
fait échouer le workflow, et GitHub envoie alors un courriel au propriétaire
du dépôt. Pas de service tiers, pas de secret à gérer : l'alerte passe par le
seul canal déjà en place.

⚠️ Il ne commite rien. Le quota de publication de GitHub Pages est la
ressource rare du projet — un contrôle qui produirait un commit par jour
consommerait ce qu'il est censé protéger.

Un jour sans séance — week-end ou férié à date fixe — n'est pas un échec :
le script sort alors en 0 sans rien dire.
"""

import json
import math
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

RACINE = Path(__file__).parent.parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).parent))

from bvc_config import TICKERS_ACTIFS, decalage_maroc, plafond_variation_pct    # noqa: E402
from recoupements import mouvement_sans_volume          # noqa: E402
from seance import derniere_seance_connue                # noqa: E402

# ⚠️ PAS `ZoneInfo`. Voir le bloc sur `_fuseau()` plus bas : la base de
# fuseaux du conteneur, figée en avril 2025, ignorait le passage du Maroc à
# UTC+0 du 20/09/2026. Le fuseau se lit dans le registre `DECALAGES_MAROC`.
def _maintenant_local() -> datetime:
    """L'heure locale marocaine, d'après le registre."""
    n = datetime.now(timezone.utc)
    return n.astimezone(timezone(timedelta(hours=decalage_maroc(n.date()))))

# En deçà, la séance n'a pas été collectée : un jour coté normal grave une
# bougie pour environ soixante-dix titres. Le seuil laisse la marge d'une
# source partiellement défaillante sans laisser passer un run à vide.
MIN_BOUGIES = 50
MIN_PRIX_DU_JOUR = 50
# Titres portant un bloc `score_bvc` (calcul tout ou rien : 80 ou 0 en pratique).
MIN_SCORE_BVC = 50


# Écart maximal toléré entre aujourd'hui et la dernière séance enregistrée.
# Cinq jours couvrent le plus long enchaînement réel : les 20 et 21/08 étaient
# fériés, suivis du week-end, soit cinq jours entre le 19 et le 24.
# Au-delà, ce n'est plus un calendrier chargé, c'est un pipeline arrêté.
JOURS_SANS_SEANCE_MAX = 5

# Heure de clôture de la Bourse de Casablanca.
HEURE_CLOTURE = (15, 30)

# ⚠️ LE DÉCALAGE VIENT DU REGISTRE, PAS D'UNE CONSTANTE ET PAS DU SYSTÈME.
#
# Ce fichier a porté `UTC_PLUS_1 = timezone(timedelta(hours=1))` écrit en dur,
# et c'était faux. Le Maroc est passé à UTC+0 le dimanche 20/09/2026 à minuit ;
# pendant trois séances le contrôle a placé la clôture une heure trop tôt et
# aurait accepté un fichier qui ne la contenait pas.
#
# ⚠️ J'avais eu l'avertissement et je l'ai mal lu. Deux tests passaient en
# local et échouaient en intégration avec exactement une heure d'écart. J'en ai
# conclu que le runner GitHub avait une base de fuseaux périmée et j'ai forcé
# UTC+1. C'était l'inverse : le runner était à jour.
#
# Ni la constante ni `ZoneInfo` ne conviennent — la première ignore les
# décrets, la seconde dépend d'une base dont on ne maîtrise ni la version ni la
# fraîcheur. Le décalage est un FAIT DÉCLARÉ : il vit dans `DECALAGES_MAROC`.
def _fuseau(jour) -> timezone:
    """Le fuseau du Maroc à la date donnée, d'après le registre."""
    return timezone(timedelta(hours=decalage_maroc(jour)))


def derniere_cloture_ecoulee(maintenant: datetime) -> datetime:
    """Le dernier 15h30 Casablanca déjà passé, à l'instant donné.

    Fonction pure : elle ne lit ni fichier ni réseau.

    ⚠️ POURQUOI ELLE EXISTE — LE CHIEN DE GARDE A DIT « TOUT VA BIEN » LES DEUX
    JOURS OÙ LE PRODUIT ÉTAIT CASSÉ
    ────────────────────────────────────────────────────────────────────────
        18/09 21h07   contrôle VERT.   data.json écrit à 04h44, portant le 16/09.
                      La séance du 18 avait eu lieu et n'était nulle part.
        21/09 22h07   contrôle VERT.   data.json écrit à 11h44, annonçant 60
                      titres « au 21/09 » — des cours figés EN PLEINE SÉANCE,
                      clôtures et volumes tronqués. BCP publiait 1 337 titres
                      échangés quand la séance en avait vu 469 537.

    Les douze contrôles vérifiaient la présence, la cohérence, les bornes.
    Aucun ne demandait la seule chose qui tranche : **un fichier écrit à 11h44
    ne peut pas contenir la clôture de 15h30.** C'est une comparaison de deux
    dates, et elle aurait attrapé les deux jours.

    ⚠️ ET ELLE NE CRIE PAS AU LOUP UN JOUR FÉRIÉ. Le moteur tourne les jours
    fériés comme les autres et réécrit `data.json` — avec les mêmes cours, mais
    avec un horodatage frais. Le contrôle ne demande pas « la Bourse a-t-elle
    coté ? », question à laquelle nous ne savons pas répondre sans calendrier
    lunaire, mais « le moteur a-t-il tourné depuis la dernière clôture ? », à
    laquelle l'horloge répond seule. C'est le même raisonnement que pour les
    séances fantômes du 14/08 : déduire des données, jamais d'une liste.
    """
    # ⚠️ On raisonne dans le décalage FIXE UTC+1, celui que le moteur écrit.
    # `maintenant` peut arriver naïf ou dans n'importe quel fuseau ; ce qui
    # compte est l'instant, pas l'étiquette.
    # Le fuseau dépend de la DATE, et la date du fuseau. On tranche par la
    # date UTC : les deux ne divergent qu'entre minuit et 1h du matin, où le
    # décalage vaut de toute façon la même chose des deux côtés.
    if maintenant.tzinfo is None:
        maintenant = maintenant.replace(tzinfo=timezone.utc)
    fuseau = _fuseau(maintenant.astimezone(timezone.utc).date())
    ici = maintenant.astimezone(fuseau)
    cloture = ici.replace(hour=HEURE_CLOTURE[0], minute=HEURE_CLOTURE[1],
                          second=0, microsecond=0)
    if ici < cloture:
        cloture -= timedelta(days=1)
    return cloture


def horodatage_couvre_la_cloture(horodatage: str,
                                 maintenant: datetime) -> tuple[bool, str]:
    """Le fichier a-t-il été écrit après la dernière clôture écoulée ?

    Renvoie (verdict, détail lisible). Fonction pure, et c'est volontaire :
    la DÉCISION doit être éprouvable seule.

    ⚠️ ELLE EXISTE PARCE QU'UN MUTANT A SURVÉCU. La première version comparait
    les dates à l'intérieur de la liste des contrôles, et mes tests ne
    vérifiaient que la présence de la ligne dans le source. Inverser `>=` en
    `<=` — donc accepter exactement ce qu'on voulait refuser — ne faisait
    rougir aucun test. **Vérifier qu'une ligne existe n'est pas vérifier
    qu'elle fonctionne.**

    Un horodatage illisible ou absent vaut échec : on ne présume pas de
    l'innocence d'un fichier qui ne sait pas dire quand il a été écrit.
    """
    cloture = derniere_cloture_ecoulee(maintenant)
    try:
        ecrit = datetime.fromisoformat(horodatage)
    except (TypeError, ValueError):
        return False, f"horodatage illisible : {horodatage or 'absent'}"
    if ecrit.tzinfo is None:
        ecrit = ecrit.replace(tzinfo=cloture.tzinfo)
    ecrit = ecrit.astimezone(cloture.tzinfo)
    detail = (f"écrit le {ecrit:%d/%m à %Hh%M}, clôture du "
              f"{cloture:%d/%m à %Hh%M}")
    if ecrit < cloture:
        return False, detail + (" — le fichier est ANTÉRIEUR à la clôture "
                                "qu'il prétend porter")
    return True, detail


def _seance_de_reference():
    """La source extérieure détermine la séance attendue, pas le dépôt."""
    from pipeline.seance_source import derniere_seance_source
    derniere = derniere_seance_source()
    if not derniere:
        return None, 0
    ecart = (_maintenant_local().date()
             - datetime.strptime(derniere, "%Y-%m-%d").date()).days
    return derniere, ecart


INTITULE_SEMAINE = "Score BVC de la semaine close : une seule semaine, la dernière terminée"


def _controle_semaine(blocs: dict, jour) -> tuple:
    from datetime import date, timedelta
    if not blocs:
        return INTITULE_SEMAINE, False, "aucun bloc score_bvc"
    sans = sorted(t for t, b in blocs.items() if not isinstance(b.get("semaine"), dict))
    if sans:
        return INTITULE_SEMAINE, False, f"{len(sans)} titres sans semaine : {sans[:8]}"
    fins = {b["semaine"].get("fin") for b in blocs.values()}
    if len(fins) != 1:
        return INTITULE_SEMAINE, False, f"plusieurs semaines : {sorted(map(str, fins))}"
    fin = next(iter(fins))
    try:
        f = date.fromisoformat(str(fin))
    except ValueError:
        return INTITULE_SEMAINE, False, f"date illisible : {fin}"
    j = jour if isinstance(jour, date) else date.fromisoformat(str(jour)[:10])
    lundi = j - timedelta(days=j.weekday()) if j.weekday() < 5 else j + timedelta(days=7 - j.weekday())
    # Une séance du vendredi clôt SA semaine (25/12/2026) : le soir venu, une
    # semaine antérieure veut dire que la bascule n'a pas eu lieu.
    # Vendredi férié : le jeudi peut clore la semaine (dès le vendredi 15 h 45).
    from bvc_config import est_ferie_prevu
    jeudi_dernier = j.weekday() == 3 and est_ferie_prevu((j + timedelta(days=1)).isoformat())
    ok = (f == j) if j.weekday() == 4 else (
        (f == j and jeudi_dernier) or (f.weekday() < 5 and (lundi - f).days <= 10 and f < lundi))
    return INTITULE_SEMAINE, ok, f"semaine close le {fin}" if ok else f"semaine du {fin} pour la séance du {j}"


def _controles(jour, ecart):
    """Liste de (intitulé, réussi, détail). Aucun effet de bord."""
    resultats = []

    def ajouter(intitule, ok, detail=""):
        resultats.append((intitule, bool(ok), detail))

    ajouter(f"séance récente ({JOURS_SANS_SEANCE_MAX} jours au plus)",
            ecart <= JOURS_SANS_SEANCE_MAX,
            f"dernière séance le {jour}, il y a {ecart} jour(s)")

    # ── data.json ────────────────────────────────────────────────────────
    try:
        data = json.loads((RACINE / "data.json").read_text(encoding="utf-8"))
    except Exception as e:
        ajouter("data.json lisible", False, str(e))
        return resultats

    lignes = data.get("tickers") or []
    if isinstance(lignes, dict):
        lignes = list(lignes.values())
    titres = {x.get("symbol"): x for x in lignes if x.get("symbol")}
    ajouter("data.json lisible", True, f"{len(titres)} titres")

    # `updated` est l'heure du RUN, pas la date de la séance. Les deux
    # diffèrent dès qu'un jour n'est pas coté : le 25/08, férié, le pipeline
    # tournait bien et republiait la séance du 24. Exiger l'égalité faisait
    # échouer le contrôle alors que le moteur se comportait parfaitement.
    # Ce qui importe est que le fichier ait été régénéré récemment.
    horodatage = str(data.get("updated") or "")
    try:
        age_h = (_maintenant_local()
                 - datetime.fromisoformat(horodatage)).total_seconds() / 3600
    except Exception:
        age_h = 1e9
    ajouter("data.json régénéré depuis moins de 24 h", age_h <= 24,
            f"{horodatage or 'absent'} ({age_h:.1f} h)" if age_h < 1e8
            else (horodatage or "absent"))

    # ⚠️ LE CONTRÔLE QUI MANQUAIT, ET QUI AURAIT VU LES DEUX PANNES.
    # Un fichier écrit avant la clôture ne peut pas la contenir. Voir
    # `derniere_cloture_ecoulee()` pour le détail des 18 et 21/09.
    apres_cloture, detail = horodatage_couvre_la_cloture(
        horodatage, _maintenant_local())
    ajouter("data.json écrit après la dernière clôture", apres_cloture, detail)

    asof = Counter((x.get("_meta") or {}).get("prix_asof") for x in titres.values())
    du_jour = asof.get(jour, 0)
    ajouter(f"prix de la séance ({MIN_PRIX_DU_JOUR} minimum)",
            du_jour >= MIN_PRIX_DU_JOUR, f"{du_jour} titres au {jour}")

    sources = Counter((x.get("_meta") or {}).get("source_prix") for x in titres.values())
    replis = sources.get("static", 0) + sources.get("data_json_precedent", 0)
    ajouter("sources de prix réelles", replis <= 5,
            f"{sources.get('idbourse', 0)} idbourse · {sources.get('medias24', 0)} "
            f"medias24 · {replis} replis muets")

    absents = [t for t in TICKERS_ACTIFS if not (titres.get(t, {}).get("price") or 0) > 0]
    ajouter("les 19 titres MASI 1 ont un prix", not absents, absents or "tous présents")

    # ⚠️ LE SCORE PUBLIÉ EST LE SCORE BVC — 06/11/2026 (lot 1 du retrait de la
    # note v5.3, décision d'Abd Moutalib). Le contrôle bloquant « score v5.3
    # dans [0, 10] » porte désormais sur le Score BVC, sur 100, pour chaque
    # titre qui a une VALEUR : PARTIEL et NON_CALCULABLE n'en ont pas, et c'est
    # légitime. Une valeur qui n'est pas un nombre fini est hors bornes.
    def _hors_100(v):
        return (isinstance(v, bool) or not isinstance(v, (int, float))
                or not math.isfinite(v) or not 0 <= v <= 100)
    blocs = {t: x["score_bvc"] for t, x in titres.items() if isinstance(x.get("score_bvc"), dict)}
    hors = [t for t, b in blocs.items() if b.get("valeur") is not None and _hors_100(b["valeur"])]
    ajouter("Score BVC dans [0, 100] pour chaque titre qui a une valeur", not hors,
            hors or "conforme")

    # 17/11/2026 — SCORE DE LA SEMAINE CLOSE (décision d'Abd Moutalib). Une
    # panne du calcul hebdomadaire laisse le score du jour en place sans
    # bruit : on exige que chaque bloc porte sa semaine, la même pour tout le
    # marché, un jour ouvré de la semaine précédant celle de la séance.
    ajouter(*_controle_semaine(blocs, jour))

    # Note fondamentale par famille (11/10/2026, mode comparaison). Deux lignes,
    # de nature DIFFÉRENTE :
    #  · BLOQUANT : les fichiers dont la note dépend (fondamentaux, BPA, faits
    #    financiers, résultats S1) existent et ne sont pas effondrés — une panne
    #    des SOURCES. Jamais l'abstention d'un titre : elle est légitime.
    #  · AVERTISSEMENT (jamais un échec) : les titres du MASI 1 sans note par
    #    famille, avec le motif publié.
    from pipeline.smart_money.fond_score_sectoriel import (
        charger_sources, masi1_sans_note, problemes_sources)
    try:
        pannes = problemes_sources(charger_sources(RACINE))
        ajouter("fichiers de fondamentaux présents et non effondrés", not pannes, pannes or "conformes")
    except Exception as e:                                    # noqa: BLE001
        ajouter("fichiers de fondamentaux présents et non effondrés", False, f"illisibles : {e}")
    if any("note_fond_metier" in x for x in titres.values()):
        sans_note = masi1_sans_note([dict(x, symbol=x.get("symbol") or t) for t, x in titres.items()])
        ajouter("avertissement : titres du MASI 1 sans note par famille (non bloquant)", True,
                "; ".join(f"{t} ({m})" for t, m in sans_note) or "tous notés")
    else:
        ajouter("avertissement : titres du MASI 1 sans note par famille (non bloquant)", True,
                "sans objet : data.json sans note par famille")

    # ⚠️ SCORE BVC PUBLIÉ — BLOQUANT depuis le 06/11/2026 (était un
    # avertissement tant que le score était fantôme).
    #
    # Son calcul est protégé par un try/except dans update_data.py et il est
    # TOUT OU RIEN (`annexer_bvc`) : soit chaque titre porte son bloc, soit
    # aucun. Ce contrôle voit donc la panne du calcul, et rien d'autre — un
    # titre suspendu ou périmé porte un bloc NON_CALCULABLE et compte.
    # Mesuré avant de le rendre bloquant, sur les 34 data.json publiés du 04
    # au 06/11/2026 : 80 blocs sur 80 à chaque fois, y compris le 06/11, jour
    # férié (Marche Verte) où le run republiait la séance du 05.
    ajouter(f"Score BVC publié sur au moins {MIN_SCORE_BVC} titres", len(blocs) >= MIN_SCORE_BVC,
            f"{len(blocs)} titres" + ("" if len(blocs) >= MIN_SCORE_BVC
                                      else " — calcul en échec ? voir le journal du run"))
    # ⚠️ Le nombre de VALEURS, lui, reste un AVERTISSEMENT. Il suit le nombre
    # de titres échangés à la séance (un titre non coté est périmé, donc sans
    # valeur) : 52 à 67 sur les mêmes 34 fichiers, 66 le soir. Sur 243 séances
    # (depuis le 06/11/2025), le jour le plus mince a vu 55 titres échangés —
    # une marge de 5 sur un seuil à 50, que des titres PARTIELS suffiraient à
    # entamer. Le bloquer ferait sonner l'alarme un jour de faible activité ;
    # le contrôle « prix de la séance » couvre déjà une collecte effondrée.
    n_val = sum(1 for b in blocs.values() if b.get("valeur") is not None)
    ajouter(f"avertissement : Score BVC avec une valeur sur au moins {MIN_SCORE_BVC} titres "
            "(non bloquant)", True,
            f"{n_val} valeurs" + ("" if n_val >= MIN_SCORE_BVC
                                  else " — séance peu active, ou calcul dégradé ? voir le journal du run"))

    # Règle R10 : la BVC plafonne la variation à ±10 % par séance, sur le
    # COURS D'UNE SOCIÉTÉ. Le contrôle porte bien sur les titres un à un —
    # l'indice, lui, n'est pas soumis à ce plafond (précision du 05/09/2026).
    # 17/11/2026 : ±20 % pendant les cinq premières séances d'une introduction
    # inscrite au registre (bvc_config.INTRODUCTIONS) — JET ENERGY, +19,97 % le 16/11.
    aberrantes = [(t, x.get("chg")) for t, x in titres.items()
                  if abs(x.get("chg") or 0) > plafond_variation_pct(
                      t, (x.get("_meta") or {}).get("prix_asof"))]
    ajouter("aucune variation au-delà de ±10 % (±20 % les 5 premières séances d'une introduction)",
            not aberrantes,
            aberrantes or "conforme")

    sans_meta = [t for t, x in titres.items() if not x.get("_meta")]
    ajouter("chaque titre porte son bloc _meta", not sans_meta,
            sans_meta or "tous")

    # On vérifie que l'indice porte la date de la dernière séance, pas qu'il
    # soit « non périmé » : un jour sans cotation, il EST périmé au sens du
    # terminal — c'est la valeur de la veille — et c'est le comportement
    # attendu. Exiger le contraire punissait le moteur d'avoir raison.
    masi = data.get("masi") or {}
    ajouter("MASI daté de la dernière séance",
            str(masi.get("asof") or "")[:10] == jour,
            f"{masi.get('value')} au {masi.get('asof')} · périmé={masi.get('stale')}")

    # 26/12/2026 (audit) : un indice faux de 1 %, un ratio décalé d'une virgule
    # passaient. Chaque chiffre est refait depuis ceux publiés à côté.
    from pipeline.recoupements import ecarts_masi, ecarts_ratios
    faux = ecarts_masi(masi)
    ajouter("MASI = veille × (1 + variation)", not faux, "; ".join(faux) or "conforme")
    n_ratios, faux = ecarts_ratios(lignes)
    ajouter("ratios conformes à leur formule", not faux, "; ".join(faux[:5]) or f"{n_ratios} refaits")

    # ── chandelles ───────────────────────────────────────────────────────
    dossier = RACINE / "pipeline" / "candles"
    n = 0
    for f in dossier.glob("*.json"):
        try:
            serie = json.loads(f.read_text(encoding="utf-8"))
        except Exception as _err:  # noqa: BLE001
            print(f"⚠️ _controles : ignoré, {_err!r}", file=sys.stderr)
            continue
        if isinstance(serie, list) and serie and serie[-1].get("d") == jour:
            n += 1
    ajouter(f"bougies de la séance ({MIN_BOUGIES} minimum)",
            n >= MIN_BOUGIES, f"{n} titres")

    # Une bougie ne peut pas ouvrir ni clôturer hors de sa propre fourchette.
    # Contrôle ajouté le 04/09/2026, après avoir trouvé 3 238 bougies (9,9 %)
    # dont le plus haut était inférieur à l'ouverture : l'étape 6c amorçait
    # les extrêmes sur la seule clôture. La source est corrigée, ce test
    # interdit la rechute — et il porte sur TOUT l'historique, pas seulement
    # sur la dernière séance, parce que trois écrivains distincts y touchent.
    incoherentes = []
    for f in dossier.glob("*.json"):
        try:
            serie = json.loads(f.read_text(encoding="utf-8"))
        except Exception as _err:  # noqa: BLE001
            print(f"⚠️ _controles : ignoré, {_err!r}", file=sys.stderr)
            incoherentes.append(f"{f.stem} illisible")
            continue
        if not isinstance(serie, list):
            continue
        for b in serie:
            o, h, l, c = (b.get(k) for k in ("o", "h", "l", "c"))
            if None in (o, h, l, c):
                continue
            if l > min(o, c) + 1e-9 or h < max(o, c) - 1e-9:
                incoherentes.append(f"{f.stem} {b.get('d')}")
    # 26/12/2026 (audit) : un cours qui bouge sans volume est un volume perdu,
    # sauf le jour d'un dividende : sans échange, la référence baisse du montant
    # détaché (26 des 36 cas anciens). Seule la séance du jour est jugée.
    try:
        divs = json.loads((RACINE / "datasets" / "dividendes_bvc.json").read_text(encoding="utf-8"))["dividendes"]
    except (OSError, ValueError, KeyError) as _err:
        divs = {}
        print(f"⚠️ calendrier des dividendes illisible : {_err!r}", file=sys.stderr)
    muettes = []
    for f in dossier.glob("*.json"):
        try:
            serie = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue                          # déjà compté illisible ci-dessus
        if (isinstance(serie, list) and serie and serie[-1].get("d") == jour
                and mouvement_sans_volume(serie, divs.get(f.stem) or [])):
            muettes.append(f.stem)
    ajouter("aucun cours qui bouge sans volume", not muettes, ", ".join(muettes) or "aucun")

    ajouter("bougies cohérentes (l ≤ o,c ≤ h)", not incoherentes,
            f"{len(incoherentes)} incohérentes — {', '.join(incoherentes[:3])}…"
            if incoherentes else "toutes")

    return resultats


def main():
    try:
        jour, ecart = _seance_de_reference()
    except Exception as e:
        print(f"ÉCHEC — fraîcheur non vérifiable : {e}")
        return 1
    if jour is None:
        print("ÉCHEC : aucune chandelle lisible — le pipeline n'a jamais écrit.")
        return 1

    resultats = _controles(jour, ecart)
    echecs = [r for r in resultats if not r[1]]

    largeur = max(len(i) for i, _, _ in resultats)
    print(f"Contrôle de la séance du {jour}\n")
    for intitule, ok, detail in resultats:
        print(f"  {'OK   ' if ok else 'ÉCHEC'}  {intitule.ljust(largeur)}  {detail}")

    # Résumé dans l'interface GitHub Actions, pour n'avoir pas à ouvrir le log.
    import os
    resume = os.environ.get("GITHUB_STEP_SUMMARY")
    if resume:
        with open(resume, "a", encoding="utf-8") as fh:
            fh.write(f"## Séance du {jour}\n\n")
            fh.write("| | Contrôle | Détail |\n|---|---|---|\n")
            for intitule, ok, detail in resultats:
                fh.write(f"| {'✅' if ok else '❌'} | {intitule} | {detail} |\n")

    if echecs:
        print(f"\n{len(echecs)} contrôle(s) en échec — la séance du {jour} "
              f"n'est pas correctement enregistrée.")
        return 1
    print(f"\nSéance du {jour} enregistrée et conforme.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
