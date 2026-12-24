"""Schéma de datasets/etats_financiers/<TICKER>.json (voir le README du dossier).

Règle vérifiée : AUCUNE valeur non nulle sans document + page + citation ;
AUCUN null sans raison ; les valeurs calculées citent leurs composantes.
"""
import json
import re
from pathlib import Path

import pytest

DOSSIER = Path(__file__).resolve().parent.parent / "datasets" / "etats_financiers"
FICHIERS = sorted(DOSSIER.glob("*.json"))
PERIODES = [f"FY{y}" for y in range(2016, 2026)] + [f"H1-{y}" for y in range(2019, 2027)]
CLES = {"chiffre_affaires", "ebe", "ebitda_ajuste", "resultat_exploitation_courant", "dette_nette_publiee", "resultat_exploitation", "resultat_net_ensemble", "resultat_net_part_groupe",
        "interets_minoritaires", "capitaux_propres_part_groupe", "dette_nette", "flux_exploitation",
        "flux_investissement", "nombre_actions", "dividende_par_action_propose",
        # 24/12/2026 : total de l'ensemble quand la part du groupe n'est pas imprimée ; somme interne, jamais publiée
        "capitaux_propres_ensemble", "capitaux_propres_pg_somme"}
CONTROLES = {"concordant", "ecart", "non_verifie", "absent_ms", "ms_indique_non_publie"}


CIBLES = ["chiffre_affaires", "ebe", "resultat_exploitation", "resultat_net_ensemble", "resultat_net_part_groupe",
          "interets_minoritaires", "capitaux_propres_part_groupe", "dette_nette", "flux_exploitation",
          "flux_investissement", "nombre_actions", "dividende_par_action_propose"]
# facteur jeton imprimé / valeur_mdh attendu selon l'unité déclarée
# TND / TND par action : société tunisienne (ENK, lot 12), valeur_mdh = millions de dinars tunisiens, jamais convertie en MAD
FACTEUR = {"KMAD": 1e3, "MMAD": 1.0, "MDH": 1.0, "DH": 1e6, "milliards MAD": 1e-3, "actions": 1.0, "DH par action": 1.0,
           "TND": 1e6, "TND par action": 1.0}


def _nombre(tok):
    """Lecture d'un jeton imprimé : espaces / points / virgules de milliers ou de décimales."""
    core = re.sub(r"[()\s\u00a0\u202f]", "", tok).lstrip("-+")
    m = re.match(r"^\d[\d.,]*", core)
    if not m:
        return None
    core = m.group(0)
    if "." in core and "," in core:
        core = core.replace(".", "").replace(",", ".") if core.rfind(",") > core.rfind(".") else core.replace(",", "")
    elif re.fullmatch(r"[1-9]\d{0,2}([.,]\d{3})+", core):   # « 0.650 » (dividende ENK) est 0,65, pas 650
        core = re.sub(r"[.,]", "", core)
    else:
        core = core.replace(",", ".")
    try:
        return float(core)
    except ValueError:
        return None


def test_nombre_zero_virgule_trois_decimales_est_un_decimal():
    """Leçon revenue deux fois (lot 12 : dividendes ENK « 0.650 » lus 650 par le lecteur ET par le test) :
    un jeton « 0 » + séparateur + trois chiffres est un décimal ; « 1.234 » reste un millier."""
    assert _nombre("0.650") == 0.65 and _nombre("0,880") == 0.88 and _nombre("0.700") == 0.7
    assert _nombre("1.234") == 1234 and _nombre("12.345") == 12345 and _nombre("1 885 762") == 1885762
    assert _nombre("19 500 000,000") == 19500000 and _nombre("56.572.860,00") == 56572860


def _cellules(doc):
    for per, p in doc["periodes"].items():
        for cle, c in p["donnees"].items():
            yield per, cle, c


def _valide_pointeur(doc, c, ou):
    assert c.get("document") in doc["documents"], f"{ou}: document absent du registre"
    assert isinstance(c.get("page"), int) and c["page"] >= 1, f"{ou}: page manquante"
    assert (c.get("citation") or "").strip(), f"{ou}: citation manquante"
    assert c.get("perimetre"), f"{ou}: périmètre manquant"
    assert c.get("statut"), f"{ou}: statut manquant"


def test_le_dossier_contient_les_titres_du_lot():
    assert FICHIERS, "aucun fichier d'états financiers"


