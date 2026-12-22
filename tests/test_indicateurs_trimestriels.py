"""Garde-fous des indicateurs trimestriels publiés (datasets/indicateurs_trimestriels/<PERIODE>/<TICKER>.json).

Format fixé le 08/12/2026 (lot A) : un fichier par titre, schéma `indicateurs_trimestriels/1`.
Chaque règle est une fonction pure (`erreurs_*`) testée sur les vrais fichiers ET sur un
contrôle négatif : une règle qui ne sait pas échouer ne contrôle rien.
"""
import copy
import json
import re
from pathlib import Path

import pytest

from bvc_config import TICKERS_ALL, VALEURS_RADIEES

RACINE = Path(__file__).resolve().parent.parent / "datasets" / "indicateurs_trimestriels"
FICHIERS = sorted(f for f in RACINE.glob("*/*.json") if f.parent.name != "tirages")

ARCHETYPES = {"standard_nonfin", "bank", "insurance", "real_estate"}
PERIMETRES = {"consolidé", "social", "non précisé"}
CLES_STANDARD = {"chiffre_affaires_trimestre": "T3-2026", "chiffre_affaires_trimestre_n1": "T3-2025",
                 "chiffre_affaires_9m": "9M-2026", "chiffre_affaires_9m_n1": "9M-2025",
                 "endettement_net": None, "investissements_9m": "9M-2026"}
# facteur vers MDH ; toute autre unité est non monétaire (valeur_mdh doit alors être null)
FACTEURS = {"MDH": 1.0, "MMAD": 1.0, "M MAD": 1.0, "MDh": 1.0, "millions de dirhams": 1.0,
            "KMAD": 0.001, "milliers de dirhams": 0.001,
            "Md MAD": 1000.0, "Mds MAD": 1000.0, "Mrds de DH": 1000.0, "MMDH": 1000.0, "milliards de dirhams": 1000.0,
            "DH": 1e-6}
PERIODE_RE = re.compile(r"^(T3-2026|T3-2025|9M-2026|9M-2025|6M-2026|6M-2025|au \d{4}-\d{2}-\d{2})$")
COMPARATIFS = {"chiffre_affaires_trimestre": "chiffre_affaires_trimestre_n1",
               "chiffre_affaires_9m": "chiffre_affaires_9m_n1"}


def _decimales(x) -> int:
    s = repr(float(x))
    return len(s.split(".")[1].rstrip("0")) if "." in s and s.split(".")[1].rstrip("0") else 0


def _demi_pas(x) -> float:
    return 0.5 * 10 ** (-_decimales(x))


def variation_compatible(cur, prev, pct) -> bool:
    """Le % imprimé est-il atteignable à partir de valeurs arrondies à leur dernière décimale imprimée ?"""
    hc, hp = _demi_pas(cur), _demi_pas(prev)
    bas = (cur - hc) / (prev + hp) - 1 if prev + hp else None
    haut = (cur + hc) / (prev - hp) - 1 if prev - hp else None
    if bas is None or haut is None or prev <= 0 or prev - hp <= 0:
        return False
    marge = _demi_pas(pct) + 0.01
    return bas * 100 - marge <= pct <= haut * 100 + marge


def _chiffres(s: str) -> str:
    return re.sub(r"\D", "", s or "")


