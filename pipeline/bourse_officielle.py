"""Cours du site officiel de la Bourse de Casablanca, en relais (30/12/2026).

Décision du product owner du 30/12/2026 : « Prend pour l'instant les cours du
site officiel en attendant le retour de cdg ». Ce lecteur ne sert donc QUE
lorsque la source de tête est muette ; il n'est jamais interrogé sinon.

⚠️ RELAIS PROVISOIRE. Les mentions légales du site n'autorisent la reprise de
son contenu qu'avec un accord écrit de la Bourse, qui reste à demander.

La page `/live-market/actions` porte, dans son bloc de réglages, une ligne par
action : statut (T traité, NT non traité, S suspendu), ouverture, extrêmes,
dernier cours, référence, quantité, montant en dirhams. Différé : 15 minutes.

⚠️ LA PAGE DIT LE JOUR OÙ ON LA LIT, PAS LA SÉANCE QU'ELLE MONTRE. Lue un
samedi ou à 8 h, elle montre la veille. `dater` tranche sur le contenu.
"""
from __future__ import annotations

import json
import logging
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

BASE = "https://www.casablanca-bourse.com/live-market/"
SOURCE = "bourse_officielle"
OUVERTURE = (9, 30)
# Le serveur n'envoie pas son certificat intermédiaire. On le fournit ; la
# vérification TLS reste entière (racine du magasin système).
INTERMEDIAIRE = Path(__file__).parent / "certs" / "sectigo_dv_r36.pem"
MIN_ACTIONS = 60


def _magasin() -> str:
    """Les racines habituelles plus l'intermédiaire manquant, dans un fichier."""
    from requests.certs import where
    racines = Path(os.environ.get("REQUESTS_CA_BUNDLE") or where())
    f = tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False, encoding="utf-8")
    with f:
        f.write(racines.read_text(encoding="utf-8") + "\n"
                + INTERMEDIAIRE.read_text(encoding="utf-8"))
    return f.name


def extraire(page: str) -> dict:
    """Le bloc `live_market` de la page. Fonction pure ; {} s'il est absent."""
    for brut in re.findall(r'<script[^>]*data-drupal-selector="drupal-settings-json"[^>]*>(.*?)</script>',
                           page or "", re.S):
        try:
            bloc = json.loads(brut).get("live_market")
        except ValueError:
            continue
        if bloc:
            return bloc
    return {}


def lire(page: str, essais: int = 2) -> dict:
    """Télécharge `actions` ou `indices`. Ne lève jamais : {} en cas d'échec."""
    import requests
    magasin = None
    try:
        magasin = _magasin()
        for _ in range(essais):
            try:
                r = requests.get(BASE + page, timeout=30, verify=magasin,
                                 headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "fr"})
            except requests.RequestException as e:
                logger.warning(f"Bourse officielle ({page}) injoignable : {str(e)[:160]}")
                continue
            if r.status_code == 200:
                bloc = extraire(r.text)
                if bloc:
                    return bloc
                logger.warning(f"Bourse officielle ({page}) : bloc de données absent")
            else:
                logger.warning(f"Bourse officielle ({page}) : HTTP {r.status_code}")
    except OSError as e:
        logger.warning(f"Bourse officielle ({page}) : {e}")
    finally:
        if magasin:
            Path(magasin).unlink(missing_ok=True)
    return {}


