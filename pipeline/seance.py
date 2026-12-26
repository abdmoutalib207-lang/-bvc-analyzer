"""Détection des séances fantômes dans les chandelles.

Une séance fantôme est une date pour laquelle nos sources publient des cours
alors que la Bourse n'a pas ouvert. Le cas relevé le 14/08/2026 — férié au
Maroc — est le modèle du genre : IDBourse et Médias24 ont l'une et l'autre
rediffusé la clôture du 13/08 en l'estampillant du 14. Trois écrivains de
chandelles ont suivi (`update_data.py` étape 6c, `generate_candles.py`,
`collect_history_bvcscrap.py`), pour 71 puis 43 bougies dupliquées.

La règle R9 (chg=0 ET vol=0) ne voit rien : les sources rediffusent aussi la
variation de la veille, si bien que 67 titres sur 77 portaient un chg non nul.
Le signal n'existe qu'à l'échelle du marché — une séance réelle ne reproduit
jamais toutes les clôtures au centime près. Mesuré sur les deux cas :
71/71 clôtures identiques le 14/08 (férié), 6/44 le 13/08 (séance cotée).
La marge est telle qu'un seuil à 95 % ne peut pas se tromper de côté.

Aucun calendrier de jours fériés n'est nécessaire : le test se déduit des
données. C'est ce qui le rend fiable — la liste des fériés marocains est
mobile (fêtes religieuses au calendrier lunaire) et nous ne la maintenons pas.

Un balayage après écriture, plutôt qu'une garde chez chaque écrivain : les
sources livrent ticker par ticker et aucune n'a la vue d'ensemble au moment
d'écrire. C'est aussi la seule forme qui répare l'existant.
"""

import json
import logging
from collections import Counter
from pathlib import Path

log = logging.getLogger(__name__)

CANDLES_DIR = Path(__file__).parent / "candles"

# En deçà, l'échantillon ne dit rien : quelques titres illiquides clôturent
# légitimement au même cours deux séances de suite.
MIN_TITRES = 20
SEUIL = 0.95


def purger_seance_fantome(candles_dir=None, dry_run=False):
    """Retire la dernière séance des chandelles si c'est une rediffusion.

    Ne regarde que la séance la plus récente du marché — celle qu'un run vient
    d'écrire. Les séances plus anciennes ne sont pas touchées : les corriger
    demanderait de rejouer tout l'historique, et une erreur ancienne se traite
    au bulletin CDG, pas à l'aveugle.

    Retourne (date_purgée, nombre_de_fichiers) ou (None, 0) si rien à faire.
    """
    d = Path(candles_dir) if candles_dir else CANDLES_DIR
    if not d.exists():
        return None, 0

    series = {}
    for f in d.glob("*.json"):
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
        except Exception as _err:  # noqa: BLE001
            log.warning(f"purger_seance_fantome : {f.name} ignoré, {_err!r}")
            continue
        if isinstance(s, list) and len(s) >= 2:
            series[f] = s

    if not series:
        return None, 0

    # La séance à examiner est la plus récente du marché, pas celle de chaque
    # titre : un titre peu liquide peut ne pas avoir coté ce jour-là.
    derniere = max(s[-1].get("d", "") for s in series.values())
    if not derniere:
        return None, 0

    concernes = {f: s for f, s in series.items() if s[-1].get("d") == derniere}
    ident = sum(
        1 for s in concernes.values()
        if round(float(s[-1].get("c") or 0), 2) == round(float(s[-2].get("c") or -1), 2)
    )
    total = len(concernes)

    if total < MIN_TITRES or ident / total < SEUIL:
        return None, 0

    veille = Counter(s[-2].get("d") for s in concernes.values()).most_common(1)[0][0]
    log.warning(
        f"Séance fantôme {derniere} : {ident}/{total} clôtures identiques au "
        f"{veille}. Marché fermé (férié ?) — bougies retirées."
        + (" [simulation]" if dry_run else ""))

    if dry_run:
        return derniere, total

    n = 0
    for f, s in concernes.items():
        s.pop()
        f.write_text(json.dumps(s, separators=(",", ":")), encoding="utf-8")
        n += 1
    return derniere, n