def erreurs_cellule(cle, c, documents) -> list[str]:
    e = []
    p = f"{cle}"
    for k in ("libelle_imprime", "periode", "statut"):
        if not c.get(k):
            e.append(f"{p}: champ {k} manquant")
    if c.get("periode") and not PERIODE_RE.match(c["periode"]):
        e.append(f"{p}: période {c['periode']!r} hors format")
    attendue = CLES_STANDARD.get(cle)
    if attendue and c.get("periode") != attendue:
        e.append(f"{p}: la clé impose {attendue}, la cellule porte {c.get('periode')}")
    if cle == "endettement_net" and not str(c.get("periode", "")).startswith("au "):
        e.append(f"{p}: l'endettement net porte sa date d'arrêté (« au AAAA-MM-JJ »)")
    if cle not in CLES_STANDARD and not cle.startswith("autre_"):
        e.append(f"{p}: clé hors standard et sans préfixe autre_")
    if c.get("statut") == "vide":
        if c.get("valeur") is not None or c.get("valeur_mdh") is not None:
            e.append(f"{p}: cellule vide portant une valeur")
        if not (c.get("raison") or "").strip():
            e.append(f"{p}: cellule vide sans raison")
        return e
    if c.get("statut") != "publie":
        e.append(f"{p}: statut {c.get('statut')!r} inconnu")
        return e
    v = c.get("valeur")
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        e.append(f"{p}: valeur absente ou non numérique")
        return e
    if c.get("document") not in documents:
        e.append(f"{p}: document {c.get('document')!r} absent de `documents`")
    if not isinstance(c.get("page"), int) or c["page"] < 1:
        e.append(f"{p}: page absente")
    if not (c.get("citation") or "").strip():
        e.append(f"{p}: citation absente")
    elif _chiffres(_fmt(v)) not in _chiffres(c["citation"]):
        e.append(f"{p}: la valeur {v} ne figure pas dans la citation")
    if not (c.get("unite") or "").strip():
        e.append(f"{p}: unité imprimée absente")
    else:
        f = FACTEURS.get(c["unite"])
        m = c.get("valeur_mdh")
        if f is None:
            if m is not None:
                e.append(f"{p}: unité non monétaire {c['unite']!r} mais valeur_mdh renseignée")
        elif m is None or abs(m - v * f) > 1e-6 * max(1.0, abs(v * f)):
            e.append(f"{p}: valeur_mdh {m} != {v} x {f} ({c['unite']})")
    return e


def _fmt(v) -> str:
    """Écriture de `v` avec ses décimales significatives (4159.0 -> 41590, 98.9 -> 989, 2247 -> 2247)."""
    return repr(v) if isinstance(v, float) else str(v)


def cellule_de_base(ind, cle):
    """Cellule comparative d'une variation imprimée : `<cle>_n1` ou `<cle>_fy25` (avec ou sans préfixe autre_)."""
    for cand in (cle + "_n1", cle + "_fy25", "autre_" + cle + "_n1", "autre_" + cle + "_fy25"):
        if cand in ind and ind[cand].get("statut") == "publie":
            return ind[cand]
    return None


def erreurs_variations(ind) -> list[str]:
    """Toute variation imprimée a sa base dans une cellule et se recalcule ; un écart doit être dit dans `note`."""
    e = []
    for cle, c in ind.items():
        pct = c.get("variation_imprimee_pct")
        if c.get("statut") != "publie" or pct is None:
            continue
        n1 = cellule_de_base(ind, cle)
        if n1 is None:
            e.append(f"{cle}: variation imprimée {pct} % sans cellule de base ({cle}_n1 ou {cle}_fy25)")
            continue
        if c["unite"] == n1["unite"]:
            a, b = c["valeur"], n1["valeur"]
        else:
            a, b = c["valeur_mdh"], n1["valeur_mdh"]
        if a is None or b is None:
            e.append(f"{cle}: unités non comparables avec la base")
        elif not variation_compatible(a, b, pct) and "écart" not in (c.get("note") or "").lower():
            e.append(f"{cle}: variation imprimée {pct} % incompatible avec {a}/{b}, sans note d'écart")
    return e


