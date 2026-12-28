#!/usr/bin/env python3
"""Taux du Maroc et du monde pour la page « Marchés mondiaux » (28/12/2026).

Demande d'Abd Moutalib : les taux de la Fed et de la BCE, un bloc Maroc en
tête. Contexte affiché, HORS Score BVC : rien ici n'entre dans data.json.

UN TAUX N'EST PAS UN COURS. Il s'écrit en %, son mouvement en POINTS, avec la
date de la décision ou de l'adjudication. Jamais de « variation en % ».

⚠️ LES SOURCES, ET CE QU'ELLES PERMETTENT (conditions lues le 28/12/2026)
  Ministère des Finances  résultats des adjudications de bons du Trésor (PDF).
                      Pas de conditions propres au site ; la loi 31-13, art. 6,
                      permet de réutiliser une information publique publiée,
                      sans l'altérer, avec sa source et sa date.
  BCE                 réutilisation libre, source citée, valeurs non modifiées.
  Réserve fédérale    site du Conseil : domaine public, source citée.
                      (L'API de la Fed de New York a été écartée : ses
                      conditions engagent celui qui republie.)
  Trésor américain    publication de l'État fédéral, source citée.

⚠️ CE QUI A ÉTÉ ÉCARTÉ, ET POURQUOI
  La courbe des bons du Trésor de Bank Al-Maghrib : ses mentions légales
  interdisent la reproduction du site et renvoient, pour les données, à une
  charte qu'on n'a pas trouvée. Ne pas la relever sans accord écrit.
  Le taux directeur, lui, est une décision publique : une valeur et sa date,
  citées avec le lien du communiqué, tenues à la main dans
  `datasets/taux_maroc.json`. Après chaque réunion du Conseil, l'y inscrire :
  sinon la page le dit, et l'état du service passe « en retard ».

UNE FOIS PAR JOUR suffit. Une source muette garde sa dernière valeur et sa
date, et n'est redemandée qu'après `ATTENTE_ECHEC_H` heures. Rien ici ne lève
d'exception vers le moteur.

    python pipeline/taux_officiels.py     # essaie chaque source, n'écrit rien
"""

from __future__ import annotations

import csv
import io
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote

RACINE = Path(__file__).resolve().parent.parent
# Dit qui nous sommes, comme `seance_marche.UA`, mais sans accent : un en-tête
# HTTP est en ASCII, et le site de la Fed refuse (403) un « ô » mal encodé.
UA = "BVC-Analyzer/1.0 (controle de coherence des indicateurs)"

REGISTRE = RACINE / "datasets" / "taux_maroc.json"

URL_BCE = ("https://data-api.ecb.europa.eu/service/data/FM/B.U2.EUR.4F.KR.DFR.LEV"
           "?lastNObservations=3&format=csvdata&detail=dataonly")
LIEN_BCE = ("https://www.ecb.europa.eu/stats/policy_and_exchange_rates/"
            "key_ecb_interest_rates/html/index.en.html")
URL_FED = "https://www.federalreserve.gov/monetarypolicy/openmarket.htm"
URL_UST = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml"
           "?data=daily_treasury_yield_curve&field_tdr_date_value_month={mois}")
LIEN_UST = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView"
            "?type=daily_treasury_yield_curve&field_tdr_date_value_month={mois}")
URL_MEF = "https://www.finances.gov.ma/fr/Pages/communiques.aspx"

DELAI_S = 20             # par requête, durée TOTALE (voir `_lire`)
BUDGET_MEF_S = 60        # le site du ministère répond parfois en 40 s
ATTENTE_ECHEC_H = 3      # après un échec, on ne redemande pas avant
JOURS_SANS_LECTURE = 7   # au-delà, la page dit que la source n'a pas été relue
JOURS_ADJUDICATION = 183 # au-delà, un taux d'adjudication ne décrit plus rien
TAUX_MAX = 20.0          # au-delà, ce n'est plus un taux mais une erreur de lecture

# Les échéances affichées. Le Trésor marocain ne retient pas chaque semaine
# toutes les échéances : chacune garde la date de sa dernière adjudication
# retenue. ⚠️ 13 et 26 semaines sont écartées : le Trésor y retient souvent
# plusieurs taux à la fois (cinq le 03/11/2026), et aucun ne serait « le » taux.
ECHEANCES = ("52 semaines", "2 ans", "5 ans", "10 ans")