def purger_seances_annulees(candles_dir=None, dry_run=False):
    """Retire des chandelles les séances que l'opérateur a annulées.

    ⚠️ CETTE PURGE EST DIRIGÉE PAR UNE DÉCLARATION, PAS PAR UNE STATISTIQUE.
    `purger_seance_fantome` devine : elle reconnaît une source qui rediffuse la
    veille. Ici il n'y a rien à deviner — les cours étaient authentiques, les
    volumes réels, les heures d'échange échelonnées. C'est la Bourse qui a
    retiré la séance après coup, et seul `SEANCES_ANNULEES` le sait.

    Renvoie (dates purgées, nombre de bougies retirées, tickers touchés).
    """
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from bvc_config import SEANCES_ANNULEES, SEANCES_SANS_COTATION

    dossier = Path(candles_dir) if candles_dir else CANDLES_DIR
    # ⚠️ DEUX REGISTRES, DEUX CAUSES. Une séance ANNULÉE a été cotée puis
    # effacée par la Bourse ; une séance SANS COTATION n'a jamais eu lieu.
    # Aucune statistique n'aurait trouvé la seconde : le test de
    # `purger_seance_fantome` exige 95 % de clôtures identiques à la veille, et
    # le 30/07 n'en comptait que 8 sur 34.
    dates = set(SEANCES_ANNULEES) | set(SEANCES_SANS_COTATION)
    if not dates or not dossier.exists():
        return [], 0, []
    retirees, touches = 0, []
    for f in sorted(dossier.glob("*.json")):
        try:
            serie = json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        garde = [b for b in serie if str(b.get("d") or "")[:10] not in dates]
        n = len(serie) - len(garde)
        if not n:
            continue
        retirees += n
        touches.append(f.stem)
        if not dry_run:
            f.write_text(json.dumps(garde, separators=(",", ":")), encoding="utf-8")
    return sorted(dates), retirees, touches


