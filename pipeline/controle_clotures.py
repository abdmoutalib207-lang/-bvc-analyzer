#!/usr/bin/env python3
"""Nos clôtures contre le bulletin de la cote de la Bourse — 27/12/2026.

Demandé par l'audit du 26/12/2026 (Mo2) : les 83 clôtures relues chaque soir
contre la Bourse elle-même. Le bulletin est la pièce officielle de la séance ;
nos cours viennent d'une société de bourse et d'IDBourse. C'est donc une
vérification EXTÉRIEURE, pas un second avis de la même source.

CE QUI ALERTE, depuis le 28/12/2026 (demande d'Abd Moutalib : finir les défauts
de l'audit du 27/12) — le contrôle échoue, GitHub envoie son courriel :
  1. dès la PREMIÈRE clôture en écart. Le seuil de trois laissait passer
     Zellidja, seule fausse à chaque fois, pendant 21 séances (05/06 → 03/08) ;
  2. le MASI publié n'est pas celui du bulletin, à un centième près ;
  3. un montant échangé impossible : montant ÷ quantité est un prix moyen, il ne
     peut pas sortir du plus bas / plus haut de la séance. Ce n'est pas un
     seuil, c'est de l'arithmétique (« volume × clôture proche du montant »,
     proposé par l'audit, aurait sonné à tort : jusqu'à 14 % d'écart légitime) ;
  4. un bulletin (ou son MASI) toujours pas lu le soir de la séance SUIVANTE.
     Le premier soir est dit sans alerte. On compte en séances : un week-end ou
     un jour férié ne compte pas. Un bulletin reçu incomplet compte comme non
     lu (31/12/2026) : la Bourse réécrit le fichier plusieurs fois dans la
     soirée, et l'a servi coupé le 30/12 à 17 h 58.

Rejoué le 28/12/2026 sur les 94 contrôles du soir déjà passés (25/08 → 28/12),
bougies telles qu'elles étaient à l'heure de chacun : depuis le 30/09, trois
soirs auraient alerté, tous pour un vrai manque (16/11 moteur arrêté, 25/11
Laprophan sans bougie le jour de son introduction, 21/12 Immorente écarté).
MASI : 22, 23 et 24/09, trois valeurs figées en pleine séance, jusqu'à 256
points. Montants : le seul 16/12 (Holcim, CFG, SGTM). Aucune fausse alerte.

    python pipeline/controle_clotures.py --seances            → les 2 dernières séances
    python pipeline/controle_clotures.py --dossier D          → lit D/AAAA-MM-JJ.pdf

Deux séances, parce que la Bourse réécrit chaque bulletin le lendemain à 15 h
(en-tête Last-Modified, relevé sur 13 séances de suite en décembre 2026) : si
celui du soir n'est pas encore là, la veille est au moins vérifiée.

Pour chaque action du bulletin (appariée par ISIN, jamais par nom ni par code) :
  T   titre échangé      → notre bougie existe, clôture au centime ;
  NT  titre non échangé  → pas de bougie, ou une bougie à volume nul ;
  S   suspendu           → idem.
Ouverture, plus haut et plus bas sont comparés aussi, mais ne sont que LISTÉS.

Rejoué le 27/12/2026 sur 135 bulletins, du 01/06 au 25/12/2026 : 8 825 clôtures
échangées comparées, aucune fausse. Seuls écarts : Bank of Africa avant le
22/10 (série ajustée de l'attribution gratuite, 43/44) et 34 volumes recopiés
du 22 au 28/09. Depuis le 22/10 : aucun écart, donc aucune fausse alerte.

Il n'écrit rien dans le dépôt et ne corrige rien (R11 : une correction se fait
sur la pièce, à la main). Code de sortie : 1 si l'un des quatre cas ci-dessus se
présente ou si le bulletin lu n'est pas exploitable ; 0 sinon.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from bvc_config import ISIN_MAP, SPLITS, univers_au  # noqa: E402

CANDLES = RACINE / "pipeline" / "candles"
MASI = RACINE / "pipeline" / "masi_history.json"
DONNEES = RACINE / "data.json"
MAX_ECARTS = 0          # la première clôture fausse alerte (28/12/2026 ; 3 auparavant)
TOL = 0.005
TOL_MASI = 0.01         # le bulletin arrondit au centième, nous gardons quatre décimales
TOL_PRIX_MOYEN = 0.01   # un pas de cotation : le montant servi est arrondi au centime
MIN_ACTIONS = 60        # en dessous, le bulletin est mal lu : on ne conclut pas
CHAMPS = (("o", "ouverture"), ("h", "haut"), ("l", "bas"))


def bougies(ticker: str, dossier: Path = CANDLES) -> dict:
    try:
        s = json.loads((dossier / f"{ticker}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {b["d"]: b for b in s if isinstance(b, dict) and b.get("d")} if isinstance(s, list) else {}


def dernieres_seances(n: int = 2, dossier: Path = CANDLES) -> list:
    """Les `n` séances les plus récentes portées par nos bougies, la dernière en tête."""
    jours = set()
    for f in dossier.glob("*.json"):
        jours.update(sorted(bougies(f.stem, dossier))[-n:])
    return sorted(jours, reverse=True)[:n]


def clotures_admises(ticker: str, jour: str, cloture, splits=None) -> list:
    """La clôture du bulletin, et la même ramenée après une division POSTÉRIEURE.

    Le soir d'une division (registre SPLITS), le bulletin de la veille cite
    l'ancien cours et notre série est déjà ajustée : ce n'est pas un écart."""
    if cloture is None:
        return []
    admises, ajustee = [cloture], cloture
    for op in (SPLITS if splits is None else splits).get(ticker) or []:
        if jour < op["date"]:
            ajustee = round(ajustee / op["ratio"], 2)
            admises.append(ajustee)
    return admises


def comparer(cote: dict, lire=bougies, univers=None) -> dict:
    """Fonction pure : `cote` vient de `bulletin_cote.lire_cote`."""
    jour = cote["seance"]
    titres = list(univers if univers is not None else univers_au(jour))
    actions, res = cote["actions"], {
        "seance": jour, "numero": cote.get("numero"), "compares": 0, "echanges": 0,
        "clotures": [], "extremes": [], "absents_du_bulletin": [],
        "illisibles": list(cote.get("illisibles") or [])}
    for t in titres:
        x = actions.get(ISIN_MAP.get(t))
        if x is None:
            res["absents_du_bulletin"].append(t)
            continue
        res["compares"] += 1
        b = lire(t).get(jour)
        if x["statut"] != "T":
            if b is not None and (b.get("v") or 0) > 0:
                res["clotures"].append({"titre": t, "nous": b.get("c"), "bourse": None,
                                        "motif": f"{b['v']} titres chez nous, non échangé à la Bourse"})
            continue
        res["echanges"] += 1
        if b is None:
            res["clotures"].append({"titre": t, "nous": None, "bourse": x["cloture"],
                                    "motif": "séance absente de nos bougies"})
            continue
        admises = clotures_admises(t, jour, x["cloture"])
        if b.get("c") is None or not any(abs(b["c"] - a) <= TOL for a in admises):
            res["clotures"].append({"titre": t, "nous": b.get("c"), "bourse": x["cloture"],
                                    "motif": "clôture différente"})
        for k, nom in CHAMPS:
            if b.get(k) is None or x[nom] is None or abs(b[k] - x[nom]) > TOL:
                res["extremes"].append({"titre": t, "champ": nom, "nous": b.get(k), "bourse": x[nom]})
    return res


def comparer_masi(officiel: dict | None, seance: str, historique: dict,
                  publie: dict | None = None) -> dict:
    """Le MASI du bulletin contre le nôtre. Pure.

    `historique` : {séance: valeur} (`masi_history.json`) ; `publie` : le bloc
    `masi` de data.json, comparé aussi quand il porte cette séance.
    `lu` faux : l'indice ne se lit pas au bulletin — ni accord, ni écart."""
    if not officiel or officiel.get("valeur") is None:
        return {"lu": False, "bourse": None, "nous": None, "ecarts": []}
    v, nous = officiel["valeur"], historique.get(seance)
    ecarts = []
    if nous is None:
        ecarts.append(f"MASI absent de notre historique, {v} à la Bourse")
    elif abs(nous - v) > TOL_MASI:
        ecarts.append(f"MASI {nous} dans notre historique, {v} à la Bourse ({nous - v:+.2f} points)")
    p = publie or {}
    if str(p.get("asof") or "")[:10] == seance and (
            p.get("value") is None or abs(p["value"] - v) > TOL_MASI):
        ecarts.append(f"MASI {p.get('value')} publié, {v} à la Bourse")
    return {"lu": True, "bourse": v, "nous": nous, "ecarts": ecarts}


