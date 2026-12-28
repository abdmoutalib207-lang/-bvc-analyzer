"""Ratios de rentabilité calculés sur comptes publiés — 30/09/2026.

Attendus calculés à la main depuis les dépôts AMMC ; recoupés avec yuna.ma
(ROE affiché) : CSR 12,5, MNG 26,2, HPS 13,0, GAZ 22,2, ATL 18,8, RIS 16,0,
DSW 12,5, WAF 6,9, ARD 9,8 — identiques au dixième.
"""

import json
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FOND = json.loads((RACINE / "fondamentaux.json").read_text(encoding="utf-8"))


def _r(s, k):
    return FOND[s]["ratios_publies"][k]["valeur"]


def test_roe_2025_sur_comptes_publies():
    # MNG : 3 002 ÷ 11 478,3 = 26,15 % (yuna : 26,2)
    assert _r("MNG", "roe_2025") == 26.2
    # MSA : 1 588,764 ÷ 4 048,149 = 39,25 % — capitaux propres = ensemble
    # consolidé moins minoritaires (4 599 248 − 551 099 KMAD)
    assert _r("MSA", "roe_2025") == 39.2


def test_roe_12_mois_et_marge():
    # GAZ : (750,5 + 370,154 − 368,29) ÷ 3 155,598 = 23,85 %
    assert _r("GAZ", "roe_12m") == 23.8
    # LBV : 370,1705865 ÷ 10 192,528 = 3,63 %
    assert _r("LBV", "marge_nette_s1_2026") == 3.6


def test_une_perte_donne_un_roe_negatif_pas_une_absence():
    assert _r("SNP", "roe_2025") == -38.0


def test_chaque_ratio_porte_sa_date_et_ses_sources():
    for s, f in FOND.items():
        for k, x in ((f or {}).get("ratios_publies") or {}).items():
            if k in ("calcule_le", "non_calcules_2025", "ratios_bilan_2025", "reserve_cac",
                     "solvabilite_globale_absente"):   # un motif d'absence, pas un ratio
                continue
            assert x["date"] and x["formule"] and any(x["sources"].values()), (s, k)


def test_la_reserve_des_commissaires_de_m2m_voyage_avec_ses_ratios():
    """05/10/2026 : M2M n'est publiable qu'avec sa réserve affichée (contrôle
    fiscal en cours, non chiffré — attestation p.28). Ce n'est pas un ratio :
    un texte et sa source, que la fiche montre."""
    r = FOND["M2M"]["ratios_publies"]["reserve_cac"]
    assert "vérification fiscale" in r["texte"] and "p.28" in r["source"]


def test_la_note_fondamentale_ne_lit_que_les_trois_ratios_approuves():
    """Jusqu'au 01/10/2026 la note ne lisait aucun de ces ratios. Abd Moutalib
    a approuvé (R8) qu'elle lise ROIC, dette nette / EBITDA et conversion de
    trésorerie calculés ; le ROE et les autres restent hors de la note tant
    qu'aucune mesure ni accord ne les y fait entrer."""
    import re
    src = (RACINE / "pipeline" / "smart_money" / "fond_score.py").read_text(encoding="utf-8")
    lus = set(re.findall(r'ratio_effectif\(f, sym, "(\w+)"\)', src))
    assert lus == {"roic", "dette_nette_ebitda", "cash_conversion"}
    # 02/10/2026 (lot 1) : le ROE publié entre dans la note des SEULES
    # financières, par `roe_effectif`, et nulle part ailleurs.
    assert src.count('"roe_12m"') == 1 and src.count('"roe_2025"') == 1
    assert "if est_financiere(f):\n        _roe = roe_effectif(f, sym)" in src


# ── Ratios de bilan 2025 — dette nette, EBITDA, ROIC, conversion ─────────
# Attendus recalculés à la main depuis les faits relevés (pages citées dans
# pipeline/faits_financiers.json), pas relus dans la sortie du module.

import sys
sys.path.insert(0, str(RACINE / "pipeline"))
from ratios_financiers import calculer_bilan, dette_publiee, est_financier  # noqa: E402

FAITS = json.loads((RACINE / "pipeline" / "faits_financiers.json").read_text(encoding="utf-8"))