def purger_suspensions(candles_dir=None, historique=None, dry_run=False):
    """Retire toute chandelle tombant pendant une suspension de cotation.

    POURQUOI UN BALAYAGE, ET NON UNE GARDE À L'ÉCRITURE
    ───────────────────────────────────────────────────
    L'étape 6c d'`update_data.py` refuse déjà d'écrire pour un titre suspendu.
    Elle ne suffit pas : **trois programmes écrivent des chandelles**, et
    `collect_history_bvcscrap.py` réécrit `historical_data.json` depuis la
    source, sans connaître le registre des suspensions. Vérifié le 10/09/2026 :
    un re-téléchargement ramenait les 28 séances fantômes de CMT que le
    nettoyage manuel de la veille avait retirées.

    C'est exactement le motif du 14/08 — une garde posée chez un seul écrivain
    ne tient qu'un run — et la réponse est la même : un balayage GLOBAL et
    POSTÉRIEUR, que chaque écrivain appelle après avoir écrit. C'est aussi la
    seule forme qui répare l'existant, y compris ce qu'un autre programme vient
    de déposer.

    Signalé par l'audit externe : « le bon contrôle n'est pas *le fichier a été
    corrigé*, c'est *la correction traverse toutes les étapes* ».

    Retourne (nombre_de_bougies_retirées, nombre_de_fichiers_touchés).
    """
    try:
        from bvc_config import SUSPENSIONS
    except ImportError:                                       # pragma: no cover
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from bvc_config import SUSPENSIONS
    if not SUSPENSIONS:
        return 0, 0

    def _fantome(ticker, jour):
        for p in SUSPENSIONS.get(ticker, ()):
            fin = p.get("reprise") or "9999-12-31"
            if p["depuis"] <= jour < fin:
                return True
        return False

    retirees = fichiers = 0

    d = Path(candles_dir) if candles_dir else CANDLES_DIR
    if d.exists():
        for ticker in SUSPENSIONS:
            f = d / f"{ticker}.json"
            if not f.exists():
                continue
            try:
                s = json.loads(f.read_text(encoding="utf-8"))
            except Exception as _err:  # noqa: BLE001
                log.warning(f"purger_suspensions : {f.name} ignoré, {_err!r}")
                continue
            garde = [b for b in s if not _fantome(ticker, str(b.get("d", ""))[:10])]
            if len(garde) != len(s):
                retirees += len(s) - len(garde)
                fichiers += 1
                if not dry_run:
                    f.write_text(json.dumps(garde, separators=(",", ":")),
                                 encoding="utf-8")

    h = Path(historique) if historique else CANDLES_DIR.parent / "historical_data.json"
    if h.exists():
        try:
            data = json.loads(h.read_text(encoding="utf-8"))
        except Exception:
            return retirees, fichiers
        touche = False
        for ticker in SUSPENSIONS:
            e = data.get(ticker)
            if not isinstance(e, dict) or "candles" not in e:
                continue
            s = e["candles"]
            garde = [b for b in s if not _fantome(ticker, str(b.get("d", ""))[:10])]
            if len(garde) == len(s):
                continue
            retirees += len(s) - len(garde)
            touche = True
            e["candles"] = garde
            # ⚠️ Les champs DÉRIVÉS doivent suivre, sinon ils décrivent une
            # série qui n'existe plus — piège `n_candles` du 14/08, dans lequel
            # on est retombé le 09/09 (542 annoncées pour 222 réelles).
            if garde:
                e["last_close"] = garde[-1].get("c")
                e["last_date"] = garde[-1].get("d")
            # ⚠️ ON NE TOUCHE PAS À `n_candles`. Il compte la SÉRIE SOURCE, pas
            # la liste stockée — tronquée à 250 points (CLAUDE.md, l. 697). Le
            # 09/09 je l'ai « corrigé » à la longueur de la liste purgée : 222
            # pour une série de 514. C'était le piège du 14/08, dans lequel je
            # suis tombé en croyant le réparer. Ce champ appartient au moteur,
            # qui seul connaît la longueur de la série source ; un balayage
            # postérieur n'a pas cette information et doit s'abstenir.
        if touche:
            fichiers += 1
            if not dry_run:
                h.write_text(json.dumps(data, separators=(",", ":")),
                             encoding="utf-8")

    return retirees, fichiers


def suspensions_publiees(periodes, calendrier, premiere=None, jusqu_au=None) -> list:
    """Les périodes de suspension d'un titre, avec les SÉANCES DE MARCHÉ qu'elles
    couvrent — ce que `_meta.suspensions` publie pour le graphique. Fonction pure.

    Demande d'Abd Moutalib (03/11/2026) : « sur le graphique il faut afficher les
    jours même si suspendu ». Le graphique n'a d'axe que pour les séances où le
    titre porte une bougie ; un titre suspendu n'en a pas (R11 : aucune bougie
    inventée). Les séances où LE MARCHÉ a coté pendant la suspension sont donc
    publiées, pour être marquées sur l'axe sans y poser de cours.

    periodes   : `SUSPENSIONS[ticker]` (registre)
    calendrier : séances réelles du marché (`risque.calendrier_seances`), triées
    premiere   : première bougie du titre — rien n'est listé avant, le
                 graphique ne remonte pas plus loin (DIS, DLM : aucune bougie)
    jusqu_au   : date d'analyse ; une période qui commence après est ignorée
    """
    out = []
    for p in periodes or ():
        if jusqu_au and p["depuis"] > jusqu_au:
            continue
        fin = p.get("reprise") or "9999-12-31"
        seances = [d for d in (calendrier or ())
                   if p["depuis"] <= d < fin
                   and (premiere is None or d >= premiere)
                   and (jusqu_au is None or d <= jusqu_au)]
        out.append({"depuis": p["depuis"], "reprise": p.get("reprise"),
                    "motif": p.get("motif"), "source": p.get("source"),
                    "url": p.get("url"), "seances": seances,
                    # Référence remise à neuf à la reprise (CMT) : le graphique
                    # ne trace pas de moyenne mêlant les deux références.
                    **({"reference_neuve": p["reference_impliquee"]}
                       if p.get("reprise") and p.get("reference_impliquee") else {})})
    return out


