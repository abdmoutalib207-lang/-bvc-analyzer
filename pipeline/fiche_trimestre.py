"""Le bloc « Dernier trimestre » de la fiche titre (lot 2, 19/12/2026).

Source unique : `datasets/indicateurs_trimestriels/<PERIODE>/<TICKER>.json`,
les communiqués « indicateurs trimestriels » déposés à l'AMMC, relevés cellule
par cellule (format décrit dans le README du répertoire).

Ce module RANGE, il ne relève rien et n'estime rien :
- une ligne n'existe que si la société a imprimé le chiffre (`statut: publie`) ;
- la variation est recalculée sur les deux cellules imprimées, jamais tirée
  d'un commentaire ; base nulle ou négative → « n.s. » ;
- un indicateur standard non imprimé est dit « non publié », avec la raison
  portée par le relevé ;
- les montants en MDH quand le relevé les a convertis (`valeur_mdh`), sinon
  dans l'unité imprimée, qui s'affiche alors dans le libellé (ENK : DT).

Descriptif, hors Score BVC (R8). Aucun mot d'action, aucune prévision.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from pipeline.fiche_comptes import _date_fr, _lisible_partout, _variation_pct, document_de  # noqa: E402

PERIODE = "T3-2026"
REPERTOIRE = RACINE / "datasets" / "indicateurs_trimestriels"

# (clé de la ligne, cellule de l'année, cellule de comparaison, gabarit du libellé)
_LIGNES = (
    ("ca_trimestre", "chiffre_affaires_trimestre", "chiffre_affaires_trimestre_n1", "{ca} du trimestre"),
    ("ca_9m", "chiffre_affaires_9m", "chiffre_affaires_9m_n1", "{ca} sur 9 mois"),
    # Exercice décalé d'avril à mars (Cartier Saada) : le cumul imprimé court sur 6 mois.
    ("ca_6m", "autre_ca_6m", "autre_ca_6m_n1", "{ca} sur 6 mois (avril à septembre)"),
    ("investissements_9m", "investissements_9m", "autre_investissements_9m_n1", "Investissements sur 9 mois"),
)
_NOMS_VIDES = {
    "chiffre_affaires_trimestre": "chiffre d'affaires du trimestre",
    "chiffre_affaires_9m": "chiffre d'affaires sur 9 mois",
    "endettement_net": "endettement net",
    "investissements_9m": "investissements sur 9 mois",
}


def _libelle_ca(doc: dict) -> str:
    """PNB pour une banque, primes pour un assureur : le libellé imprimé le dit."""
    imp = str(((doc.get("indicateurs") or {}).get("chiffre_affaires_9m") or {}).get("libelle_imprime") or "").lower()
    arch = doc.get("archetype")
    if arch == "bank" or "produit net bancaire" in imp or imp.startswith("pnb"):
        return "Produit net bancaire"
    if arch == "insurance" and "prime" in imp:
        return "Primes émises"
    return "Chiffre d'affaires"


def _publiee(c) -> bool:
    return isinstance(c, dict) and c.get("statut") == "publie" and c.get("valeur") is not None


# Changement d'ÉCHELLE seulement (unités → millions), jamais de devise :
# un montant en dinars reste en dinars (ENK).
_ECHELLES = {"DT": ("M DT", 1e-6)}


def _montant(c: dict) -> tuple[float | None, str | None]:
    """(valeur, unité) : en MDH si le relevé l'a converti, sinon telle qu'imprimée
    (ramenée en millions pour une unité monétaire imprimée à l'unité)."""
    if c.get("valeur_mdh") is not None:
        return c["valeur_mdh"], "MDH"
    v, u = c.get("valeur"), c.get("unite")
    if u in _ECHELLES and v is not None:
        nu, f = _ECHELLES[u]
        return round(v * f, 3), nu
    return v, u


def _avec_unite(libelle: str, unite: str | None) -> str:
    return libelle if unite in (None, "MDH") else f"{libelle} ({unite})"


def bloc_trimestre(doc: dict | None, periode: str = PERIODE) -> dict | None:
    """Le bloc d'un titre, ou None sans relevé (le pli n'est alors pas montré)."""
    if not doc:
        return None
    ind = doc.get("indicateurs") or {}
    docs = doc.get("documents") or {}
    ordre = list(docs)
    sources = [{"document": d.get("fichier") or document_de(d.get("url")), "url": d.get("url"),
                "pages": None, "titre": d.get("titre"), "depose_le": d.get("date_depot")}
               for d in docs.values()]

    def _src(c: dict) -> int:
        return ordre.index(c["document"]) if c.get("document") in ordre else 0

    def _pages(c: dict):
        i = _src(c)
        if c.get("page") is not None and i < len(sources):
            sources[i].setdefault("_pages", set()).add(c["page"])

    ca = _libelle_ca(doc)
    lignes, notes, soldes = [], [], []
    for cle, k_an, k_n1, gabarit in _LIGNES:
        c, c1 = ind.get(k_an), ind.get(k_n1)
        if not _publiee(c):
            continue
        v, u = _montant(c)
        v1 = u1 = None
        if _publiee(c1):
            v1, u1 = _montant(c1)
        if u1 != u:                       # jamais deux unités dans une même ligne
            v1 = None
        var, motif = _variation_pct(v1, v)
        if v1 is None:
            motif = ((c1 or {}).get("raison") if isinstance(c1, dict) and c1.get("statut") == "vide"
                     else None) or "comparatif 2025 non imprimé par la société"
        lignes.append({"cle": cle, "libelle": _avec_unite(gabarit.format(ca=ca), u), "unite": u,
                       "n1": v1, "n": v, "variation_pct": var, "variation_motif": motif,
                       "periode": c.get("periode"), "source": _src(c)})
        _pages(c)
        if _publiee(c1):
            _pages(c1)
        for x in (c, c1):
            if _publiee(x) and x.get("note"):
                notes.append({"libelle": x.get("libelle_imprime") or cle, "texte": x["note"]})

    en = ind.get("endettement_net")
    if _publiee(en):
        v, u = _montant(en)
        au = str(en.get("periode") or "").replace("au ", "").strip()
        lib = "Endettement net" + (f" au {_date_fr(au)}" if au[:4].isdigit() else "")
        # Un solde à une date, pas un flux de période : hors du tableau
        # « 2025 / 2026 », sans variation.
        soldes.append({"cle": "endettement_net", "libelle": lib, "unite": u, "valeur": v,
                       "periode": en.get("periode"), "source": _src(en)})
        _pages(en)
        if en.get("note"):
            notes.append({"libelle": en.get("libelle_imprime") or "Endettement net", "texte": en["note"]})

    # Banque, assureur, société de financement : endettement net et
    # investissements sont SANS OBJET (README, règle 5) — ce n'est pas un
    # silence de la société, on ne l'affiche pas comme tel.
    financier = doc.get("archetype") in ("bank", "insurance")

    def _sans_objet(k: str, raison) -> bool:
        r = str(raison or "").lower()
        return r.startswith("sans objet") or (financier and k in ("endettement_net", "investissements_9m"))

    non_publies = [{"libelle": nom, "raison": (ind.get(k) or {}).get("raison")}
                   for k, nom in _NOMS_VIDES.items()
                   if isinstance(ind.get(k), dict) and ind[k].get("statut") == "vide"
                   and not _sans_objet(k, ind[k].get("raison"))]

    for s in sources:
        p = sorted(s.pop("_pages", set()))
        s["pages"] = p or None

    # « Non audités » est dit dans le pied de la carte, pour TOUS les titres :
    # le compter en réserve allumerait l'alerte partout et elle n'alerterait plus.
    reserves = []
    reserves += [{"libelle": "Écart relevé", "texte": n["texte"]} for n in notes if "écart" in n["texte"].lower()]
    reserves += [{"libelle": "Écart relevé", "texte": str(t)} for t in (doc.get("reserves") or [])
                 if "écart" in str(t).lower()]
    precisions = [{"libelle": "Note du relevé", "texte": str(t)} for t in (doc.get("reserves") or [])
                  if "écart" not in str(t).lower()]
    if doc.get("note_exercice"):
        precisions.insert(0, {"libelle": "Exercice", "texte": str(doc["note_exercice"])})
    precisions += [{"libelle": n["libelle"], "texte": n["texte"]} for n in notes if "écart" not in n["texte"].lower()]
    if doc.get("perimetre"):
        precisions.insert(0, {"libelle": "Périmètre", "texte": str(doc["perimetre"])})

    tri = doc.get("trimestre") or {}
    return {"etat": "releve" if (lignes or soldes) else "vide",
            "motif": None if (lignes or soldes) else "le communiqué n'imprime aucun des indicateurs standard",
            "periode": periode.replace("-", " "), "fin_periode": tri.get("fin"),
            "colonnes": ["2025", "2026"],
            "lignes": lignes, "soldes": soldes, "non_publies": non_publies, "reserves": reserves,
            "precisions": precisions, "sources": sources,
            "releve": f"datasets/indicateurs_trimestriels/{periode}/{doc.get('ticker')}.json"}


def charger(periode: str = PERIODE, repertoire: Path | None = None) -> dict:
    rep = Path(repertoire or REPERTOIRE) / periode
    out = {}
    for f in sorted(rep.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        out[d.get("ticker") or f.stem] = d
    return out


def annexer_trimestre(tickers: list, periode: str = PERIODE, repertoire: Path | None = None) -> dict:
    """Pose `trimestre` sur chaque titre relevé (aucun champ pour les autres).
    Tout ou rien : tout est calculé avant d'être posé."""
    jeux = charger(periode, repertoire)
    calcul = {x["symbol"]: _lisible_partout(bloc_trimestre(jeux.get(x["symbol"]), periode))
              for x in tickers}
    for x in tickers:
        if calcul[x["symbol"]] is not None:
            x["trimestre"] = calcul[x["symbol"]]
        else:
            x.pop("trimestre", None)
    return calcul


if __name__ == "__main__":                                   # pragma: no cover
    data = json.loads((RACINE / "data.json").read_text(encoding="utf-8"))
    c = annexer_trimestre(data["tickers"])
    print(sum(1 for v in c.values() if v and v["etat"] == "releve"), "/", len(c), "titres relevés")
    for t in sys.argv[1:]:
        print(json.dumps(c.get(t), ensure_ascii=False, indent=1))