def _valide_unite(c, ou):
    u = c.get("unite_source")
    assert u in FACTEUR, f"{ou}: unité « {u} » inconnue"
    tok = c.get("valeur_source")
    if tok is None:
        return
    n = float(re.match(r"[\d,.]+", tok).group(0).replace(",", ".")) if u == "milliards MAD" else _nombre(tok)
    assert n is not None, f"{ou}: jeton illisible {tok!r}"
    attendu = abs(c["valeur_mdh"]) * FACTEUR[u]
    assert abs(n - attendu) <= max(0.0015 * attendu, 1e-6), f"{ou}: unité {u} incohérente ({tok!r} vs {c['valeur_mdh']})"


@pytest.mark.parametrize("chemin", FICHIERS, ids=lambda p: p.stem)
def test_schema(chemin):
    doc = json.loads(chemin.read_text(encoding="utf-8"))
    assert doc["ticker"] == chemin.stem
    # un relevé en devise étrangère le dit : unite « MTND » + devise « TND » (ENK) ; sinon MDH
    assert doc["unite"] == ("MTND" if doc.get("devise") == "TND" else "MDH")
    if doc.get("devise"):
        assert doc["devise"] == "TND" and doc["unite"] == "MTND" and doc.get("_devise_note")
    assert set(doc["periodes"]) == set(PERIODES)
    for fn, d in doc["documents"].items():
        assert re.fullmatch(r"[0-9a-f]{64}", d["sha256"]), f"{fn}: sha256"
        assert d["url"].startswith("https://"), f"{fn}: url"
        assert d["pages"] >= 1
    n_non_nulles = 0
    for per, cle, c in _cellules(doc):
        ou = f"{chemin.stem} {per} {cle}"
        assert cle in CLES, ou
        v = c.get("valeur_mdh")
        if v is None:
            assert (c.get("raison_null") or "").strip(), f"{ou}: null sans raison"
            continue
        n_non_nulles += 1
        assert isinstance(v, (int, float)), ou
        if c.get("composantes"):
            assert c.get("formule"), ou
            for k, comp in c["composantes"].items():
                _valide_pointeur(doc, comp, f"{ou} / {k}")
                _valide_unite(comp, f"{ou} / {k}")
        else:
            _valide_pointeur(doc, c, ou)
            _valide_unite(c, ou)
        cit = c.get("citation") or ""
        if cle == "resultat_exploitation":
            assert not re.match(r"\s*r[ée]sultat (d.exploitation|op[ée]rationnel) courant", cit, re.I), f"{ou}: ligne « courant » dans resultat_exploitation"
        if cle == "resultat_exploitation_courant":
            assert re.match(r"\s*(r[ée]sultat (d.exploitation|op[ée]rationnel) courant|rex\b)", cit, re.I), f"{ou}: courant attendu"
        if cle in ("ebitda_ajuste", "dette_nette_publiee"):
            assert c.get("nature"), f"{ou}: nature de l'indicateur non dite"
        ctl = c.get("controle_ms", {})
        assert ctl.get("resultat") in CONTROLES, f"{ou}: contrôle ms-screener"
        if ctl["resultat"] == "ecart":
            assert c.get("arbitrage") or ctl.get("arbitrage"), f"{ou}: écart non arbitré"
    assert n_non_nulles > 0
    cibles_remplies = sum(1 for _, cle, c in _cellules(doc) if cle in CIBLES and c.get("valeur_mdh") is not None)
    assert doc["couverture"]["remplies"] == cibles_remplies


# ── dette nette : « non isolées » ne s'écrit qu'après lecture de la note des dettes ─────────────
# Troisième récidive (lot 6b : GAZ, TMA, TQA) : une formule disait « dettes de location non isolées »
# alors que la note des dettes de financement les isolait. Une formule qui porte « non isolé(e)s » doit
# citer la note de dettes lue (`note_dettes` : document, page, citation), sinon elle écrit une absence
# qu'elle n'a pas constatée. CMT et CSR (lots 2 et 4) portent encore cette mention sans citation :
# dette connue, déclarée en xfail strict (le test passera au vert, et le xfail devra sauter, quand ces
# titres seront relus).
# TGCC relu le 24/12/2026 : ses rapports semestriels ne contiennent aucune ligne de crédit-bail.
DETTE_A_RELIRE = {"CMT", "CSR"}


def _titres_dette():
    xf = pytest.mark.xfail(strict=True, reason="mention « non isolées » sans note citée (lots 2 et 4), à relire")
    return [pytest.param(c, id=c.stem, marks=xf if c.stem in DETTE_A_RELIRE else ()) for c in FICHIERS]