def reparer_ohlc(candles_dir=None, dry_run=False):
    """Force l'invariant `l ≤ min(o, c) ≤ max(o, c) ≤ h` sur toutes les bougies.

    POURQUOI
    ────────
    Découvert le 04/09/2026 en recoupant nos chandelles ADI avec la page
    officielle `casablanca-bourse.com/market-data/cours` : les dates et les
    ouvertures concordaient 10/10, mais plusieurs bougies portaient un plus
    haut INFÉRIEUR à leur ouverture. Structurellement impossible.

    Cause : l'étape 6c d'`update_data.py` amorçait `h` et `l` sur la seule
    clôture, puis ne les étendait qu'avec les cours suivants. L'ouverture,
    qui vient d'une autre source, n'entrait jamais dans la fourchette. Dès que
    o ≠ c la bougie naissait fausse — d'où **3 238 bougies sur 32 677 (9,9 %),
    sur 73 tickers**. La source est corrigée ; ceci répare l'existant.

    ⚠️ CE QUE CETTE RÉPARATION N'EST PAS. Elle n'invente aucun extrême et ne
    prétend pas retrouver le vrai plus-haut de la séance. Elle n'écrit que ce
    qui est certain : le titre a coté à `o` et à `c`, donc son plus haut réel
    était au moins `max(o, c)` et son plus bas au plus `min(o, c)`. Les bornes
    obtenues restent des minorants — la vraie amplitude intraday leur est
    supérieure ou égale. C'est le seul élargissement démontrable sans source
    intraday, et il est strictement plus juste que l'état actuel.

    Retourne (bougies_corrigées, fichiers_touchés).
    """
    d = Path(candles_dir) if candles_dir else CANDLES_DIR
    if not d.exists():
        return 0, 0

    total, fichiers = 0, 0
    for f in sorted(d.glob("*.json")):
        try:
            serie = json.loads(f.read_text(encoding="utf-8"))
        except Exception as _err:  # noqa: BLE001
            log.warning(f"reparer_ohlc : {f.name} ignoré, {_err!r}")
            continue
        if not isinstance(serie, list):
            continue

        n = 0
        for bougie in serie:
            o, h, l, c = (bougie.get(k) for k in ("o", "h", "l", "c"))
            if None in (o, h, l, c):
                continue
            try:
                o, h, l, c = float(o), float(h), float(l), float(c)
            except (TypeError, ValueError):
                continue
            haut, bas = round(max(h, o, c), 2), round(min(l, o, c), 2)
            if haut != round(h, 2) or bas != round(l, 2):
                bougie["h"], bougie["l"] = haut, bas
                n += 1

        if n and not dry_run:
            f.write_text(json.dumps(serie, separators=(",", ":")), encoding="utf-8")
        if n:
            total += n
            fichiers += 1

    if total:
        log.warning(
            f"OHLC incohérentes : {total} bougies sur {fichiers} tickers — "
            f"fourchette élargie à [min(o,c), max(o,c)]."
            + (" [simulation]" if dry_run else ""))
    return total, fichiers


