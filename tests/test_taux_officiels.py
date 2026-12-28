"""Taux de la page « Marchés mondiaux » (28/12/2026) — sans réseau.

Les extraits sont ceux que les sources ont servis le 28/12/2026 à un essai
lancé sur GitHub Actions, raccourcis. Ce qui est vérifié : la valeur ET sa
date, l'absence de date, la source muette, la lecture une fois par jour, le
registre de Bank Al-Maghrib qui ne vieillit pas en silence, l'affichage en
points et non en « variation ».
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from pipeline import etat_service as es  # noqa: E402
from pipeline import marches_mondiaux as mm  # noqa: E402
from pipeline import taux_officiels as to  # noqa: E402

LE_28 = datetime(2026, 12, 28, 22, 0, tzinfo=timezone.utc)
AUJ = "2026-12-28"
REG = to.lire_registre()


def panne(*_):
    raise RuntimeError("HTTP 503")


# ── Chaque source ──────────────────────────────────────────────────────────

BCE = """KEY,FREQ,TIME_PERIOD,OBS_VALUE
FM.B.U2.EUR.4F.KR.DFR.LEV,B,2026-06-17,2.25
FM.B.U2.EUR.4F.KR.DFR.LEV,B,2026-09-16,2.5
FM.B.U2.EUR.4F.KR.DFR.LEV,B,2026-12-23,2.75
"""


def test_bce_le_dernier_changement_et_sa_date():
    assert to.lire_bce(BCE, AUJ) == {"valeur": 2.75, "depuis": "2026-12-23", "ecart_pts": 0.25}


def test_bce_un_changement_a_venir_n_est_pas_en_vigueur():
    assert to.lire_bce(BCE, "2026-12-20")["valeur"] == 2.5


def test_bce_sans_date_ou_illisible():
    assert to.lire_bce("KEY,OBS_VALUE\nX,2.75\n", AUJ) is None
    assert to.lire_bce("<html>Service indisponible</html>", AUJ) is None
    assert to.lire_bce("", AUJ) is None


def _table_fed(annee, lignes):
    return (f"<h4>{annee}</h4><table><thead><tr><th>Date</th><th>Increase</th><th>Decrease</th>"
            "<th>Level (%)</th></tr></thead><tbody>"
            + "".join(f'<tr><td class="bold stub">{d}</td><td>{a}</td><td>{b}</td><td>{n}</td></tr>'
                      for d, a, b, n in lignes) + "</tbody></table>")


FED = ("<h4>FOMC's target federal funds rate or range, change (basis points) and level</h4>"
       + _table_fed(2026, [("December 10", 25, 0, "4.00-4.25"), ("September 17", 25, 0, "3.75-4.00")])
       + _table_fed(2025, [("December 11", 0, 25, "3.50-3.75"), ("October 30", 0, 25, "3.75-4.00")]))


def test_fed_la_fourchette_et_sa_date():
    assert to.lire_fed(FED, AUJ) == {"valeur": 4.25, "valeur_min": 4.0, "depuis": "2026-12-10",
                                     "ecart_pts": 0.25}


def test_fed_compare_au_dernier_niveau_meme_d_une_autre_annee():
    seule = _table_fed(2026, [("September 17", 25, 0, "3.75-4.00")]) + _table_fed(
        2025, [("December 11", 0, 25, "3.50-3.75")])
    assert to.lire_fed(seule, AUJ)["ecart_pts"] == 0.25


def test_fed_sans_annee_pas_de_date_donc_pas_de_taux():
    assert to.lire_fed(FED.replace("<h4>2026</h4>", "").replace("<h4>2025</h4>", ""), AUJ) is None
    assert to.lire_fed("<html>maintenance</html>", AUJ) is None


def _ust(*jours):
    return "<feed>" + "".join(
        f'<entry><content><m:properties><d:NEW_DATE m:type="Edm.DateTime">{d}T00:00:00</d:NEW_DATE>'
        + (f'<d:BC_10YEAR m:type="Edm.Double">{v}</d:BC_10YEAR>' if v is not None else "")
        + "</m:properties></content></entry>" for d, v in jours) + "</feed>"


def test_dix_ans_americain_un_jour_sans_valeur_est_omis():
    assert to.lire_ust(_ust(("2026-12-24", "5.04"), ("2026-12-25", None), ("2026-12-28", "5.04")), AUJ) == [
        ("2026-12-24", 5.04), ("2026-12-28", 5.04)]
    assert to.lire_ust("", AUJ) == []


def test_dix_ans_americain_au_premier_du_mois_lit_aussi_le_mois_d_avant(monkeypatch):
    servis = {"202701": _ust(("2027-01-04", "5.10")), "202612": _ust(("2026-12-30", "5.00"), ("2026-12-31", "5.02"))}
    monkeypatch.setattr(to, "_lire", lambda url, *a: servis[url[-6:]].encode())
    l = to._ust("2027-01-04", {}, {})[0]
    assert (l["valeur"], l["date_valeur"], l["ecart_pts"], l["ecart_depuis"]) == (5.1, "2027-01-04", 0.08, "2026-12-31")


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


# ── La source muette, la lecture quotidienne ───────────────────────────────

def _ligne(cle, valeur, lu):
    return {"cle": cle, "type": "taux", "genre": "directeur", "nom": cle, "valeur": valeur, "depuis": "2026-12-10",
            "ecart_pts": 0.25, "source": "s", "lien": "https://exemple.org", "lu_le": lu}


def _sources(appels=None, **autres):
    def bonne(cle):
        def f(auj, *_):
            if appels is not None:
                appels.append(cle)
            return [] if cle == "mef" else [_ligne(cle, 4.25, auj)]
        return f
    return {k: autres.get(k) or bonne(k) for k in ("mef", "fed", "bce", "ust10")}


def _ancien(groupes, suivi):
    return {"groupes": groupes, "sources_taux": suivi}


def test_une_fois_par_jour_puis_le_lendemain():
    appels = []
    g, s = to.relever({}, LE_28, _sources(appels), REG)
    assert sorted(appels) == ["bce", "fed", "mef", "ust10"]
    to.relever(_ancien(g, s), LE_28 + timedelta(hours=1), _sources(appels), REG)
    assert len(appels) == 4, "relu deux fois le même jour"
    to.relever(_ancien(g, s), LE_28 + timedelta(hours=9), _sources(appels), REG)
    assert len(appels) == 8


def test_source_muette_garde_la_derniere_valeur_et_sa_date():
    g, s = to.relever({}, LE_28, _sources(), REG)
    g2, s2 = to.relever(_ancien(g, s), LE_28 + timedelta(days=1), {k: panne for k in s}, REG)
    assert g2[1]["lignes"] == g[1]["lignes"] and g2[1]["lignes"][0]["lu_le"] == AUJ
    assert g2[0]["lignes"] == g[0]["lignes"] and "503" in s2["fed"]["erreur"]


def test_source_muette_redemandee_apres_trois_heures_seulement():
    appels = []

    def compte(*_):
        appels.append(1)
        raise RuntimeError("HTTP 503")
    g, s = to.relever({}, LE_28.replace(hour=9), _sources(fed=compte), REG)
    g, s = to.relever(_ancien(g, s), LE_28.replace(hour=10), _sources(fed=compte), REG)
    assert len(appels) == 1
    to.relever(_ancien(g, s), LE_28.replace(hour=12), _sources(fed=compte), REG)
    assert len(appels) == 2


def test_source_muette_plus_d_une_semaine_la_page_le_dit():
    g, s = to.relever({}, LE_28, _sources(), REG)
    for jours, dit in ((7, False), (8, True)):
        g2, _ = to.relever(_ancien(g, s), LE_28 + timedelta(days=jours), {k: panne for k in s}, REG)
        assert any("Fed : source non relue depuis le 28/12/2026" in a for a in g2[1]["alertes"]) is dit


def test_reponse_vide_n_est_pas_une_lecture():
    _, s = to.relever({}, LE_28, _sources(bce=lambda *_: []), REG)
    assert "lu_le" not in s["bce"] and s["bce"]["erreur"]


def test_ministere_reprend_ou_il_en_etait_et_garde_ce_qu_il_a_lu(monkeypatch):
    """Deux communiqués à lire, le second ne répond pas : le premier est gardé."""
    page = PAGE_MEF.replace("16/12/2026", "24/12/2026").replace("22/12/2026", "23/12/2026").replace("ailleurs.example", "x")
    t, x = _communique("23/12/2026", [L52], ["30,0 100,02% 2,281% 2,291% -1,0"])

    def lire(url, delai=20):
        if url == to.URL_MEF:
            return page.encode()
        if "16-12-26" in url:
            raise TimeoutError("trop lent")
        return b"%PDF"
    monkeypatch.setattr(to, "_lire", lire)
    monkeypatch.setattr(to, "_tables_pdf", lambda b: (t, x))
    g, s = to.relever({}, LE_28, {"mef": to._mef}, REG)
    bon = next(l for l in g[0]["lignes"] if l["cle"] == "bdt_52_semaines")
    assert (bon["valeur"], bon["date_valeur"]) == (2.281, "2026-12-23")
    assert s["mef"]["lu_jusqu_au"] == "2026-12-23" and "lu_le" not in s["mef"] and "trop lent" in s["mef"]["erreur"]


def test_communique_illisible_se_dit_sur_la_page(monkeypatch):
    monkeypatch.setattr(to, "_lire", lambda url, d=20: PAGE_MEF.replace("22/12/2026", "24/12/2026").encode())
    monkeypatch.setattr(to, "_tables_pdf", lambda b: ([], ""))
    g, _ = to.relever({}, LE_28, {"mef": to._mef}, REG)
    assert g[0]["alertes"] == ["Adjudication du 24/12/2026 : résultat non lu, à voir sur le site du ministère."]


def test_un_taux_d_adjudication_de_plus_de_six_mois_disparait():
    g, _ = to.relever({}, LE_28 + timedelta(days=400), {}, REG)
    assert [l["cle"] for l in g[0]["lignes"]] == ["bam"]


# ── Le registre de Bank Al-Maghrib ─────────────────────────────────────────

def test_registre_date_source_et_calendrier():
    td = REG["taux_directeur"]
    for x in td["decisions"]:
        assert x["lien"].startswith("https://www.bkam.ma/") and 0 < x["taux"] < 10
        assert x["depuis"] <= x["reunion"] or x["decision"] != "maintien"
        assert x["citation"] and x["reunion"] in td["reunions_connues"]
    for x in REG["bons_du_tresor"]["dernieres"]:
        assert x["echeance"] in to.ECHEANCES and x["date"] <= REG["bons_du_tresor"]["lues_jusqu_au"]
        assert x["lien"].startswith("https://www.finances.gov.ma/")


REG_TEST = {"taux_directeur": {"decisions": [{"reunion": "2026-12-15", "taux": 2.25, "depuis": "2025-03-20",
                                              "ecart_pts": -0.25, "lien": "https://www.bkam.ma/x.pdf"}],
                               "reunions_connues": ["2026-12-15", "2027-03-23"]}}


@pytest.mark.parametrize("jour, manque", [("2027-03-22", False), ("2027-03-23", False), ("2027-03-24", True)])
def test_registre_en_retard_des_le_lendemain_d_une_reunion(tmp_path, jour, manque):
    g, _ = to.relever({}, datetime.fromisoformat(jour + "T10:00:00+00:00"), {}, REG_TEST)
    assert bool(g[0]["alertes"]) is manque
    if manque:
        assert g[0]["alertes"] == ["Bank Al-Maghrib s'est réunie le 23/03/2027 : sa décision n'est pas encore relevée ici."]
    (tmp_path / "datasets").mkdir()
    (tmp_path / "datasets" / "taux_maroc.json").write_text(json.dumps(REG_TEST))
    t = es.tache_taux_directeur(tmp_path, datetime.fromisoformat(jour).date())
    assert t["en_retard"] is manque and t["statut"] == ("décision du 23/03 à inscrire" if manque else "à jour")


def test_calendrier_epuise_ou_registre_absent_se_voit_dans_l_etat_du_service(tmp_path):
    jour = datetime(2026, 12, 28).date()
    assert es.tache_taux_directeur(tmp_path, jour)["en_retard"]
    (tmp_path / "datasets").mkdir()
    sans = {"taux_directeur": {**REG_TEST["taux_directeur"], "reunions_connues": ["2026-12-15"]}}
    (tmp_path / "datasets" / "taux_maroc.json").write_text(json.dumps(sans))
    assert es.tache_taux_directeur(tmp_path, jour)["statut"] == "dates des prochaines réunions à inscrire"


# ── Le fichier publié ──────────────────────────────────────────────────────

def _scanner(url, corps, entetes):
    return {"data": [{"s": t, "d": [t, 100.0, 1.0, "USD", 1798496217.0, "streaming"]} for t in corps["symbols"]["tickers"]]}


def test_maroc_en_tete_bitcoin_en_dernier_une_vingtaine_de_valeurs(tmp_path):
    f = tmp_path / "m.json"
    mm.mettre_a_jour(f, LE_28, _scanner, _sources())
    d = json.loads(f.read_text(encoding="utf-8"))
    assert [g["titre"] for g in d["groupes"]] == ["Maroc", "Taux internationaux", "Indices actions", "Risque et devises",
                                                  "Matières premières", "Cryptomonnaie"]
    lignes = [l for g in d["groupes"] for l in g["lignes"]]
    assert 18 <= len(lignes) <= 24 and lignes[0]["cle"] == "bam" and lignes[-1]["nom"] == "Bitcoin"
    for l in lignes:
        if l.get("type") == "taux":
            assert "variation_pct" not in l and "ecart_pts" in l
            assert l["source"] and l["lien"].startswith("https://") and (l.get("depuis") or l.get("date_valeur"))


def test_cotations_muettes_les_taux_partent_et_inversement(tmp_path, capsys):
    f = tmp_path / "m.json"
    mm.mettre_a_jour(f, LE_28, _scanner, _sources())
    avant = json.loads(f.read_text(encoding="utf-8"))
    apres = mm.mettre_a_jour(f, LE_28 + timedelta(days=1), panne, _sources())
    assert apres["groupes"][2:] == avant["groupes"][2:] and apres["releve_utc"] == avant["releve_utc"]
    assert apres["groupes"][1]["lignes"][0]["lu_le"] == "2026-12-29" and "503" in capsys.readouterr().err
    apres = mm.mettre_a_jour(f, LE_28 + timedelta(days=2), _scanner, {k: panne for k in _sources()})
    assert apres["releve_utc"].startswith("2026-12-30") and apres["groupes"][1]["lignes"][0]["lu_le"] == "2026-12-29"


def test_tout_muet_et_aucun_fichier_ne_leve_pas(tmp_path):
    d = mm.mettre_a_jour(tmp_path / "m.json", LE_28, panne, {k: panne for k in _sources()})
    assert [l["cle"] for l in d["groupes"][0]["lignes"]] == ["bam", "bdt_52_semaines", "bdt_2_ans", "bdt_5_ans"]


def test_hors_du_score():
    for f in ("score_bvc.py", "fiche_comptes.py", "ratios_financiers.py"):
        s = (RACINE / "pipeline" / f).read_text(encoding="utf-8")
        assert "taux_officiels" not in s and "marches_mondiaux" not in s and "taux_maroc" not in s


# ── L'écran ────────────────────────────────────────────────────────────────

SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")


def test_un_taux_s_affiche_sans_couleur_de_hausse_ni_de_baisse():
    bloc = SRC[SRC.index("const LigneTaux="):SRC.index("const MarchesMondiaux=")]
    assert "#00e5a0" not in bloc and "#ff4f5a" not in bloc and "variation_pct" not in bloc
    assert 'l.type==="taux"?<LigneTaux' in SRC and "(g.alertes||[]).map(" in SRC


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_textes_affiches_des_taux():
    html = (RACINE / "index.html").read_text(encoding="utf-8")
    code = html[html.index("const jourFr ="):html.index("const MarchesMondiaux =")]
    fin = html.index("const jm = iso")
    nfr = html[html.rindex("const nfr =", 0, fin):fin]
    g, _ = to.relever({}, LE_28, {
        "fed": lambda *_: [{**to.lire_fed(FED, AUJ), "cle": "fed", "genre": "directeur", "nom": "Fed", "lien": "https://f", "lu_le": AUJ}],
        "ust10": lambda *_: [{"cle": "ust10", "genre": "marche", "nom": "10 ans", "valeur": 5.04, "date_valeur": AUJ, "ecart_pts": 0.0,
                              "ecart_depuis": "2026-12-24", "lien": "https://u"}]}, REG)
    js = ("const React={Fragment:'f',createElement:(t,p,...c)=>typeof t==='function'?t(p||{}):c.flat(9).filter(x=>x!=null&&x!==false).join(t==='span'||t==='a'?'':'|')};\n"
          + nfr + "\n" + code + "\nfor(const l of " + json.dumps([l for x in g for l in x["lignes"]]) + ")console.log(LigneTaux({l}));")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr[:500]
    vus = r.stdout.splitlines()
    assert vus[0].startswith("Taux directeur|2,25 %|en vigueur depuis le 20/03/2025 (−0,25 point)|maintenu le ")
    assert "|4,00 à 4,25 %|en vigueur depuis le 10/12/2026 (+0,25 point)|vérifié le 28/12/2026|" in r.stdout
    assert "|5,04 %|au 28/12/2026|inchangé depuis le 24/12/2026|" in r.stdout
    assert all("Source ↗" in v for v in vus)