def montants_impossibles(cote: dict, lignes: list) -> tuple[int, list]:
    """(titres jugés, écarts) : montant ÷ quantité hors du plus bas / plus haut.

    `lignes` : les titres de data.json. Seules celles qui portent la séance du
    bulletin, une quantité et un montant sont jugées ; les autres se taisent."""
    n, faux = 0, []
    for t in lignes or []:
        x = cote["actions"].get(ISIN_MAP.get(t.get("symbol")))
        if (not x or x["statut"] != "T" or None in (x["bas"], x["haut"])
                or (t.get("_meta") or {}).get("prix_asof") != cote["seance"]
                or not t.get("vol") or not t.get("echange_dh")):
            continue
        n += 1
        moyen = t["echange_dh"] / t["vol"]
        if not x["bas"] - TOL_PRIX_MOYEN <= moyen <= x["haut"] + TOL_PRIX_MOYEN:
            faux.append({"titre": t["symbol"], "moyen": round(moyen, 2),
                         "bas": x["bas"], "haut": x["haut"]})
    return n, faux


def non_lus(attendus: list, lus, deja_lus=()) -> tuple[list, list]:
    """(dits sans alerte, en alerte) parmi les séances dont la pièce manque ce soir. Pure.

    `attendus` : nos séances, la dernière en tête. La dernière a jusqu'à la
    séance suivante. Une séance antérieure absente ce soir alerte, sauf si elle
    a déjà été lue un soir précédent (`deja_lus`) : le site est alors
    injoignable depuis ce soir seulement."""
    manquants = [j for j in attendus if j not in set(lus)]
    alerte = [j for j in manquants if j != attendus[0] and j not in set(deja_lus)]
    return [j for j in manquants if j not in alerte], alerte