def derniere_seance_connue(candles_dir=None, avant=None):
    """Date de la séance la plus récente présente dans les chandelles.

    `avant` est une borne EXCLUSIVE ``AAAA-MM-JJ``. Elle est indispensable
    quand on traite après coup une séance annulée D : une chandelle réelle de
    D+1 peut déjà exister, mais aucun repli de D n'a le droit de voyager vers
    D ou vers le futur. Sans borne, le cycle 16 valide → 17 annulé → 18 réel
    ramenait à tort la référence du 17 sur le 18.

    Sans borne, conserve le comportement historique : dernière séance connue.
    Renvoie une chaîne « AAAA-MM-JJ », ou "" si aucune chandelle n'est lisible.
    """
    d = Path(candles_dir) if candles_dir else CANDLES_DIR
    if not d.exists():
        return ""
    borne = str(avant or "")[:10]
    dernieres = []
    for f in d.glob("*.json"):
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
        except Exception as _err:  # noqa: BLE001
            log.warning(f"derniere_seance_connue : {f.name} ignoré, {_err!r}")
            continue
        if not isinstance(s, list) or not s:
            continue
        dates = [str(b.get("d") or "")[:10] for b in s]
        dates = [jour for jour in dates if jour and (not borne or jour < borne)]
        if dates:
            dernieres.append(max(dates))
    return max(dernieres) if dernieres else ""


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dry-run", action="store_true",
                   help="signaler sans modifier les fichiers")
    p.add_argument("--ohlc", action="store_true",
                   help="réparer les fourchettes qui n'englobent pas o/c")
    a = p.parse_args()
    if a.ohlc:
        n, fichiers = reparer_ohlc(dry_run=a.dry_run)
        print(f"{n} bougies corrigées sur {fichiers} tickers"
              if n else "aucune bougie incohérente")
    else:
        date, n = purger_seance_fantome(dry_run=a.dry_run)
        print(f"{n} bougies retirées ({date})" if date else "aucune séance fantôme")


def clotures_echangees(closes, volumes=None, highs=None, lows=None, opens=None):
    """Les clôtures des seules séances RÉELLEMENT ÉCHANGÉES — 30/09/2026.

    ⚠️ POURQUOI. Nos chandelles portent une bougie à CHAQUE séance, même sans
    transaction : le cours de la veille y est répété. Un jour sans échange
    n'est pas une cotation — c'est le principe déjà appliqué aux cours
    rediffusés (R9, séances fantômes). Dans le RSI de Wilder il n'est pas
    neutre non plus : il amortit l'historique, et le mouvement suivant pèse
    davantage. Mesuré le 30/09 contre TradingView (qui ne compte que les
    séances échangées), 77 titres à clôture identique : 6 titres peu
    liquides s'écartaient de plus de 5 points (DAR 76,8 contre 55,1, sur 8
    séances échangées sur 70) ; sur les seules séances échangées, aucun, et
    68 sur 73 à moins d'un point. ⚠️ La raison est la définition, pas la
    coïncidence avec TradingView.

    Sont écartées : les séances à volume nul, et celles qui recopient la
    précédente au titre près (ouverture, extrêmes, clôture ET quantité —
    la signature des rediffusions, famille 24 d'ERRORS.md).

    ⚠️ Une série SANS AUCUNE information de volume est rendue telle quelle :
    on ne peut pas juger, et tout écarter supprimerait l'indicateur.
    """
    import pandas as pd
    c = pd.Series(closes).reset_index(drop=True)
    if volumes is None:
        return c
    v = pd.to_numeric(pd.Series(volumes).reset_index(drop=True), errors="coerce").fillna(0)
    if not (v > 0).any():
        return c
    garder = v > 0
    cols = [pd.Series(x).reset_index(drop=True) for x in (opens, highs, lows) if x is not None]
    if cols:
        identique = c.eq(c.shift(1)) & v.eq(v.shift(1))
        for x in cols:
            identique &= x.eq(x.shift(1))
        garder &= ~identique.fillna(False)
    return c[garder].reset_index(drop=True)