MOIS_EN = {m: i for i, m in enumerate(
    ("january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"), 1)}


# ── Lecture des réponses — fonctions pures ─────────────────────────────────

def _fr(txt) -> float | None:
    """« 2,361% » → 2.361. Rien d'autre qu'un nombre n'est accepté."""
    m = re.fullmatch(r"([+-]?\d+(?:,\d+)?)\s*%?", str(txt or "").strip())
    return float(m.group(1).replace(",", ".")) if m else None


def _taux_plausible(v) -> bool:
    return isinstance(v, (int, float)) and -2.0 <= v <= TAUX_MAX


def lire_bce(texte: str, aujourd_hui: str) -> dict | None:
    """Taux de la facilité de dépôt : la série ne porte que les CHANGEMENTS.

    Un changement annoncé mais pas encore en vigueur (date à venir) est ignoré.
    """
    obs = []
    for x in csv.DictReader(io.StringIO(texte or "")):
        d, v = str(x.get("TIME_PERIOD") or ""), x.get("OBS_VALUE")
        try:
            v = float(v)
        except (TypeError, ValueError):
            continue
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) and d <= aujourd_hui and _taux_plausible(v):
            obs.append((d, v))
    if not obs:
        return None
    obs.sort()
    d, v = obs[-1]
    return {"valeur": v, "depuis": d,
            "ecart_pts": round(v - obs[-2][1], 4) if len(obs) > 1 else None}


def lire_fed(html: str, aujourd_hui: str) -> dict | None:
    """Fourchette cible des fonds fédéraux : le changement le plus récent.

    Page « Open Market Operations » du Conseil : un titre par année, puis un
    tableau Date / Increase / Decrease / Level (%). L'année n'est que dans le
    titre : sans lui, pas de date, donc pas de valeur.
    """
    lignes = []
    annee = None
    for m in re.finditer(r"<h[2-6][^>]*>(.*?)</h[2-6]>|<tr[^>]*>(.*?)</tr>", html or "", re.S | re.I):
        if m.group(1) is not None:
            a = re.fullmatch(r"\s*((?:19|20)\d{2})\s*", re.sub(r"<[^>]+>|&nbsp;", " ", m.group(1)))
            annee = int(a.group(1)) if a else annee
            continue
        c = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&nbsp;", " ", x)).strip()
             for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", m.group(2), re.S | re.I)]
        if len(c) != 4 or annee is None:
            continue
        j = re.match(r"([A-Za-z]+)\.? (\d{1,2})\b", c[0])
        n = re.fullmatch(r"(\d+(?:\.\d+)?)\s*[-–—]\s*(\d+(?:\.\d+)?)", c[3])
        if not j or j.group(1).lower() not in MOIS_EN or not n:
            continue
        try:
            d = date(annee, MOIS_EN[j.group(1).lower()], int(j.group(2))).isoformat()
        except ValueError:
            continue
        bas, haut = float(n.group(1)), float(n.group(2))
        if d <= aujourd_hui and bas < haut and _taux_plausible(haut):
            lignes.append((d, bas, haut))
    if not lignes:
        return None
    lignes.sort()
    d, bas, haut = lignes[-1]
    return {"valeur": haut, "valeur_min": bas, "depuis": d,
            "ecart_pts": round(haut - lignes[-2][2], 4) if len(lignes) > 1 else None}


def lire_ust(xml: str, aujourd_hui: str) -> list:
    """[(date, taux à 10 ans)] du mois, dans l'ordre. Un jour sans valeur est omis."""
    out = []
    for bloc in re.findall(r"<m:properties>(.*?)</m:properties>", xml or "", re.S):
        d = re.search(r"<d:NEW_DATE[^>]*>(\d{4}-\d{2}-\d{2})", bloc)
        v = re.search(r"<d:BC_10YEAR[^>]*>(-?\d+(?:\.\d+)?)<", bloc)
        if d and v and d.group(1) <= aujourd_hui and _taux_plausible(float(v.group(1))):
            out.append((d.group(1), float(v.group(1))))
    return sorted(out)


