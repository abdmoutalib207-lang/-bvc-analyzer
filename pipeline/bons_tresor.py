"""Bons du Trésor marocains : le dernier taux retenu à l'adjudication, par échéance.

Source : les communiqués PDF du ministère de l'Économie et des Finances
(« Résultat de l'adjudication du … »), lisibles depuis GitHub. Ils remplacent
l'export de Bank Al-Maghrib, qui refuse GitHub (403 au premier passage du
28/12/2026) : on ne contourne pas ce refus.

⚠️ CE N'EST PAS UN TAUX DU JOUR. C'est ce que le Trésor a accepté la dernière
fois qu'il a levé cette échéance, parfois plusieurs semaines plus tôt : la date
d'adjudication est toujours écrite. 13 et 26 semaines sont écartées, le Trésor
y retient souvent plusieurs taux à la fois.

Droits : pas de conditions propres au site ; la loi 31-13, art. 6, permet de
réutiliser une information publique publiée, avec sa source et sa date.

La mémoire est dans les lignes publiées (`lu_jusqu_au`) ; le point de départ
dans `datasets/bons_tresor_adjudications.json`. Hors Score BVC.
"""
from __future__ import annotations

import io
import json
import re
import sys
import time
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote

DEPART = Path(__file__).resolve().parent.parent / "datasets" / "bons_tresor_adjudications.json"
URL_MEF = "https://www.finances.gov.ma/fr/Pages/communiques.aspx"
ECHEANCES = ("52 semaines", "2 ans", "5 ans", "10 ans")
BUDGET_S = 60           # pour tout le relevé ; le site répond parfois en 40 s
JOURS_MAX = 183         # au-delà, le taux d'une échéance ne dit plus rien
TAUX_MAX = 20.0         # au-delà, c'est une erreur de lecture


def _fr(txt) -> float | None:
    """« 2,361% » → 2.361. Rien d'autre qu'un nombre n'est accepté."""
    m = re.fullmatch(r"([+-]?\d+(?:,\d+)?)\s*%?", str(txt or "").strip())
    return float(m.group(1).replace(",", ".")) if m else None


def _taux_plausible(v) -> bool:
    return isinstance(v, (int, float)) and -2.0 <= v <= TAUX_MAX


# ── Lecture des réponses ─────────────────────────────────────────────────────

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


def _tables_pdf(brut: bytes) -> tuple[list, str]:
    import pdfplumber
    with pdfplumber.open(io.BytesIO(brut)) as pdf:
        return ([t for p in pdf.pages for t in p.extract_tables()],
                "\n".join(p.extract_text() or "" for p in pdf.pages))


# ── Les lignes de la page ────────────────────────────────────────────────────

def ligne(ech: str, jour: str, taux: float, ecart, lien: str, lu: str) -> dict:
    jj = "/".join(reversed(jour.split("-")))
    return {"ticker": f"MEF_BON_{ech.replace(' ', '_').upper()}", "nom": f"Bons du Trésor {ech}", "echeance": ech,
            "valeur": taux, "unite": "%", "date": jour, "variation_pts": ecart,
            "detail": f"adjugés le {jj}" + ("" if ecart is None else ", écart avec l'adjudication précédente"),
            "source": "Ministère de l'Économie et des Finances", "lien": quote(lien, safe=":/%"), "lu_jusqu_au": lu}


def depart() -> list:
    """Les lignes relevées sur pièce le 28/12/2026, tant que rien n'est publié."""
    d = json.loads(DEPART.read_text(encoding="utf-8"))
    return [{**ligne(x["echeance"], x["date"], x["taux"], x["ecart_pts"], x["lien"], d["lues_jusqu_au"]),
             "releve_utc": d["releve_utc"]} for x in d["dernieres"]]


def relever_bons(lire, jour: date, avant: list) -> list:
    """`avant`, mis à jour par les communiqués parus depuis. Un PDF qui ne
    répond pas arrête la lecture là : elle reprendra au même point. Un résultat
    d'une forme inconnue n'est pas deviné : la ligne dit qu'il reste à lire."""
    fin = time.monotonic() + BUDGET_S
    lignes = {x["echeance"]: {**x} for x in avant}
    lu = max((x["lu_jusqu_au"] for x in avant), default="")
    parus = resultats_mef(lire(URL_MEF, delai=BUDGET_S, brut=True).decode("utf-8", "replace"))
    if not parus:
        raise RuntimeError("aucun résultat d'adjudication sur la page du ministère")
    for d, lien in sorted(parus):
        if d <= lu or d > jour.isoformat():
            continue
        try:
            reste = fin - time.monotonic()
            if reste < 5:
                raise TimeoutError("temps imparti dépassé")
            r = lire_adjudication(*_tables_pdf(lire(quote(lien, safe=":/%"), delai=reste, brut=True)), d)
        except Exception as e:  # noqa: BLE001 — ce qui est lu est gardé, le reste attendra
            print(f"  bons_tresor : adjudication du {d} non lue ({type(e).__name__}: {str(e)[:80]})", file=sys.stderr)
            break
        lu = d
        for ech, x in (r or {"retenues": {}})["retenues"].items():
            if ech in ECHEANCES:
                lignes[ech] = ligne(ech, d, x["taux"], x["ecart_pts"], lien, d)
        for ech in (lignes if r is None or "?" in r["illisibles"] else r["illisibles"]):
            if ech in lignes and lignes[ech]["date"] < d:
                jj = "/".join(reversed(d.split("-")))
                lignes[ech].update(a_relever=True, detail=lignes[ech]["detail"].split(" · ⚠")[0]
                                   + f" · ⚠ résultat du {jj} à lire chez le ministère")
    limite = (jour - timedelta(days=JOURS_MAX)).isoformat()
    return [{**lignes[e], "lu_jusqu_au": lu} for e in ECHEANCES if e in lignes and lignes[e]["date"] >= limite]
