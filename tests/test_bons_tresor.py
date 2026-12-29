"""Bons du Trésor lus dans les communiqués du ministère (28/12/2026) — aucune requête.

Les extraits sont ceux que pdfplumber rend des communiqués de 2026, raccourcis.
"""
import json
from datetime import date

from pipeline import bons_tresor as to

J28 = date(2026, 12, 28)

PAGE_MEF = """<div><a class='linkPub' href="http://www.finances.gov.ma/x/communiqué du résultat de l'adjudication 22-12-26.pdf">Résultat de l’adjudication du 22/12/2026</a>
<a href="http://www.finances.gov.ma/x/communiqué du résultat de l'adjudication 22-12-26.pdf">Fichier pdf , 808 KB</a>
<a class='linkPub' href="http://www.finances.gov.ma/x/Communiqué de la séance.pdf">Communiqué de la séance d’adjudication du 22/12/2026</a>
<a class='linkPub' href="http://www.finances.gov.ma/x/pension.pdf">Résultat du Placement des excédents de Trésorerie du 28/12/2026</a>
<a class='linkPub' href="http://ailleurs.example/faux.pdf">Résultat de l’adjudication du 23/12/2026</a>
<a class='linkPub' href="http://www.finances.gov.ma/x/16-12-26.pdf">Résultat de l’adjudication du 16/12/2026</a></div>"""


def test_page_du_ministere_seuls_les_resultats_d_adjudication():
    r = to.resultats_mef(PAGE_MEF)
    assert [d for d, _ in r] == ["2026-12-22", "2026-12-16"]
    assert all(u.startswith("https://www.finances.gov.ma/") for _, u in r)


def _communique(jour, lignes, resultats, total="30,0"):
    """Les trois tableaux tels que pdfplumber les rend, et le texte daté."""
    return ([[["Caractéristiques des lignes"], ["Date Date\nCode ISIN Maturité Taux"]] + [[x] for x in lignes] + [["Total"]],
             [["Caractéristiques de l’offre", None]],
             [["Résultats", None], ["Montant Taux Dernier Ecart/ dernier TMP", None]] + [[x, None] for x in resultats]
             + [["", total]]], f"RESULTAT\nDate de l’adjudication : {jour}\nDate de règlement : 28/12/2026")


L52 = "52\nMA0002019828 2,30% 23/11/2026 22/11/2027\nsemaines"
L2A = "MA0002019703 2 ans 2,55% 26/10/2026 19/03/2029"
L5A = "MA0002019687 5 ans 2,90% 19/10/2026 11/10/2032"
L13 = "13\n28/12/2026 29/03/2027\nsemaines"


def test_adjudication_seules_les_lignes_retenues():
    t, x = _communique("22/12/2026", [L13, L52, L2A], ["- - - - -", "30,0 100,02% 2,291% 2,361% -7,0", "- - - - -"])
    assert to.lire_adjudication(t, x, "2026-12-22") == {
        "retenues": {"52 semaines": {"taux": 2.291, "ecart_pts": -0.07}}, "illisibles": []}


def test_adjudication_montant_a_espace_et_date_sans_deux_points():
    t, x = _communique("10/11/2026", [L52, L5A], ["2 240,0 99,21% 2,427% 2,414% +1,3", "4 830,0 97,93% 3,119% 3,027% +9,2"])
    r = to.lire_adjudication(t, x.replace(" : 10/11", " 10/11"), "2026-11-10")
    assert r["retenues"]["5 ans"] == {"taux": 3.119, "ecart_pts": 0.092}


def test_adjudication_a_plusieurs_taux_dite_illisible_sans_perdre_les_autres():
    """03/11/2026 : cinq taux retenus à 13 semaines. Aucun n'est « le » taux."""
    t, x = _communique("03/11/2026", [L13, L52],
                       ["100,0 2,160% -1,0\n600,0 2,170% 0,0\n200,0 - 2,200% 2,170% +3,0", "1 550,0 99,23% 2,414% 2,363% +5,1"])
    r = to.lire_adjudication(t, x, "2026-11-03")
    assert r["illisibles"] == ["13 semaines"] and r["retenues"]["52 semaines"]["taux"] == 2.414