def test_aucune_dette_nette_calculee_par_nous_n_est_publiee():
    """Décision d'Abd Moutalib, 24/12/2026 : seule la dette nette déclarée par la
    société, dans un document officiel, est utilisée. Tous les titres."""
    n = 0
    for s, f in FOND.items():
        rp = (f.get("ratios_publies") or {}) if isinstance(f, dict) else {}
        assert "dette_nette_elargie" not in rp, s
        dn = rp.get("dette_nette")
        if not isinstance(dn, dict):
            assert "roic" not in rp and "dette_nette_ebitda" not in rp, f"{s} : ratio sans dette nette publiée"
            continue
        n += 1
        c = dette_publiee(s, "FY2025")
        assert c and dn["origine"] == "publié par la société" and dn["valeur"] == round(c["valeur_mdh"], 1), s
        assert c["document"] in dn["sources"]["dette_nette"] and f"p. {c['page']}" in dn["sources"]["dette_nette"], s
    assert n >= 30, n


def test_le_fait_endettement_net_dit_le_meme_chiffre_que_le_releve():
    """Deux registres portent le chiffre de la société : ils ne se contredisent pas."""
    for s, e in FAITS.items():
        en = (e.get("faits") or {}).get("endettement_net") if isinstance(e, dict) else None
        c = dette_publiee(s, "FY2025")
        if en and c:
            assert abs(en["valeur"] - c["valeur_mdh"]) <= 1, (s, en["valeur"], c["valeur_mdh"])


def test_cosumar_trois_ratios_a_la_main():
    # dette nette imprimée par Cosumar au 31/12/2025 : 205,8
    assert _r("CSR", "dette_nette") == 205.8
    # 205,8 ÷ EBE publié 1 668,0 = 0,123
    assert _r("CSR", "dette_nette_ebitda") == 0.12
    # 1 551,5 ÷ 704,1 = 220,35 %
    assert _r("CSR", "cash_conversion") == 220.4


def test_hps_ebitda_publie_prioritaire():
    # dette nette publiée 196 ÷ EBITDA publié 286 = 0,685 à fin 2025 ; 205 ÷ (286 + 121,9 − 69,8) = 0,606 à juin 2026
    assert FOND["HPS"]["ratios_publies"]["ebitda"]["origine"] == "publié"
    assert (_r("HPS", "dette_nette_ebitda_31_12_2025"), _r("HPS", "dette_nette_ebitda")) == (0.69, 0.61)


def test_une_perte_ne_fabrique_ni_impot_ni_ratio_absurde():
    rp = FOND["SNP"]["ratios_publies"]
    # Son endettement net publié ne dit pas s'il est consolidé : ni ROIC ni dette / EBITDA.
    assert not {"dette_nette", "roic", "dette_nette_ebitda", "cash_conversion"} & set(rp)
    assert "≤ 0" in rp["non_calcules_2025"]["cash_conversion"]


def test_les_financieres_sont_sans_objet_et_rien_n_est_calcule():
    for s in ("ATW", "BCP", "CIH", "WAF", "EQD", "CASH", "ATL", "AFM"):
        rp = FOND[s]["ratios_publies"]
        assert rp["ratios_bilan_2025"]["sans_objet"] == "sans objet : établissement financier", s
        assert not {"dette_nette", "ebitda", "roic", "cash_conversion"} & set(rp), s


def test_un_doute_declare_empeche_le_calcul():
    # VCNE avait un doute (30/09) sur 523,7 MMAD de titres de placement issus de
    # l'IPO ; levé le 15/10 par la convention du 02/10 (placements comptés sauf
    # exclusion sur pièce, aucune ici). GAZ l'avait été le 01/10. Le blocage
    # lui-même est testé sur un cas construit, juste dessous.
    rp = FOND["VCNE"]["ratios_publies"]
    # Vicenne publie −311 (RFA 2025 p.19) ; −311 ÷ EBITDA publié 264 = −1,18 ; à juin 2026, −211 ÷ 282 = −0,75.
    assert rp["dette_nette"]["valeur"] == -311.0 and rp["dette_nette_ebitda_31_12_2025"]["valeur"] == -1.18
    assert rp["dette_nette_ebitda"]["valeur"] == -0.75
    assert rp["ebitda"]["valeur"] == 264.0 and rp["ebitda"]["origine"] == "publié"