def verdict(res: dict, attendue: str | None = None) -> tuple[bool, str]:
    """(conforme, phrase). Un bulletin mal lu n'est jamais un « tout va bien »."""
    if attendue and res["seance"] != attendue:
        return False, f"le bulletin lu porte la séance {res['seance']}, {attendue} attendue"
    if res["illisibles"]:
        return False, f"{len(res['illisibles'])} ligne(s) du bulletin illisible(s)"
    if res["compares"] < MIN_ACTIONS:
        return False, f"{res['compares']} titres lus au bulletin, {MIN_ACTIONS} au moins attendus"
    n = len(res["clotures"])
    return n <= MAX_ECARTS, (f"{res['compares']} titres comparés, {res['echanges']} échangés, "
                             f"{n} clôture(s) en écart (alerte dès la première)")


def rapport(res: dict, ok: bool, phrase: str) -> str:
    L = [f"### Clôtures contre le bulletin de la cote n° {res['numero']} — séance du {res['seance']}", "",
         ("✅ " if ok else "❌ ") + phrase, ""]
    if res["clotures"]:
        L += ["| titre | nous | Bourse | motif |", "|---|---:|---:|---|"]
        L += [f"| {e['titre']} | {e['nous']} | {e['bourse']} | {e['motif']} |" for e in res["clotures"]]
        L.append("")
    if res["extremes"]:
        L.append("Ouverture, plus haut, plus bas (sans alerte) : " + " ; ".join(
            f"{e['titre']} {e['champ']} {e['nous']} contre {e['bourse']}" for e in res["extremes"]))
    if res["absents_du_bulletin"]:
        L.append("Absents du bulletin : " + ", ".join(res["absents_du_bulletin"]))
    if res["illisibles"]:
        L += ["Lignes illisibles :"] + [f"- `{x}`" for x in res["illisibles"]]
    return "\n".join(L) + "\n"


def _dire(texte: str) -> None:
    print(texte)
    resume = os.environ.get("GITHUB_STEP_SUMMARY")
    if resume:
        with open(resume, "a", encoding="utf-8") as fh:
            fh.write(texte + "\n")