def test_adjudication_un_ecart_qui_ne_tombe_pas_juste_est_refuse():
    t, x = _communique("22/12/2026", [L52], ["30,0 100,02% 2,291% 2,361% +7,0"])
    assert to.lire_adjudication(t, x, "2026-12-22") == {"retenues": {}, "illisibles": ["52 semaines"]}


def test_adjudication_mal_datee_ou_de_forme_inconnue():
    t, x = _communique("22/12/2026", [L52], ["30,0 100,02% 2,291% 2,361% -7,0"])
    assert to.lire_adjudication(t, x, "2026-12-16") is None
    assert to.lire_adjudication(t, "sans date", "2026-12-22") is None
    assert to.lire_adjudication([], x, "2026-12-22") is None


# ── Les lignes publiées ────────────────────────────────────────────────────

def _lire(page, refuse=()):
    def lire(url, params=None, delai=20, brut=False):
        assert brut
        if url == to.URL_MEF:
            return page.encode()
        if any(x in url for x in refuse):
            raise TimeoutError("trop lent")
        return url.encode()
    return lire


PAGE_DEUX = PAGE_MEF.replace("16/12/2026", "24/12/2026").replace("22/12/2026", "23/12/2026")


def _par_ech(lignes):
    return {x["echeance"]: x for x in lignes}


def test_rien_de_neuf_rien_a_ouvrir(monkeypatch):
    monkeypatch.setattr(to, "_tables_pdf", lambda b: 1 / 0)
    r = to.relever_bons(_lire(PAGE_MEF), J28, to.depart())
    assert [(x["echeance"], x["valeur"], x["date"]) for x in r] == [
        ("52 semaines", 2.291, "2026-12-22"), ("2 ans", 2.648, "2026-12-01"), ("5 ans", 3.119, "2026-11-10")]


def test_reprend_ou_il_en_etait_et_garde_ce_qu_il_a_lu(monkeypatch, capsys):
    """Deux communiqués à lire, le second ne répond pas : le premier est gardé."""
    monkeypatch.setattr(to, "_tables_pdf",
                        lambda b: _communique("23/12/2026", [L52], ["30,0 100,02% 2,281% 2,291% -1,0"]))
    r = _par_ech(to.relever_bons(_lire(PAGE_DEUX, refuse=["16-12-26"]), J28, to.depart()))
    x = r["52 semaines"]
    assert (x["valeur"], x["date"], x["variation_pts"], x["lu_jusqu_au"]) == (2.281, "2026-12-23", -0.01, "2026-12-23")
    assert r["5 ans"]["date"] == "2026-11-10" and "trop lent" in capsys.readouterr().err


def test_communique_illisible_se_dit_puis_s_efface(monkeypatch):
    monkeypatch.setattr(to, "_tables_pdf", lambda b: ([], ""))
    r = to.relever_bons(_lire(PAGE_MEF.replace("22/12/2026", "23/12/2026")), J28, to.depart())
    assert all(x["a_relever"] and x["detail"].endswith("⚠ résultat du 23/12/2026 à lire chez le ministère") for x in r)
    monkeypatch.setattr(to, "_tables_pdf",
                        lambda b: _communique("24/12/2026", [L52], ["30,0 100,02% 2,281% 2,291% -1,0"]))
    r = _par_ech(to.relever_bons(_lire(PAGE_DEUX), J28, r))
    assert "a_relever" not in r["52 semaines"] and r["5 ans"]["a_relever"]


def test_page_vide_n_est_pas_une_lecture():
    import pytest
    with pytest.raises(RuntimeError):
        to.relever_bons(_lire("<html></html>"), J28, to.depart())


def test_un_taux_de_plus_de_six_mois_disparait():
    r = to.relever_bons(_lire(PAGE_MEF), date(2027, 5, 20), to.depart())
    assert [x["echeance"] for x in r] == ["52 semaines", "2 ans"]


def test_point_de_depart_source_et_date():
    d = json.loads(to.DEPART.read_text(encoding="utf-8"))
    for x in d["dernieres"]:
        assert x["echeance"] in to.ECHEANCES and x["date"] <= d["lues_jusqu_au"]
        assert x["lien"].startswith("https://www.finances.gov.ma/")