class _Liens(HTMLParser):
    """`liens` : [adresse, texte] de chaque lien d'une page. Bibliothèque
    standard : le moteur n'installe pas de lecteur HTML."""

    def __init__(self):
        super().__init__()
        self.liens, self._ouvert = [], None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._ouvert = [(dict(attrs).get("href") or "").strip(), ""]
            self.liens.append(self._ouvert)

    def handle_endtag(self, tag):
        if tag == "a":
            self._ouvert = None

    def handle_data(self, data):
        if self._ouvert:
            self._ouvert[1] += data + " "


def resultats_mef(html: str) -> list:
    """[(date, lien https)] des résultats d'adjudication, du plus récent au plus ancien."""
    page, out = _Liens(), {}
    page.feed(html or "")
    page.close()
    for lien, texte in page.liens:
        m = re.fullmatch(r"R.sultat de l.adjudication du (\d{2})/(\d{2})/(\d{4})",
                         re.sub(r"\s+", " ", texte).strip())
        if m and re.match(r"https?://www\.finances\.gov\.ma/", lien) and lien.lower().endswith(".pdf"):
            out[f"{m.group(3)}-{m.group(2)}-{m.group(1)}"] = "https://" + lien.split("://", 1)[1]
    return sorted(out.items(), reverse=True)


def lire_adjudication(tables: list, texte: str, date_attendue: str) -> dict | None:
    """{"retenues": {échéance: {taux, ecart_pts}}, "illisibles": [échéances]}.

    None si le communiqué n'a pas la forme connue. ⚠️ Rien n'est deviné : la
    date écrite doit être celle annoncée, les lignes et les résultats se
    répondre une à une, et l'écart publié égaler « taux retenu − dernier
    taux ». Une ligne de tirets n'a rien retenu : elle est absente, ce n'est
    pas une erreur. Une ligne d'une autre forme est dite « illisible ».
    """
    m = re.search(r"Date de l.adjudication\s*:?\s*(\d{2})/(\d{2})/(\d{4})", texte or "")
    if not m or f"{m.group(3)}-{m.group(2)}-{m.group(1)}" != date_attendue:
        return None

    def plat(t):
        return [re.sub(r"\s+", " ", " ".join(str(c) for c in l if c)).strip() for l in t]
    gauche = next((plat(t) for t in tables if t and plat(t)[0] == "Caractéristiques des lignes"), None)
    droite = next((plat(t) for t in tables if t and plat(t)[0] == "Résultats"), None)
    if not gauche or not droite or len(gauche) != len(droite) or gauche[-1] != "Total":
        return None
    retenues, illisibles = {}, []
    for g, d in zip(gauche[2:-1], droite[2:-1]):
        if not d.strip("- "):
            continue
        an, sem = re.search(r"\b(\d{1,2}) ans\b", g), re.search(r"(?:^| )(\d{1,2}) .*semaines", g)
        ech = f"{an.group(1)} ans" if an else f"{sem.group(1)} semaines" if sem else "?"
        r = re.fullmatch(r"[\d ]+,\d (?:\d+,\d+%|-) (\d+,\d+)%(?: (?:(\d+,\d+)%|-))?(?: ([+-]?\d+,\d+|-))?", d)
        taux, avant, pb = (_fr(r.group(k)) for k in (1, 2, 3)) if r else (None, None, None)
        if (ech == "?" or ech in retenues or not _taux_plausible(taux) or taux <= 0
                or (avant is not None and (pb is None or abs((taux - avant) * 100 - pb) > 0.15))):
            illisibles.append(ech)
            continue
        retenues[ech] = {"taux": taux, "ecart_pts": round(taux - avant, 4) if avant is not None else None}
    return {"retenues": retenues, "illisibles": illisibles}


# ── Le registre du Maroc — tenu à la main, sur pièce ───────────────────────