def _nombre(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def coter(actions: list, traduire: dict) -> dict:
    """{notre symbole: ligne} des titres TRAITÉS. Les codes sont ceux de la
    Bourse : `SNA` y est Stokvis (R3) — un code sans traduction est ignoré."""
    out = {}
    for a in actions or []:
        sym = traduire.get(str(a.get("symbol") or "").strip().upper())
        prix, qte = _nombre(a.get("dernierCours")), _nombre(a.get("quantite")) or 0
        if not sym or not prix or prix <= 0 or qte <= 0:
            continue
        out[sym] = {
            "price": round(prix, 2), "chg": round(_nombre(a.get("variation")) or 0, 2),
            "reference": _nombre(a.get("reference")), "open": _nombre(a.get("ouverture")),
            "high": _nombre(a.get("plusHaut")), "low": _nombre(a.get("plusBas")),
            "vol": int(qte), "echange_dh": _nombre(a.get("volume")),
            "seuil_bas": None, "seuil_haut": None, "src": SOURCE,
        }
    return out


def lignes_brutes(actions: list) -> list:
    """Au format de la source de tête, pour la fusion : libellé, code, et
    `Cours` vide quand le titre n'a pas été échangé."""
    return [{"Symbol": str(a.get("symbol") or "").strip(),
             "Libelle": (a.get("emetteur") or {}).get("fr"),
             "Cours": a.get("dernierCours") if (_nombre(a.get("quantite")) or 0) > 0 else None}
            for a in actions or []]


def dater(cotes: dict, session: dict, derniere_bougie, sans_seance) -> str:
    """La séance que montre la page, ou "" si rien ne l'établit.

    1. Les lignes recopient nos dernières bougies (ouverture, extrêmes,
       quantité) : la page montre encore cette séance-là.
    2. Sinon c'est une séance nouvelle : celle du jour de lecture, à condition
       que la Bourse cote ce jour-là et qu'il soit au moins 9 h 30.
    """
    copies = compares = 0
    jours: dict = {}
    for sym, v in cotes.items():
        b = derniere_bougie(sym)
        if not b or not b.get("d"):
            continue
        compares += 1
        if all(b.get(c) == v.get(k) for c, k in
               (("o", "open"), ("h", "high"), ("l", "low"), ("v", "vol"))):
            copies += 1
            jours[str(b["d"])[:10]] = jours.get(str(b["d"])[:10], 0) + 1
    if compares and copies / compares >= 0.5:
        return max(jours, key=lambda j: (jours[j], j))
    try:
        jour = datetime.fromtimestamp(int(session["timestamp"]), timezone.utc).date().isoformat()
        heure = (int(session["time"]["h"]), int(session["time"]["m"]))
    except (KeyError, TypeError, ValueError):
        return ""
    return "" if sans_seance(jour) or heure < OUVERTURE else jour


def cotations(traduire: dict, derniere_bougie, sans_seance, bloc: dict):
    """(cotations datées, lignes brutes) ; ({}, []) si la page est inutilisable."""
    actions = bloc.get("actions") or []
    if len(actions) < MIN_ACTIONS:
        if bloc:
            logger.warning(f"Bourse officielle : {len(actions)} actions seulement — page écartée")
        return {}, []
    cotes = coter(actions, traduire)
    seance = dater(cotes, bloc.get("session") or {}, derniere_bougie, sans_seance)
    if not cotes or not seance:
        logger.warning("Bourse officielle : aucune séance établie — page écartée")
        return {}, []
    for v in cotes.values():
        v["asof"] = seance
    logger.info(f"Bourse officielle : {len(cotes)} titres échangés, séance {seance}")
    return cotes, lignes_brutes(actions)


def synthese(actions: list, masi: dict) -> dict:
    """L'état du marché, au format attendu par `marche_history.enregistrer`.

    Compté sur TOUTES les lignes échangées, hors registre comprises. Méthode
    vérifiée sur le 29/12/2026 avec les lignes de la source de tête : 38
    hausses, 22 baisses, 8 inchangés, 958 700 907,80 DH, 2 250 058 titres —
    exactement sa synthèse. Le nombre de transactions et les extrêmes de
    l'indice restent inconnus : rien ne dit que la page les compte pareil.
    """
    t = [a for a in actions or [] if (_nombre(a.get("quantite")) or 0) > 0]
    var = [round(_nombre(a.get("variation")) or 0, 2) for a in t]
    base = None
    if masi.get("ytd_exact") is not None:
        base = round(masi["value"] / (1 + masi["ytd_exact"] / 100), 4)
    return {"Cours": masi["value"], "VariationP": round(masi["chg"], 2),
            "NbrHausse": sum(v > 0 for v in var), "NbrBaisse": sum(v < 0 for v in var),
            "NbrInchange": sum(v == 0 for v in var), "NbrValeur": len(t),
            "QteEchange": sum(_nombre(a["quantite"]) for a in t),
            "Volume": round(sum(_nombre(a.get("volume")) or 0 for a in t), 2),
            "CoursPremiereCotation": base, "_source": SOURCE}


def indice(code: str, seance: str, bloc: dict):
    """{value, chg, ytd_pct, asof} de `MASI` ou `MSI20`, daté de la séance des actions."""
    if not seance:
        return None
    for x in (bloc.get("indices") or {}).get("principaux") or []:
        if x.get("code") == code and (_nombre(x.get("value")) or 0) > 0:
            ytd = _nombre(x.get("change_ytd"))
            return {"value": _nombre(x["value"]), "chg": _nombre(x.get("change_pct")) or 0.0,
                    "ytd_pct": None if ytd is None else round(ytd, 2), "ytd_exact": ytd,
                    "asof": seance}
    return None
