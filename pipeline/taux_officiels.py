#!/usr/bin/env python3
"""Taux de la page « Marchés mondiaux » : Maroc d'abord, puis Fed, BCE, 10 ans américain.

Demande d'Abd Moutalib du 28/12/2026 (« Oui », puis « Sans openBB ») : chaque
taux est lu directement chez l'organisme qui le publie, sans intermédiaire.

  · Bank Al-Maghrib, taux directeur : `datasets/taux_directeur_bam.json`,
    inscrit sur pièce (communiqué du Conseil) ;
  · ministère des Finances, bons du Trésor : dernier taux retenu à
    l'adjudication, par échéance (`pipeline/bons_tresor.py`) ;
  · Réserve fédérale de New York : fourchette cible de la Fed (JSON) ;
  · Banque centrale européenne : taux de la facilité de dépôt (CSV) ;
  · Trésor américain : taux à 10 ans de la courbe quotidienne (CSV).

RÈGLES
  · Chaque valeur porte SA date et sa source. Une source muette laisse la ligne
    précédente, avec sa date : jamais une date rafraîchie sur une vieille valeur.
  · Un écart de taux se dit en POINTS, jamais en pourcentage du taux (la Fed
    passée de 4,00 à 4,25 n'a pas fait « +6,25 % »).
  · Contexte affiché, hors Score BVC.

⚠️ Le site de Bank Al-Maghrib REFUSE GitHub (403 le 28/12/2026) : le moteur ne
l'interroge pas. Une réunion non inscrite se voit au calendrier du registre.

⚠️ DROITS — Charte de Bank Al-Maghrib sur la diffusion des données (19/02/2024,
§ V) : réutilisation libre à des fins NON COMMERCIALES, en citant la Banque et
la date de copie ; un accès payant demanderait son autorisation écrite.
La Fed de New York impose la notice reproduite dans `NOTICE_NYFED`.

    python pipeline/taux_officiels.py        # essai : lit et affiche, n'écrit rien
"""
from __future__ import annotations

import csv
import io
import json
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from pipeline.bons_tresor import depart, relever_bons  # noqa: E402

REGISTRE_BAM = RACINE / "datasets" / "taux_directeur_bam.json"
FRAICHEUR = timedelta(hours=3)      # le moteur passe chaque heure ; ces taux bougent au plus une fois par jour

URL_FED = "https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json"
PAGE_FED = "https://www.newyorkfed.org/markets/reference-rates/effr"
URL_BCE = "https://data-api.ecb.europa.eu/service/data/FM/D.U2.EUR.4F.KR.DFR.LEV"
PAGE_BCE = "https://data.ecb.europa.eu/data/datasets/FM/FM.D.U2.EUR.4F.KR.DFR.LEV"
URL_US = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
          "daily-treasury-rates.csv/{an}/all")
PAGE_US = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve"

NOTICE_NYFED = ("“The Effective Federal Funds Rate data is subject to the Terms of Use posted at newyorkfed.org. "
                "The New York Fed is not responsible for publication of the Effective Federal Funds Rate data by "
                "BVC Analyzer, does not sanction or endorse any particular republication, and has no liability "
                "for your use.”")

def _jj(iso: str) -> str:
    return "/".join(reversed(iso[:10].split("-")))


def _fr(x: float) -> str:
    return f"{x:.2f}".replace(".", ",")


def _lire(url: str, params: dict | None = None, delai: float = 20, brut: bool = False):
    """Le contenu, en `delai` secondes AU TOTAL : le `timeout` de requests ne borne qu'un silence."""
    import requests
    from pipeline.seance_marche import UA
    fin, morceaux = time.monotonic() + delai, []
    with requests.get(url, params=params, timeout=(10, delai), stream=True, headers={"User-Agent": UA}) as r:
        if r.status_code != 200:
            raise RuntimeError(f"{url} : HTTP {r.status_code}")
        for m in r.iter_content(65536):
            morceaux.append(m)
            if time.monotonic() > fin:
                raise TimeoutError(f"{url} : plus de {delai:.0f} s")
    return b"".join(morceaux) if brut else b"".join(morceaux).decode("utf-8-sig", errors="replace")


# ── Lecture des réponses : fonctions pures ───────────────────────────────────

def reunion_passee(reg: dict, jour: str) -> str | None:
    """La dernière réunion du calendrier dont le communiqué doit être paru (il l'est le jour même)."""
    return max((r for r in reg.get("reunions_connues") or [] if r < jour), default=None)