@pytest.mark.parametrize("chemin", _titres_dette())
def test_non_isole_exige_la_note_des_dettes_citee(chemin):
    doc = json.loads(chemin.read_text(encoding="utf-8"))
    for per, p in doc["periodes"].items():
        c = p["donnees"].get("dette_nette") or {}
        if re.search(r"non isol", c.get("formule") or "", re.I):
            nd = c.get("note_dettes") or {}
            assert nd.get("document") in doc["documents"] and isinstance(nd.get("page"), int) and (nd.get("citation") or "").strip(), \
                f"{chemin.stem} {per} : « non isolé(e)s » sans note de dettes citée (note_dettes)"


# ── trésorerie : l'ouverture de N est la clôture de N-1 (règle du lot 12) ───────────────────────
# Le lot 12 a trouvé un tableau des flux dont les colonnes étaient dans l'ordre inverse de leur en-tête
# (Agma RFA 2020) : ce qui l'a révélé est la chaîne de trésorerie. Les relevés qui portent les deux valeurs
# (`flux_exploitation.tresorerie` = {ouverture, cloture}) doivent la respecter, d'un exercice à l'autre et
# du semestre à l'exercice précédent. Aucun relevé antérieur au lot 12 ne porte ces valeurs : rien à
# déclarer en xfail aujourd'hui ; si un relevé la viole, nommer le titre ici avec la raison, sans corriger le lot.
# Écarts imprimés par l'ÉMETTEUR lui-même, relus sur les deux pièces : (titre, période) → (ouverture, clôture
# précédente), en MDH. Exception au couple exact — toute autre valeur refait échouer le contrôle.
#   FNB S1 2026 : ouverture −59 325 KMAD (= trésorerie du bilan 2025, 1 771 − 61 097 à 1 près), alors que le
#   tableau des flux 2025 imprime une clôture de −59 296 KMAD.
OUVERTURES_ECART_EMETTEUR = {
    ("FNB", "H1-2026"): (-59.325, -59.296),
    # Stokvis : le S1 2022 ouvre sur la trésorerie du bilan de fin 2021 (18 186 − 351 332),
    # le tableau des flux 2021 clôt sur −330 768 (rapport annuel 2021, p.40).
    ("STK", "H1-2022"): (-333.146, -330.768),
}
OUVERTURE_A_RELIRE = {}


def _tresoreries(doc):
    out = {}
    for per, p in doc["periodes"].items():
        fe = p["donnees"].get("flux_exploitation") or {}
        t = fe.get("tresorerie")
        if t and fe.get("valeur_mdh") is not None:
            out[per] = t
    return out


def _demi_pas(cellule):
    """Demi-unité de la dernière décimale IMPRIMÉE quand la pièce arrondit en millions, 0 sinon.

    Aluminium du Maroc imprime ses flux 2024 en millions à une décimale (« - 363,7 ») et ses flux 2025 en
    milliers (« 363 673,54 ») : 0,026 d'écart est l'arrondi de la pièce, pas une colonne décalée."""
    if cellule.get("unite_source") != "MDH":
        return 0.0
    return 0.5 * 10 ** -len(str(cellule["valeur_source"]).partition(",")[2])


@pytest.mark.parametrize("chemin", FICHIERS, ids=lambda p: p.stem)
def test_tresorerie_ouverture_egale_cloture_precedente(chemin):
    if chemin.stem in OUVERTURE_A_RELIRE:
        pytest.xfail(OUVERTURE_A_RELIRE[chemin.stem])
    doc = json.loads(chemin.read_text(encoding="utf-8"))
    ts = _tresoreries(doc)
    for per, t in ts.items():
        for k in ("ouverture", "cloture"):
            assert isinstance(t[k].get("valeur_mdh"), (int, float)), f"{chemin.stem} {per} {k}"
            _valide_pointeur(doc, t[k], f"{chemin.stem} {per} trésorerie {k}")
            _valide_unite(t[k], f"{chemin.stem} {per} trésorerie {k}")
    for per, t in ts.items():
        an = int(per[-4:])
        prev = ts.get(f"FY{an - 1}")
        if prev is None:
            continue
        o, c = t["ouverture"]["valeur_mdh"], prev["cloture"]["valeur_mdh"]
        if OUVERTURES_ECART_EMETTEUR.get((chemin.stem, per)) == (o, c):
            continue
        tolerance = max(0.0025, 1e-5 * abs(c), max(_demi_pas(t["ouverture"]), _demi_pas(prev["cloture"])) * 1.001)
        assert abs(o - c) <= tolerance, f"{chemin.stem} {per} : ouverture {o} ≠ clôture {c} de l'exercice {an - 1}"


