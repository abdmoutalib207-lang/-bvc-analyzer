#!/usr/bin/env python3
"""Versements de dividendes de la fiche — 31/12/2026.

Demande d'Abd Moutalib (« Prépare PR dividendes ») : la fiche ne donnait que
le dernier dividende. Aradei affichait 5,4 % sans dire que 17,29 DH sur 23
sont exceptionnels.

⚠️ Ce module ne lit aucun document et n'invente aucun chiffre. Il RANGE deux
relevés déjà contrôlés dans `datasets/dividendes_publies.json` :
  · `datasets/dividendes_bvc.json` : le calendrier financier de la Bourse ;
  · `bpa.json` (`dividende_piece`) : le dividende voté, relevé à l'AMMC.
Pour le dernier dividende les deux doivent dire la même chose, part ordinaire
et part exceptionnelle comprises. Sinon la génération S'ARRÊTE, sauf cas
inscrit dans NOTES avec sa pièce.

    python3 pipeline/dividendes_publies.py            # écrit
    python3 pipeline/dividendes_publies.py --verifier # compare, n'écrit pas
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "datasets" / "dividendes_publies.json"
AMMC = "https://www.ammc.ma/sites/default/files/"
PREMIERE_ANNEE = 2024      # le calendrier relevé commence là

# Ce que le calendrier seul ne dit pas. Chaque note a été lue sur la pièce citée.
NOTES = {
    # Le calendrier range les quatre versements en « ordinaire », la pièce de
    # septembre écrit « distribution exceptionnelle ». Mais la société puise dans
    # sa prime d'émission chaque année (3,20 DH aux avis du 04/04/2024 et du
    # 26/03/2025) : un rendement « sans l'exceptionnel » tromperait. On dit d'où
    # vient l'argent, sans second rendement.
    "IMI": {"texte": "En 2026, 3,50 DH sont pris sur le report à nouveau (bénéfices gardés des années passées) et 2 DH "
                     "sur la prime d'émission (argent apporté par les actionnaires), que l'assemblée nomme "
                     "« distribution exceptionnelle ».",
            "court": "dont 2 pris sur la prime d'émission",
            "url": AMMC + "Avis_Immorente_Invest_AGOE_08_09_26.pdf", "page": 1},
    # Voté en dinars : 1,000 TND au titre de 2025, 0,880 en 2024, 0,700 en 2023.
    "ENK": {"texte": "La société vote son dividende en dinars tunisiens. Les montants en DH sont ceux du calendrier de la "
                     "Bourse ; ils n'ont pas encore été rapprochés du montant voté, d'où l'absence de rendement."},
}
# La pièce du registre donne le total ; le partage se lit sur une autre.
PIECE_DU_PARTAGE = {"SBS": (AMMC + "CP_SBM_2025.pdf", 1)}
# Aucun versement au calendrier, et comptes relus pour les années dont le relevé
# des états financiers ne porte pas le dividende.
SANS_VERSEMENT = {
    "CMT": "CMT_RFA_2024.pdf p.53, tableau des flux : 100 873 980 DH versés en 2023, rien en 2024",
}


def _arrondi(x: float) -> float:
    return round(float(x), 4)


def _source(texte: str) -> tuple[str | None, int | None]:
    u = re.search(r"https?://\S+?\.pdf", texte or "")
    p = re.search(r"p\.\s?(\d+)", texte or "")
    return (u.group(0) if u else None), (int(p.group(1)) if p else None)


def _jamais_verse(ticker: str, etats: Path, annees: list[str]) -> bool:
    """Vrai si les comptes relevés disent zéro pour chaque exercice."""
    if ticker in SANS_VERSEMENT:
        return True
    f = etats / f"{ticker}.json"
    if not f.exists():
        return False
    periodes = json.loads(f.read_text(encoding="utf-8")).get("periodes", {})
    return all(((periodes.get(f"FY{int(a) - 1}") or {}).get("donnees", {})
                .get("dividende_par_action_propose") or {}).get("valeur_mdh") == 0 for a in annees)


def construire(racine: Path = RACINE) -> dict:
    lire = lambda c: json.loads((racine / c).read_text(encoding="utf-8"))  # noqa: E731
    calendrier, bpa = lire("datasets/dividendes_bvc.json"), lire("bpa.json")
    tickers = sorted(t["symbol"] for t in lire("data.json")["tickers"])
    releve = re.search(r"relevé le (\d\d)/(\d\d)/(\d{4})", calendrier["_quoi"])
    if not releve:
        raise ValueError("date de relevé du calendrier introuvable")
    derniere = max(d["detachement"][:4] for v in calendrier["dividendes"].values() for d in v)
    annees = [str(a) for a in range(PREMIERE_ANNEE, int(derniere) + 1)]
    titres: dict = {}
    for t in tickers:
        brut = calendrier["dividendes"].get(t) or []
        piece = (bpa.get(t) or {}).get("dividende_piece") or {}
        # Une société entrée en bourse dans la période a pu verser avant : on se tait.
        if not brut and not (piece.get("dpa") == 0 and _jamais_verse(t, racine / "datasets/etats_financiers", annees)):
            continue
        lignes = []
        for d in sorted(brut, key=lambda x: (x["detachement"], x["type"] == "Exceptionnel"), reverse=True):
            ligne = {"d": d["detachement"], "p": d["paiement"], "m": _arrondi(d["montant_ajuste_split"])}
            if d["montant"] != d["montant_ajuste_split"]:
                ligne["v"] = _arrondi(d["montant"])       # par action de l'époque
            if d["type"] == "Exceptionnel":
                ligne["e"] = 1
            lignes.append(ligne)
        titre: dict = {"l": lignes}
        if piece:
            annee = str(piece["exercice"] + 1)
            du = [x for x in lignes if x["d"][:4] == annee]
            ordinaire = sum(x["m"] for x in du if "e" not in x)
            exceptionnel = sum(x["m"] for x in du if "e" in x)
            if abs(ordinaire + exceptionnel - piece["dpa"]) > 0.005:
                raise ValueError(f"{t} : calendrier {ordinaire + exceptionnel} ≠ pièce {piece['dpa']}")
            if abs(exceptionnel - (piece.get("exceptionnel") or 0)) > 0.005 and t not in NOTES:
                raise ValueError(f"{t} : part exceptionnelle {exceptionnel} au calendrier, "
                                 f"{piece.get('exceptionnel')} sur la pièce")
            if exceptionnel:
                url, page = PIECE_DU_PARTAGE.get(t) or _source(piece["source"])
                titre["dernier"] = {"annee": annee, "o": _arrondi(ordinaire), "e": _arrondi(exceptionnel),
                                    "url": url, "page": page}
        elif brut and t not in NOTES:
            raise ValueError(f"{t} : versements au calendrier sans pièce ni note")
        if t in NOTES:
            titre["note"] = NOTES[t]
        titres[t] = titre
    return {"_quoi": "Versements de dividendes affichés sur la fiche. Écrit par pipeline/dividendes_publies.py, "
                     "ne pas modifier à la main. d = détachement, p = paiement, m = DH par action d'aujourd'hui, "
                     "v = DH par action de l'époque si le nombre d'actions a changé, e = part exceptionnelle.",
            "source": "calendrier financier de la Bourse de Casablanca",
            "releve": "-".join(reversed(releve.groups())), "annees": annees, "titres": titres}


def texte(donnees: dict) -> str:
    """Un titre par ligne : diff lisible, fichier compact."""
    tete = {k: v for k, v in donnees.items() if k != "titres"}
    corps = ",\n".join(f"{json.dumps(t)}:{json.dumps(v, ensure_ascii=False, separators=(',', ':'))}"
                       for t, v in donnees["titres"].items())
    return json.dumps(tete, ensure_ascii=False)[:-1] + ',\n"titres":{\n' + corps + "\n}}\n"


def main() -> int:
    neuf = texte(construire())
    if "--verifier" in sys.argv:
        egal = SORTIE.exists() and SORTIE.read_text(encoding="utf-8") == neuf
        print("à jour" if egal else "À RÉGÉNÉRER : python3 pipeline/dividendes_publies.py")
        return 0 if egal else 1
    SORTIE.write_text(neuf, encoding="utf-8")
    print(f"{SORTIE.name} : {len(json.loads(neuf)['titres'])} titres, {len(neuf.encode())} octets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