def ligne_bam(reg: dict, reunion: str | None) -> dict:
    """Le taux directeur du registre ; dit qu'une réunion plus récente n'est pas encore relevée."""
    a_relever = bool(reunion and reunion > reg["derniere_reunion"])
    detail = (f"{reg['decision']} le {_jj(reg['derniere_reunion'])} · en vigueur depuis le "
              f"{_jj(reg['en_vigueur_depuis'])} (avant : {_fr(reg['valeur_precedente_pct'])} %)")
    if a_relever:
        detail += f" · ⚠ réunion du {_jj(reunion)} pas encore relevée"
    return {"ticker": "BAM_TAUX_DIRECTEUR", "nom": "Taux directeur (Bank Al-Maghrib)", "valeur": reg["valeur_pct"],
            "unite": "%", "date": reg["derniere_reunion"], "variation_pts": None, "detail": detail,
            "a_relever": a_relever, "source": "Bank Al-Maghrib", "lien": reg["piece"]["url"]}


def ligne_fed(texte: str) -> dict | None:
    """La fourchette cible la plus récente, et le premier jour où elle s'applique."""
    r = sorted((x for x in json.loads(texte).get("refRates") or []
                if x.get("targetRateFrom") is not None and x.get("targetRateTo") is not None),
               key=lambda x: x["effectiveDate"])
    if not r:
        return None
    bornes = lambda x: (float(x["targetRateFrom"]), float(x["targetRateTo"]))  # noqa: E731
    bas, haut = bornes(r[-1])
    i = len(r) - 1
    while i > 0 and bornes(r[i - 1]) == (bas, haut):
        i -= 1
    detail = f"donnée du {_jj(r[-1]['effectiveDate'])}"
    if i > 0:
        b, h = bornes(r[i - 1])
        detail = f"en vigueur depuis le {_jj(r[i]['effectiveDate'])} (avant : {_fr(b)} à {_fr(h)} %) · {detail}"
    return {"ticker": "FED_CIBLE", "nom": "Fed, fourchette cible", "bas": bas, "valeur": haut, "unite": "%",
            "date": r[-1]["effectiveDate"], "variation_pts": None, "detail": detail,
            "source": "Réserve fédérale de New York", "lien": PAGE_FED}


def ligne_bce(texte: str) -> dict | None:
    """Le taux de dépôt le plus récent, et le jour de son dernier changement."""
    r = sorted((x["TIME_PERIOD"], float(x["OBS_VALUE"])) for x in csv.DictReader(io.StringIO(texte))
               if x.get("OBS_VALUE"))
    if not r:
        return None
    i = len(r) - 1
    while i > 0 and r[i - 1][1] == r[-1][1]:
        i -= 1
    detail = f"donnée du {_jj(r[-1][0])}"
    if i > 0:
        detail = f"en vigueur depuis le {_jj(r[i][0])} (avant : {_fr(r[i - 1][1])} %) · {detail}"
    return {"ticker": "BCE_DEPOT", "nom": "BCE, taux de dépôt", "valeur": r[-1][1], "unite": "%", "date": r[-1][0],
            "variation_pts": None, "detail": detail, "source": "Banque centrale européenne", "lien": PAGE_BCE}


def ligne_us10(texte: str) -> dict | None:
    """Le taux à 10 ans de la dernière journée publiée par le Trésor américain."""
    r = sorted((f"{x['Date'][6:]}-{x['Date'][:2]}-{x['Date'][3:5]}", float(x["10 Yr"]))
               for x in csv.DictReader(io.StringIO(texte)) if x.get("10 Yr"))
    if not r:
        return None
    avant = r[-2] if len(r) > 1 else None
    return {"ticker": "US_10ANS", "nom": "États-Unis, taux à 10 ans", "valeur": r[-1][1], "unite": "%",
            "date": r[-1][0], "variation_pts": round(r[-1][1] - avant[1], 3) if avant else None,
            "detail": f"valeur du {_jj(r[-1][0])}" + (f", écart depuis le {_jj(avant[0])}" if avant else ""),
            "source": "Trésor américain", "lien": PAGE_US}


# ── Relevé ───────────────────────────────────────────────────────────────────

def _bons(lire, jour: date, avant: list) -> list:
    return relever_bons(lire, jour, avant)


def _bam(_lire_, jour: date, _avant) -> list:
    reg = json.loads(REGISTRE_BAM.read_text(encoding="utf-8"))
    return [ligne_bam(reg, reunion_passee(reg, jour.isoformat()))]