# ── dividende par action × nombre d'actions = total versé, quand la citation donne le total ─────────
# Lot 12 : quatre dividendes ENK lus ×1000 (« 0.650 » pris pour 650) auraient été arrêtés par cette
# arithmétique : « Dividendes 65% de capital soit 0.650 Dinars/action 19 500 000,000 » ÷ 30 000 000 actions.
_GROS = re.compile(r"\d{1,3}(?:[ .]\d{3})+(?:,\d+)?")


def _dividendes(doc):
    for per, p in doc["periodes"].items():
        c = p["donnees"].get("dividende_par_action_propose") or {}
        if c.get("valeur_mdh") is None:
            continue
        for k, cc in (c.get("composantes") or {"": c}).items():
            yield per, k, cc


@pytest.mark.parametrize("chemin", FICHIERS, ids=lambda p: p.stem)
def test_dividende_fois_actions_egale_le_total_cite(chemin):
    doc = json.loads(chemin.read_text(encoding="utf-8"))
    actions = {per: p["donnees"]["nombre_actions"]["valeur_mdh"] for per, p in doc["periodes"].items()
               if (p["donnees"].get("nombre_actions") or {}).get("valeur_mdh")}
    uniques = set(actions.values())
    for per, k, c in _dividendes(doc):
        n = actions.get(per) or (next(iter(uniques)) if len(uniques) == 1 else None)
        totaux = [x for x in (_nombre(t) for t in _GROS.findall(c.get("citation") or "")) if x and x >= 100_000 and x != n]
        if not totaux or not n:
            continue
        attendu = c["valeur_mdh"] * n
        # un total, ou la somme de plusieurs (ordinaire + exceptionnel cités séparément, NEJ 2022)
        assert any(abs(t - attendu) <= 0.005 * t for t in totaux + [sum(totaux)]), \
            f"{chemin.stem} {per} {k} : dividende {c['valeur_mdh']} × {n} actions = {attendu:,.0f}, la citation cite {totaux}"


# ── un motif « ne boucle pas » doit citer ses composantes ───────────────────────────────────────────
BOUCLAGE = {"exploitation", "investissement", "financement", "change", "ouverture", "cloture"}


@pytest.mark.parametrize("chemin", FICHIERS, ids=lambda p: p.stem)
def test_un_motif_ne_boucle_pas_cite_ses_composantes(chemin):
    """Lot 12 : « le tableau ne boucle pas » avait été écrit sans l'incidence des taux de change ; le motif était faux
    pour quatre périodes. Un vide qui invoque le bouclage porte donc `bouclage` : exploitation, investissement,
    financement, change, ouverture, clôture (valeurs lues)."""
    doc = json.loads(chemin.read_text(encoding="utf-8"))
    for per, cle, c in _cellules(doc):
        if c.get("valeur_mdh") is None and re.search(r"boucl", c.get("raison_null") or "", re.I):
            assert BOUCLAGE <= set(c.get("bouclage") or {}), f"{chemin.stem} {per} {cle} : motif de bouclage sans ses composantes"


# ── la trésorerie jointe au flux vient du MÊME tableau (document et page) ─────────────────────────────
def test_tresorerie_meme_document_et_page_que_le_flux():
    n = 0
    for chemin in FICHIERS:
        doc = json.loads(chemin.read_text(encoding="utf-8"))
        for per, p in doc["periodes"].items():
            fe = p["donnees"].get("flux_exploitation") or {}
            for k, t in (fe.get("tresorerie") or {}).items():
                n += 1
                assert (t.get("document"), t.get("page")) == (fe.get("document"), fe.get("page")), \
                    f"{chemin.stem} {per} trésorerie {k} : {t.get('document')} p.{t.get('page')} ≠ flux {fe.get('document')} p.{fe.get('page')}"
    assert n >= 40


def test_nombre_de_paires_de_tresorerie_controlees():
    """Montre ce que le contrôle ouverture(N) = clôture(N-1) vérifie réellement (un contrôle qui ne contrôle rien ne se voit pas)."""
    paires = {}
    for chemin in FICHIERS:
        ts = _tresoreries(json.loads(chemin.read_text(encoding="utf-8")))
        paires[chemin.stem] = sum(1 for per in ts if f"FY{int(per[-4:]) - 1}" in ts)
    total = sum(paires.values())
    print("paires de trésorerie contrôlées :", {k: v for k, v in paires.items() if v}, "total", total)
    assert total >= 30