def test_calculer_bilan_sur_un_cas_construit():
    def fait(v):
        return {"valeur": v, "page": 1}
    e = {"document": "D", "url": "U", "faits": {
        "dettes_financieres": fait(100), "tresorerie_actif": fait(40),
        "resultat_exploitation": fait(50), "dotations_amortissements_exploitation": fait(10),
        "resultat_avant_impot": fait(40), "impot_resultat": fait(10),
        "capitaux_propres_consolides": fait(200), "flux_tresorerie_exploitation": fait(30),
        "resultat_net_consolide": fait(30)}, "_controles_ratios_2025": {"base": "consolidé"}}
    # Sans chiffre publié par la société : ni dette nette, ni ratio qui en dépend, même si le bilan est lu.
    r, non = calculer_bilan(e)
    assert set(r) == {"cash_conversion"} and "n'en calcule pas" in non["ebitda"] and "BVC Analyzer n'en calcule pas" in non["dette_nette"]
    pub = {"valeur_mdh": 60, "document": "D", "url": "U", "page": 3, "citation": "Endettement net 60"}
    r, non = calculer_bilan(e, pub)
    assert r["dette_nette"]["valeur"] == 60
    # résultat d'exploitation 50 + amortissements 10 : jamais additionnés (24/12/2026)
    assert "ebitda" not in r and "dette_nette_ebitda" not in r
    assert "roic" not in r and "roic" not in non        # retiré le 24/12/2026
    assert r["cash_conversion"]["valeur"] == 100.0
    assert set(non) == {"ebitda", "dette_nette_ebitda"}
    eb = {"valeur_mdh": 60, "document": "D", "url": "U", "page": 4, "citation": "EBITDA 60"}
    r, non = calculer_bilan(e, pub, eb)
    assert r["ebitda"]["origine"] == "publié" and r["dette_nette_ebitda"]["valeur"] == 1.0 and non == {}
    e["_controles_ratios_2025"]["non_calcules"] = {"ebitda": "doute"}
    r, non = calculer_bilan(e, pub)
    assert "ebitda" not in r and non["ebitda"] == "doute"
    # un doute sur NOTRE addition ne masque pas l'EBITDA imprimé par la société
    r, non = calculer_bilan(e, pub, eb)
    assert r["ebitda"]["valeur"] == 60 and "ebitda" not in non
    assert calculer_bilan({"faits": e["faits"]}) == ({}, {})   # sans contrôles : rien


def test_les_champs_lus_par_la_note_ne_sont_pas_ecrits():
    """R8 : roic, dette_nette_ebitda, cash_conversion de premier niveau restent la saisie."""
    src = (RACINE / "pipeline" / "ratios_financiers.py").read_text(encoding="utf-8")
    for champ in ("roic", "dette_nette_ebitda", "cash_conversion"):
        assert f'fond[sym]["{champ}"]' not in src and f'fiche["{champ}"] =' not in src
    assert est_financier({"secteur": "Banque"}) and not est_financier({"secteur": "Agroalimentaire"})


def test_seuls_les_trois_ratios_approuves_font_bouger_la_note():
    """Retirer ratios_publies ne change la note QUE d'un titre portant un
    ROIC, une dette nette / EBITDA ou une conversion calculés (MSA, tenu à
    l'écart du 01/10 au 15/10/2026, y est revenu après recoupement)."""
    import copy
    sys.path.insert(0, str(RACINE / "pipeline" / "smart_money"))
    from fond_score import compute_fond_score
    sans = copy.deepcopy(FOND)
    for f in sans.values():
        if isinstance(f, dict):
            f.pop("ratios_publies", None)
    for s, f in FOND.items():
        if isinstance(f, dict):
            assert set(f) - {"ratios_publies"}, f"{s} : fiche créée pour des ratios publiés"
            rp = f.get("ratios_publies") or {}
            fin = str(f.get("secteur") or "").startswith(("Banque", "Assurance", "Finance"))
            # « dette_nette » depuis le 02/10 : lue quand elle est négative et
            # qu'aucun ratio dette / EBITDA n'existe (trésorerie nette).
            cles = ("roe_12m", "roe_2025") if fin else ("roic", "dette_nette_ebitda", "cash_conversion", "dette_nette")
            lu = any(
                isinstance(rp.get(k), dict) and isinstance(rp[k].get("valeur"), (int, float))
                for k in cles)
            if not lu:
                assert compute_fond_score(s, FOND) == compute_fond_score(s, sans), s


def test_chaque_fait_2025_est_source_et_chaque_controle_passe():
    n = 0
    for s, e in FAITS.items():
        if s.startswith("_") or "_controles_ratios_2025" not in e:
            continue
        for c in e["_controles_ratios_2025"]["controles"]:
            assert c["ok"], (s, c)
        for k, x in e["faits"].items():
            if x.get("releve_le") != "2026-09-30":
                continue
            n += 1
            assert isinstance(x.get("page"), int) and x.get("unite_au_rapport"), (s, k)
            assert "«" in x.get("note", "") or x.get("composantes"), (s, k)
    assert n >= 200, n