def _fed(lire, jour: date, _avant) -> list:
    return [ligne_fed(lire(URL_FED, {"startDate": (jour - timedelta(days=400)).isoformat(),
                                     "endDate": jour.isoformat()}))]


def _bce(lire, jour: date, _avant) -> list:
    return [ligne_bce(lire(URL_BCE, {"startPeriod": (jour - timedelta(days=800)).isoformat(),
                                     "format": "csvdata"}))]


def _us(lire, jour: date, _avant) -> list:
    for an in (jour.year, jour.year - 1):                 # premiers jours de janvier : fichier de l'année vide
        x = ligne_us10(lire(URL_US.format(an=an), {"type": "daily_treasury_yield_curve",
                                                   "field_tdr_date_value": an, "_format": "csv"}))
        if x:
            return [x]
    return []


GROUPES_TAUX = (
    ("Taux au Maroc", (("BAM_TAUX", _bam), ("MEF_BON", _bons)),
     "Taux directeur : Bank Al-Maghrib, copie du {copie}. Bons du Trésor : ministère de l'Économie et des Finances, "
     "dernier taux accepté par le Trésor à l'adjudication de chaque échéance ; il n'emprunte pas chaque semaine à "
     "toutes : la date peut remonter à plusieurs semaines."),
    ("Taux internationaux", (("FED_", _fed), ("BCE_", _bce), ("US_", _us)),
     "Sources : Réserve fédérale de New York, Banque centrale européenne, Trésor américain, copie du {copie}. "
     + NOTICE_NYFED),
)


def relever(precedent: dict | None = None, maintenant: datetime | None = None, lire=_lire) -> list:
    """Les deux groupes de taux. Une source en échec garde sa ligne précédente, avec sa date. Ne lève jamais."""
    maintenant = maintenant or datetime.now(timezone.utc)
    anciennes = [x for g in (precedent or {}).get("groupes") or [] if g.get("nature") == "taux"
                 for x in g.get("lignes") or []]
    out = []
    for titre, sources, mention in GROUPES_TAUX:
        lignes = []
        for prefixe, fonction in sources:
            avant = [x for x in anciennes if x["ticker"].startswith(prefixe)] or (depart() if prefixe == "MEF_BON" else [])
            frais = avant and all(maintenant - datetime.fromisoformat(x["releve_utc"].replace("Z", "+00:00"))
                                  < FRAICHEUR for x in avant)
            if frais:
                lignes += avant
                continue
            try:
                lues = [x for x in fonction(lire, maintenant.date(), avant) if x]
            except Exception as e:                        # noqa: BLE001 — jamais bloquant pour le moteur
                print(f"  taux_officiels : {prefixe} non relevé ({e})", file=sys.stderr)
                lues = []
            # Une réponse plus vieille que la ligne publiée ne la remplace pas.
            if lues and avant and max(x["date"] for x in lues) < max(x["date"] for x in avant):
                lues = []
            for x in lues:
                x["releve_utc"] = maintenant.strftime("%Y-%m-%dT%H:%M:%SZ")
            lignes += lues or avant
        copie = max((x["releve_utc"] for x in lignes), default="")
        out.append({"titre": titre, "nature": "taux", "lignes": lignes,
                    "mention": mention.format(copie=_jj(copie)) if copie else ""})
    return out


if __name__ == "__main__":
    # Bons du Trésor : repartir de quinze jours plus tôt, pour ouvrir au moins un
    # PDF. Sans cela, l'essai passerait même si le moteur ne savait pas les lire.
    ici = datetime.now(timezone.utc)
    il_y_a_15_j = (ici.date() - timedelta(days=15)).isoformat()
    groupes = relever({"groupes": [{"nature": "taux", "lignes": [
        {**x, "releve_utc": "2026-01-01T00:00:00Z", "lu_jusqu_au": il_y_a_15_j} for x in depart()]}]}, ici)
    print("Adjudications lues jusqu'au", *{x["lu_jusqu_au"] for x in groupes[0]["lignes"] if "lu_jusqu_au" in x})
    for g in groupes:
        print(f"== {g['titre']}")
        for x in g["lignes"]:
            print(f"  {x['nom']} : {x.get('bas', '')} {x['valeur']} % | {x['variation_pts']} pt | {x['detail']}")
    # Sept lignes, toutes relues à l'instant : une source muette fait échouer l'essai.
    frais = [x for g in groupes for x in g["lignes"] if x["releve_utc"] == ici.strftime("%Y-%m-%dT%H:%M:%SZ")]
    raise SystemExit(0 if len(frais) >= 7 else 1)