def erreurs_soldes_identiques(ind) -> list[str]:
    """Un solde « au … » ne reste pas identique d'une date à l'autre (copie du trimestre précédent ?)."""
    e = []
    groupes = {}
    for cle, c in ind.items():
        if c.get("statut") != "publie" or not str(c.get("periode", "")).startswith("au "):
            continue
        base = re.sub(r"^autre_", "", re.sub(r"_(n1|t2|fy25)$", "", cle))
        groupes.setdefault(base, []).append((cle, c))
    for base, cells in groupes.items():
        for i in range(len(cells)):
            for j in range(i + 1, len(cells)):
                (k1, a), (k2, b) = cells[i], cells[j]
                if a["periode"] != b["periode"] and a["valeur"] == b["valeur"] and a["unite"] == b["unite"] and a["valeur"] != 0:
                    e.append(f"{k1}/{k2}: même solde ({a['valeur']}) à deux dates ({a['periode']} / {b['periode']})")
    return e


def erreurs_cumul(ind) -> list[str]:
    """Cumul 9 mois >= trimestre quand les deux sont positifs (même périmètre, même année)."""
    e = []
    paires = [("chiffre_affaires_9m", "chiffre_affaires_trimestre"), ("chiffre_affaires_9m_n1", "chiffre_affaires_trimestre_n1"),
              ("investissements_9m", "autre_investissements_trimestre"),
              ("autre_investissements_9m_n1", "autre_investissements_trimestre_n1")]
    for c9, c3 in paires:
        a, b = ind.get(c9), ind.get(c3)
        if not a or not b or a.get("statut") != "publie" or b.get("statut") != "publie":
            continue
        x, y = a.get("valeur_mdh", a["valeur"]), b.get("valeur_mdh", b["valeur"])
        if x is not None and y is not None and x > 0 and y > 0 and x + 1e-9 < y:
            e.append(f"{c9}: cumul {x} < trimestre {y}")
    return e


def erreurs_fichier(d, ticker_attendu=None) -> list[str]:
    e = []
    if d.get("schema") != "indicateurs_trimestriels/1":
        e.append("schema incorrect")
    t = d.get("ticker")
    # Un titre radié (LBV, 15/12/2026) garde ses indicateurs publiés avant sa
    # radiation : ce sont des archives, pas un titre fantôme.
    if t not in TICKERS_ALL and t not in VALEURS_RADIEES:
        e.append(f"ticker {t!r} hors bvc_config.TICKERS_ALL et non radié")
    if ticker_attendu and t != ticker_attendu:
        e.append(f"ticker {t!r} != nom de fichier {ticker_attendu!r}")
    if d.get("periode") != "T3-2026":
        e.append("periode attendue T3-2026")
    for k in ("trimestre", "cumul"):
        z = d.get(k) or {}
        if not all(re.match(r"^\d{4}-\d{2}-\d{2}$", str(z.get(x, ""))) for x in ("debut", "fin")):
            e.append(f"{k}: dates ISO debut/fin manquantes")
    if d.get("perimetre") not in PERIMETRES:
        e.append("perimetre hors {consolidé, social, non précisé}")
    if d.get("archetype") not in ARCHETYPES:
        e.append("archetype inconnu")
    docs = d.get("documents") or {}
    if not docs:
        e.append("documents absents")
    for k, doc in docs.items():
        if not re.match(r"^https://", doc.get("url", "")):
            e.append(f"{k}: url")
        if not re.match(r"^[0-9a-f]{64}$", doc.get("sha256", "")):
            e.append(f"{k}: sha256")
        if not doc.get("titre") or not re.match(r"^\d{4}-\d{2}-\d{2}$", doc.get("date_depot", "")):
            e.append(f"{k}: titre ou date_depot")
    ind = d.get("indicateurs") or {}
    if not ind:
        e.append("indicateurs absents")
    for cle, c in ind.items():
        e += erreurs_cellule(cle, c, docs)
    return e + erreurs_variations(ind) + erreurs_soldes_identiques(ind) + erreurs_cumul(ind)