def test_roe_bancaires_sur_bilans_reboucles():
    """Capitaux propres part du groupe des banques, chacun rebouclé par
    l'arithmétique du bilan déposé. BOA 12,0 et BMCI 5,7 = yuna ; ATW,
    CDM, BCP diffèrent de yuna (convention non identifiée, signalée)."""
    # BOA : 3 813,552 ÷ 31 794,360 = 11,99 % ; BMCI : 434,829 ÷ 7 572,464 = 5,74 %
    assert (_r("BOA", "roe_2025"), _r("BMC", "roe_2025")) == (12.0, 5.7)
    # ATW : 10 644,852 ÷ 69 431,269 = 15,33 % ; BCP : 4 503,361 ÷ 36 974,989 = 12,18 %
    assert (_r("ATW", "roe_2025"), _r("BCP", "roe_2025")) == (15.3, 12.2)


# ── Lot « ratios de bilan 2 » (01/10/2026) : titres sans ratio jusque-là ──
# Attendus calculés à la main depuis les états déposés (pages dans
# pipeline/faits_financiers.json), pas relus dans la sortie du module.

def test_oulmes_dette_de_la_societe_seule_ne_sert_a_aucun_ratio():
    rp = FOND["OUL"]["ratios_publies"]
    # Oulmès n'imprime son endettement net que pour la société seule (1 388,8 à fin
    # 2025) ; le bilan retenu est consolidé : ni dette nette, ni dette/EBITDA.
    assert not {"dette_nette", "dette_nette_ebitda"} & set(rp)
    assert {"dette_nette", "dette_nette_ebitda"} & set(rp["non_calcules_2025"])
    # EBITDA consolidé publié 605,5 ; 183,629 ÷ 116,155 = 158,1 %
    assert rp["ebitda"]["valeur"] == 605.5 and rp["cash_conversion"]["valeur"] == 158.1


def test_imiter_base_sociale_dite_et_conversion_absente_avec_son_motif():
    rp = FOND["SMI"]["ratios_publies"]
    # endettement net publié −539,8 (comptes courants d'associés compris) ; ÷ EBE 864,051358 = −0,62
    assert rp["dette_nette"]["valeur"] == -539.8 and rp["dette_nette_ebitda"]["valeur"] == -0.62
    assert "SOCIAL" in rp["dette_nette_ebitda"]["base"]
    # pas de tableau des flux de trésorerie dans des comptes sociaux marocains
    assert "cash_conversion" not in rp and "tableau des flux" in rp["non_calcules_2025"]["cash_conversion"]


def test_un_resultat_net_minuscule_n_est_pas_converti():
    # Lesieur : résultat net de l'ensemble 5 MMAD, arrondi au million → pas de ratio
    rp = FOND["LES"]["ratios_publies"]
    assert "cash_conversion" not in rp and "arrondi" in rp["non_calcules_2025"]["cash_conversion"]


def test_mutandis_la_dette_nette_est_celle_de_la_societe():
    assert _r("MUT", "dette_nette") == 828.0           # imprimée ; notre soustraction donnait 989


def test_lot_2_chaque_fait_porte_page_unite_et_citation_et_les_controles_passent():
    nouveaux = ("ARD", "CTM", "GAZ", "IMI", "LES", "MUT", "OUL", "SMI", "SRM")
    for s in nouveaux:
        e = FAITS[s]
        assert e["_controles_ratios_2025"]["controles"], s
        for c in e["_controles_ratios_2025"]["controles"]:
            assert c["ok"], (s, c)
        for k, x in e["faits"].items():
            if x.get("releve_le") != "2026-10-01":
                continue
            assert isinstance(x.get("page"), int) and x.get("unite_au_rapport"), (s, k)
            assert "«" in x.get("note", "") or x.get("composantes"), (s, k)


def test_gaz_ratios_sur_l_endettement_net_publie():
    # endettement financier net consolidé publié 473,5 ; EBITDA publié 1 576,721 ; 0,300
    assert _r("GAZ", "dette_nette") == 473.5 and _r("GAZ", "dette_nette_ebitda") == 0.3
    # 804,904 ÷ 750,500 = 107,2 %
    assert _r("GAZ", "cash_conversion") == 107.2


def test_aucun_roic_sur_aucun_titre():
    """24/12/2026 : aucune société ne publie de ROIC, et le nôtre se comparait à un coût du
    capital de 10 % identique pour toutes. Ni valeur, ni alerte, ni mention à l'écran."""
    for t, f in FOND.items():
        rp = (f.get("ratios_publies") or {}) if isinstance(f, dict) else {}
        assert "roic" not in rp and "roic" not in (rp.get("non_calcules_2025") or {}), t
    ecran = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    assert "ROIC" not in ecran and "WACC" not in ecran


def test_pas_de_marge_nette_pour_une_financiere():
    from pipeline.ratios_financiers import est_financier
    vus = 0
    for t, f in FOND.items():
        if isinstance(f, dict) and est_financier(f):
            vus += 1
            assert "marge_nette_s1_2026" not in (f.get("ratios_publies") or {}), t
    assert vus >= 15