def lire_registre(chemin=None) -> dict:
    try:
        return json.loads(Path(chemin or REGISTRE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def etat_registre(reg: dict, aujourd_hui: str) -> dict:
    """Le registre du taux directeur suit-il les réunions du Conseil ?

    {"derniere": date de la dernière décision inscrite, "reunion": la réunion
    passée sans décision inscrite (ou None), "prochaine": réunion à venir}.
    """
    td = reg.get("taux_directeur") or {}
    dec = sorted(str(x.get("reunion")) for x in td.get("decisions") or [])
    derniere = dec[-1] if dec else None
    reunions = sorted(td.get("reunions_connues") or [])
    # Le communiqué paraît le jour même : le lendemain, il doit être inscrit.
    manquees = [r for r in reunions if r < aujourd_hui and (derniere is None or r > derniere)]
    return {"derniere": derniere, "reunion": manquees[0] if manquees else None,
            "prochaine": next((r for r in reunions if r >= aujourd_hui), None)}


def ligne_bam(reg: dict, aujourd_hui: str) -> dict | None:
    td = reg.get("taux_directeur") or {}
    dec = sorted(td.get("decisions") or [], key=lambda x: str(x.get("reunion")))
    if not dec:
        return None
    x, e = dec[-1], etat_registre(reg, aujourd_hui)
    return {"cle": "bam", "type": "taux", "genre": "directeur",
            "nom": "Taux directeur",
            "valeur": x["taux"], "depuis": x["depuis"], "ecart_pts": x.get("ecart_pts"),
            "confirme_le": x["reunion"], "prochaine_reunion": e["prochaine"],
            "source": "Bank Al-Maghrib, communiqué du Conseil", "lien": x["lien"]}


def ligne_bon(ech: str, d: str, taux: float, ecart, lien: str) -> dict:
    return {"cle": f"bdt_{ech.replace(' ', '_')}", "type": "taux", "genre": "adjudication",
            "nom": f"Bons du Trésor {ech}", "valeur": taux, "date_valeur": d, "ecart_pts": ecart,
            "source": "Ministère de l'Économie et des Finances, résultat d'adjudication",
            "lien": quote(lien, safe=":/%")}


# ── Le réseau — borné, une fois par jour ───────────────────────────────────

def _lire(url: str, delai: float = DELAI_S) -> bytes:
    """Le contenu, en `delai` secondes AU TOTAL : `timeout` de requests ne
    borne que l'attente entre deux morceaux, pas un envoi au compte-gouttes."""
    import requests
    fin = time.monotonic() + delai
    with requests.get(url, timeout=(10, delai), stream=True, headers={"User-Agent": UA}) as r:
        if r.status_code != 200:
            raise RuntimeError(f"HTTP {r.status_code}")
        morceaux = []
        for m in r.iter_content(65536):
            morceaux.append(m)
            if time.monotonic() > fin:
                raise TimeoutError(f"plus de {delai} s")
    return b"".join(morceaux)


def _bce(auj, anciennes, suivi) -> list:
    x = lire_bce(_lire(URL_BCE).decode("utf-8", "replace"), auj)
    return [] if not x else [{"cle": "bce", "type": "taux", "genre": "directeur",
                              "nom": "BCE, taux de dépôt", **x,
                              "source": "BCE", "lien": LIEN_BCE, "lu_le": auj}]


def _fed(auj, anciennes, suivi) -> list:
    x = lire_fed(_lire(URL_FED).decode("utf-8", "replace"), auj)
    return [] if not x else [{"cle": "fed", "type": "taux", "genre": "directeur",
                              "nom": "Fed, taux directeur", **x,
                              "source": "Réserve fédérale (Conseil des gouverneurs)",
                              "lien": URL_FED, "lu_le": auj}]


def _ust(auj, anciennes, suivi) -> list:
    j = date.fromisoformat(auj)
    mois = [j.strftime("%Y%m")]
    obs = lire_ust(_lire(URL_UST.format(mois=mois[0])).decode("utf-8", "replace"), auj)
    if len(obs) < 2:                    # début de mois : il manque la veille
        mois.append((j.replace(day=1) - timedelta(days=1)).strftime("%Y%m"))
        obs = sorted(lire_ust(_lire(URL_UST.format(mois=mois[1])).decode("utf-8", "replace"), auj) + obs)
    if not obs:
        return []
    d, v = obs[-1]
    return [{"cle": "ust10", "type": "taux", "genre": "marche", "nom": "États-Unis, taux à 10 ans",
             "valeur": v, "date_valeur": d,
             "ecart_pts": round(v - obs[-2][1], 4) if len(obs) > 1 else None,
             "ecart_depuis": obs[-2][0] if len(obs) > 1 else None,
             "source": "Trésor américain, taux au pair", "lu_le": auj,
             "lien": LIEN_UST.format(mois=d[:7].replace("-", ""))}]


def _tables_pdf(brut: bytes) -> tuple[list, str]:
    import pdfplumber
    with pdfplumber.open(io.BytesIO(brut)) as pdf:
        return ([t for p in pdf.pages for t in p.extract_tables()],
                "\n".join(p.extract_text() or "" for p in pdf.pages))


def _mef(auj, anciennes, suivi) -> list:
    """Les adjudications parues depuis la dernière lue, de la plus ancienne à
    la plus récente. Les échéances non retenues gardent leur ligne : c'est
    `relever` qui la reprend. Interrompue, la lecture reprendra où elle en est."""
    fin = time.monotonic() + BUDGET_MEF_S
    liste = resultats_mef(_lire(URL_MEF).decode("utf-8", "replace"))
    if not liste:
        raise RuntimeError("aucun résultat d'adjudication sur la page")
    lu, neuves = suivi.get("lu_jusqu_au") or "", {}
    for d, lien in sorted(liste):
        if d <= lu or d > auj:
            continue
        try:
            reste = fin - time.monotonic()
            if reste < 5:
                raise TimeoutError("temps imparti dépassé")
            r = lire_adjudication(*_tables_pdf(_lire(quote(lien, safe=":/%"), reste)), d)
        except Exception as e:  # noqa: BLE001 — ce qui est lu est gardé, le reste attendra
            suivi["erreur"] = f"adjudication du {d} : {type(e).__name__}: {str(e)[:80]}"
            suivi["incomplet"] = True
            break
        if r is None or any(e == "?" or e in ECHEANCES for e in r["illisibles"]):
            suivi["illisibles"] = sorted({*(suivi.get("illisibles") or []), d})[-4:]
        for ech, x in (r or {"retenues": {}})["retenues"].items():
            if ech in ECHEANCES:
                neuves[ech] = ligne_bon(ech, d, x["taux"], x["ecart_pts"], lien)
        suivi["lu_jusqu_au"] = d
    return list(neuves.values())


SOURCES = {"mef": _mef, "fed": _fed, "bce": _bce, "ust10": _ust}


def _a_demander(suivi: dict, maintenant: datetime) -> bool:
    if suivi.get("lu_le") == maintenant.date().isoformat():
        return False
    try:
        essai = datetime.strptime(suivi["essai_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (KeyError, TypeError, ValueError):
        return True
    return maintenant - essai >= timedelta(hours=ATTENTE_ECHEC_H)


NOTE_MAROC = ("Le taux directeur est fixé par Bank Al-Maghrib. Pour les bons du Trésor, c'est le taux "
              "auquel l'État a emprunté à sa dernière adjudication retenue.")
NOTE_MONDE = ("La Fed et la BCE décident de leur taux directeur. Le taux à 10 ans se forme chaque jour "
              "sur le marché.")
NOMS_SOURCES = {"mef": "Bons du Trésor", "fed": "Fed", "bce": "BCE", "ust10": "Trésor américain"}


def _jj(iso) -> str:
    return "/".join(reversed(str(iso)[:10].split("-")))


def alertes(reg: dict, suivi: dict, auj: str) -> tuple[list, list]:
    """(Maroc, monde) : ce que la page doit dire quand un taux peut avoir vieilli."""
    j, maroc, monde = date.fromisoformat(auj), [], []
    r = etat_registre(reg, auj)["reunion"]
    if r:
        maroc.append(f"Bank Al-Maghrib s'est réunie le {_jj(r)} : sa décision n'est pas encore relevée ici.")
    for d in (suivi.get("mef") or {}).get("illisibles") or []:
        if (j - date.fromisoformat(d)).days <= 35:
            maroc.append(f"Adjudication du {_jj(d)} : résultat non lu, à voir sur le site du ministère.")
    for k, s in suivi.items():
        vu = s.get("lu_le") or s.get("depuis_le")
        if vu and (j - date.fromisoformat(vu)).days > JOURS_SANS_LECTURE:
            (maroc if k == "mef" else monde).append(f"{NOMS_SOURCES.get(k, k)} : source non relue depuis le {_jj(vu)}.")
    return maroc, monde


def relever(ancien: dict | None, maintenant: datetime, sources=None, registre=None) -> tuple[list, dict]:
    """(les deux groupes de taux, le suivi des sources). Ne lève jamais pour
    une source : `ancien` est le fichier publié, et chaque ligne y reste tant
    qu'une plus récente ne l'a pas remplacée."""
    ancien = ancien if isinstance(ancien, dict) else {}
    sources = SOURCES if sources is None else sources
    auj = maintenant.date().isoformat()
    reg = lire_registre() if registre is None else registre
    bons = reg.get("bons_du_tresor") or {}
    lignes = {}
    for x in bons.get("dernieres") or []:
        l = ligne_bon(x["echeance"], x["date"], x["taux"], x.get("ecart_pts"), x["lien"])
        lignes[l["cle"]] = l
    for g in ancien.get("groupes") or []:
        for l in g.get("lignes") or []:
            c = l.get("cle")
            if c and not (c in lignes and str(lignes[c].get("date_valeur")) > str(l.get("date_valeur"))):
                lignes[c] = l
    suivi = {k: dict(v) for k, v in (ancien.get("sources_taux") or {}).items()
             if k in sources and isinstance(v, dict)}
    for k in sources:
        suivi.setdefault(k, {"depuis_le": auj})
    if "mef" in suivi:                  # le registre peut avoir été avancé à la main
        suivi["mef"]["lu_jusqu_au"] = max(suivi["mef"].get("lu_jusqu_au") or "", bons.get("lues_jusqu_au") or "")

    def une(nom):
        s = suivi[nom]
        if not _a_demander(s, maintenant):
            return []
        s["essai_utc"] = maintenant.strftime("%Y-%m-%dT%H:%M:%SZ")
        s.pop("erreur", None)
        try:
            r = sources[nom](auj, lignes, s)
            if not s.pop("incomplet", False):
                if r or nom == "mef":   # une semaine sans adjudication n'est pas une panne
                    s["lu_le"] = auj
                else:
                    s["erreur"] = "réponse sans taux lisible"
            return r
        except Exception as e:  # noqa: BLE001 — une source muette ne bloque pas le moteur
            s["erreur"] = f"{type(e).__name__}: {str(e)[:120]}"
            return []
    if sources:
        with ThreadPoolExecutor(len(sources)) as ex:
            for r in list(ex.map(une, list(sources))):
                lignes.update({l["cle"]: l for l in r})
    limite = (maintenant.date() - timedelta(days=JOURS_ADJUDICATION)).isoformat()
    bam = ligne_bam(reg, auj)           # toujours relu dans le registre
    maroc = ([bam] if bam else []) + [
        lignes[c] for c in (f"bdt_{e.replace(' ', '_')}" for e in ECHEANCES)
        if c in lignes and lignes[c]["date_valeur"] >= limite]
    monde = [lignes[c] for c in ("fed", "bce", "ust10") if c in lignes]
    a_maroc, a_monde = alertes(reg, suivi, auj)
    return ([{"titre": "Maroc", "note": NOTE_MAROC, "alertes": a_maroc, "lignes": maroc},
             {"titre": "Taux internationaux", "note": NOTE_MONDE, "alertes": a_monde, "lignes": monde}],
            suivi)


if __name__ == "__main__":
    t0, ici = time.monotonic(), datetime.now(timezone.utc)
    # Quinze jours en arrière, pour ouvrir au moins un communiqué PDF : sans
    # PDF à lire, l'essai passerait même si le moteur ne savait pas les ouvrir.
    essai = lire_registre()
    essai["bons_du_tresor"]["lues_jusqu_au"] = (ici.date() - timedelta(days=15)).isoformat()
    g, s = relever({}, ici, registre=essai)
    for x in g:
        print(f"\n{x['titre']}")
        for l in x["lignes"]:
            print("  ", json.dumps(l, ensure_ascii=False))
    print("\nSources :", json.dumps(s, ensure_ascii=False), f"({time.monotonic() - t0:.1f} s)")
    sys.exit(0 if not any(v.get("erreur") for v in s.values()) else 1)