# ------------------------------------------------------------------ fichiers réels
@pytest.mark.skipif(not FICHIERS, reason="aucun fichier d'indicateurs")
@pytest.mark.parametrize("f", FICHIERS, ids=lambda f: f"{f.parent.name}/{f.stem}")
def test_fichier_conforme(f):
    d = json.loads(f.read_text(encoding="utf-8"))
    assert erreurs_fichier(d, f.stem) == []


# ------------------------------------------------------------------ contrôles négatifs
def _doc():
    cell = lambda cle, per, v, unite, cit, **kw: dict(libelle_imprime="Chiffre d'affaires", periode=per, valeur=v, unite=unite,
                                                    valeur_mdh=v * FACTEURS.get(unite, 1) if unite in FACTEURS else None,
                                                    document="d1", page=1, citation=cit, statut="publie",
                                                    variation_imprimee_pct=kw.get("var"), note=kw.get("note"))
    return {"schema": "indicateurs_trimestriels/1", "ticker": "ADI", "periode": "T3-2026",
            "trimestre": {"debut": "2026-07-01", "fin": "2026-09-30"}, "cumul": {"debut": "2026-01-01", "fin": "2026-09-30"},
            "perimetre": "consolidé", "archetype": "real_estate",
            "documents": {"d1": {"url": "https://x/y.pdf", "sha256": "a" * 64, "titre": "t", "date_depot": "2026-11-30"}},
            "indicateurs": {
                "chiffre_affaires_trimestre": cell("a", "T3-2026", 706, "MMAD", "T3-2026 706", var=10.1),
                "chiffre_affaires_trimestre_n1": cell("a", "T3-2025", 641, "MMAD", "T3-2025 641"),
                "chiffre_affaires_9m": cell("a", "9M-2026", 2124, "MMAD", "cumul 2 124"),
                "investissements_9m": cell("a", "9M-2026", 98.9, "M MAD", "98,9")}}


def test_le_document_de_reference_est_conforme():
    assert erreurs_fichier(_doc()) == []


def _casse(mod):
    d = copy.deepcopy(_doc())
    mod(d)
    return erreurs_fichier(d)


def test_negatif_ticker_hors_liste():
    assert _casse(lambda d: d.update(ticker="ZZZ"))


def test_negatif_citation_manquante():
    assert _casse(lambda d: d["indicateurs"]["chiffre_affaires_9m"].update(citation=""))


def test_negatif_page_manquante():
    assert _casse(lambda d: d["indicateurs"]["chiffre_affaires_9m"].update(page=None))


def test_negatif_document_inconnu():
    assert _casse(lambda d: d["indicateurs"]["chiffre_affaires_9m"].update(document="d9"))


def test_negatif_unite_absente():
    assert _casse(lambda d: d["indicateurs"]["chiffre_affaires_9m"].update(unite=""))


def test_negatif_conversion_mdh_fausse():
    assert _casse(lambda d: d["indicateurs"]["chiffre_affaires_9m"].update(unite="KMAD"))


def test_negatif_valeur_absente_de_la_citation():
    assert _casse(lambda d: d["indicateurs"]["chiffre_affaires_9m"].update(citation="cumul 2 142"))


def test_negatif_variation_incoherente_sans_note():
    assert _casse(lambda d: d["indicateurs"]["chiffre_affaires_trimestre"].update(variation_imprimee_pct=25.0))


def test_variation_incoherente_avec_note_d_ecart_acceptee():
    d = copy.deepcopy(_doc())
    d["indicateurs"]["chiffre_affaires_trimestre"].update(variation_imprimee_pct=25.0, note="écart : imprimé 25 %, recalculé 10,1 %")
    assert erreurs_fichier(d) == []


def test_negatif_cumul_inferieur_au_trimestre():
    def m(d):
        d["indicateurs"]["chiffre_affaires_9m"].update(valeur=500, valeur_mdh=500, citation="cumul 500")
    assert _casse(m)