def _alerte(texte: str) -> None:
    """Dite dans le résumé, et en tête de la page du contrôle qu'ouvre le courriel."""
    _dire(f"❌ {texte}")
    print(f"::error title=Contrôle du soir::{texte}")


def _json(chemin: Path) -> dict:
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        print(f"⚠️ {chemin.name} illisible : {err!r}", file=sys.stderr)
        return {}


def complet(pdf_chemin: Path) -> bool:
    """Un PDF entier commence par %PDF- et finit par %%EOF. Coupé, il se lirait à moitié."""
    contenu = pdf_chemin.read_bytes()
    return contenu.startswith(b"%PDF-") and b"%%EOF" in contenu[-1024:]


def controler(seance: str, pdf_chemin: Path) -> tuple[bool, bool]:
    """(conforme, MASI lu au bulletin) pour une séance."""
    import pdfplumber
    from pipeline.bulletin_cote import lire_cote, lire_masi
    with pdfplumber.open(pdf_chemin) as pdf:
        cote, officiel = lire_cote(pdf), lire_masi(pdf)
    if not cote["seance"]:
        _alerte(f"Bulletin du {seance} : aucune cote lisible, la mise en page a changé.")
        return False, False
    res = comparer(cote)
    ok, phrase = verdict(res, seance)
    _dire(rapport(res, ok, phrase))
    if not ok:
        titres = ", ".join(e["titre"] for e in res["clotures"][:10])
        print(f"::error title=Contrôle du soir::Séance du {seance} : {phrase}"
              + (f" — {titres}" if titres else ""))
    data = _json(DONNEES)
    m = comparer_masi(officiel, seance, _json(MASI).get("seances") or {}, data.get("masi"))
    for e in m["ecarts"]:
        _alerte(f"Séance du {seance} : {e}")
    if m["lu"] and not m["ecarts"]:
        _dire(f"✅ MASI du {seance} : {m['bourse']} au bulletin, {m['nous']} chez nous.")
    n, faux = montants_impossibles(cote, data.get("tickers") or [])
    for e in faux:
        _alerte(f"Séance du {seance} : {e['titre']}, montant ÷ quantité = {e['moyen']} DH, hors de la "
                f"séance ({e['bas']} à {e['haut']})")
    if n and not faux:
        _dire(f"✅ Montants échangés du {seance} : {n} titres, prix moyen dans la séance pour tous.")
    return ok and not m["ecarts"] and not faux, m["lu"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seances", action="store_true")
    ap.add_argument("--dossier", type=Path)
    ap.add_argument("--deja-lus", default="", help="séances déjà lues un soir précédent, séparées par des espaces")
    ap.add_argument("--lus", type=Path, help="fichier où écrire les séances lues en entier ce soir")
    a = ap.parse_args(argv)
    jours = dernieres_seances()
    if a.seances or not a.dossier:
        print("\n".join(jours))
        return 0 if jours else 1
    ok, lus, sans_masi, coupes = True, [], [], []
    for j in jours:
        f = a.dossier / f"{j}.pdf"
        if f.is_file() and not complet(f):
            coupes.append(j)
        elif f.is_file():
            conforme, masi_lu = controler(j, f)
            ok = conforme and ok
            (lus if masi_lu else sans_masi).append(j)
    dits, alertes = non_lus(jours, lus, a.deja_lus.split())
    quoi = {j: "clôtures lues, mais pas le MASI au bulletin" if j in sans_masi
            else "bulletin de la cote reçu incomplet, donc pas lu" if j in coupes
            else "bulletin de la cote pas lu" for j in jours}
    for j in dits:
        _dire(f"⚠️ Séance du {j} NON vérifiée : {quoi[j]}. Alerte s'il manque encore à la séance suivante."
              if j == jours[0] else
              f"⚠️ Séance du {j} : {quoi[j]} ce soir, mais déjà vérifiée un soir précédent.")
        print(f"::warning::Séance du {j} : {quoi[j]} ce soir.")
    for j in alertes:
        _alerte(f"Séance du {j} : {quoi[j]}, et la séance suivante est déjà passée. À vérifier à la main.")
    if a.lus:
        a.lus.write_text("\n".join(lus) + ("\n" if lus else ""), encoding="utf-8")
    return 0 if ok and not alertes else 1


if __name__ == "__main__":
    sys.exit(main())