def test_negatif_cellule_vide_sans_raison():
    def m(d):
        d["indicateurs"]["endettement_net"] = {"libelle_imprime": "Endettement net", "periode": "au 2026-09-30",
                                               "statut": "vide", "valeur": None, "valeur_mdh": None}
    assert _casse(m)


def test_cellule_vide_avec_raison_acceptee():
    d = copy.deepcopy(_doc())
    d["indicateurs"]["endettement_net"] = {"libelle_imprime": "Endettement net", "periode": "au 2026-09-30",
                                           "statut": "vide", "valeur": None, "valeur_mdh": None, "raison": "non publié"}
    assert erreurs_fichier(d) == []


def test_negatif_cle_hors_standard():
    def m(d):
        d["indicateurs"]["truc"] = d["indicateurs"]["chiffre_affaires_9m"]
    assert _casse(m)


def test_negatif_periode_incoherente_avec_la_cle():
    assert _casse(lambda d: d["indicateurs"]["chiffre_affaires_9m"].update(periode="T3-2026"))


def test_negatif_unite_non_monetaire_avec_valeur_mdh():
    def m(d):
        c = d["indicateurs"]["investissements_9m"]
        c.update(unite="tonnes")
    assert _casse(m)


def test_negatif_sha256_invalide():
    assert _casse(lambda d: d["documents"]["d1"].update(sha256="zz"))


def test_negatif_perimetre_inconnu():
    assert _casse(lambda d: d.update(perimetre="groupe"))


def test_tolerance_d_arrondi_de_la_variation():
    # 28 682 / 27 277 = +5,15 % : un émetteur qui imprime 5,1 % reste dans l'arrondi des valeurs en MMAD entiers
    assert variation_compatible(28682, 27277, 5.1)
    assert not variation_compatible(28682, 27277, 6.0)


# ------------------------------------------------------------------ leçons revenues deux fois (08/12/2026)
def _cellule(per, v, unite="MDH", **kw):
    return dict(libelle_imprime="x", periode=per, valeur=v, unite=unite, valeur_mdh=v, document="d1", page=1,
                citation=f"{v}", statut="publie", variation_imprimee_pct=kw.get("var"), note=kw.get("note"))


def test_negatif_variation_imprimee_sans_cellule_de_base():
    d = copy.deepcopy(_doc())
    d["indicateurs"]["autre_carnet"] = _cellule("au 2026-09-30", 379, var=7.9)
    assert any("sans cellule de base" in x for x in erreurs_fichier(d))


def test_variation_imprimee_avec_base_fy25_recalculee_et_acceptee():
    d = copy.deepcopy(_doc())
    d["indicateurs"]["autre_carnet"] = _cellule("au 2026-09-30", 379, var=7.9)
    d["indicateurs"]["autre_carnet_fy25"] = _cellule("au 2025-12-31", 351.2)
    assert erreurs_fichier(d) == []


def test_negatif_variation_avec_base_incompatible_recalculee_sans_note():
    d = copy.deepcopy(_doc())
    d["indicateurs"]["autre_depots"] = _cellule("au 2026-09-30", 285084, var=5.0)
    d["indicateurs"]["autre_depots_fy25"] = _cellule("au 2025-12-31", 275323)
    assert any("incompatible" in x for x in erreurs_fichier(d))


def test_negatif_solde_identique_a_deux_dates():
    d = copy.deepcopy(_doc())
    d["indicateurs"]["endettement_net"] = _cellule("au 2026-09-30", 5215)
    d["indicateurs"]["autre_endettement_net_t2"] = _cellule("au 2026-06-30", 5215)
    assert any("même solde" in x for x in erreurs_fichier(d))


def test_soldes_differents_acceptes():
    d = copy.deepcopy(_doc())
    d["indicateurs"]["endettement_net"] = _cellule("au 2026-09-30", 5215)
    d["indicateurs"]["autre_endettement_net_t2"] = _cellule("au 2026-06-30", 5000)
    assert erreurs_soldes_identiques(d["indicateurs"]) == []
