"""Fiche d'un titre en trois étages, une date par chiffre (19/11/2026).

Demande d'Abd Moutalib : « faire le nettoyage du bruit sur l'interface, la
lecture doit être simple facile ». Depuis le 25/12/2026, une seule présentation
pour les 83 titres : l'essentiel (fiche_essentiel.js), la rentabilité, puis le
détail. Ce fichier garde l'ordre des blocs, une date par chiffre, le détail
replié sur téléphone, les réserves hors des plis, et aucun mot d'action. Le
rendu réel est contrôlé par tools/qa_navigateur.js.
"""
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
JS = (RACINE / "fiche_essentiel.js").read_text(encoding="utf-8")


def _entre(debut: str, fin: str) -> str:
    """Texte de `debut` à `fin` ; vide si l'un manque (le test échoue alors sur
    son assertion, pas à la collecte)."""
    i = SRC.find(debut)
    j = SRC.find(fin, i + len(debut)) if i >= 0 else -1
    return SRC[i:j] if j >= 0 else ""


DETAIL = _entre("const Detail=({rows,sel", "// ── WEIGHTS")
AIDES = _entre("// ── FICHE EN TROIS ÉTAGES", "const Detail=({rows,sel")


def _etage(nom: str) -> str:
    """Texte de la section `data-etage="nom"` jusqu'à sa balise fermante."""
    i = DETAIL.find(f'data-etage="{nom}"')
    j = DETAIL.find("</section>", i) if i >= 0 else -1
    return DETAIL[i:j] if j >= 0 else ""


BREF, COMPRENDRE, DETAIL_ETAGE = _etage("bref"), _etage("comprendre"), _etage("detail")
# Le grand graphique : en tête du Détail, sauf au téléphone, où il est sous le cours (25/12/2026). Une seule définition.
GRAPHIQUE = "{!tel&&graphique}"


def test_le_graphique_est_defini_une_fois_et_hors_de_tout_pli():
    corps = _entre("  const graphique=(", "  return(\n    <div ref={refFiche}")
    assert SRC.count("<StockChart r={r}/>") == 1 and "<StockChart r={r}/>" in corps
    assert "<Pli" not in corps


# ── 1. trois étages, dans l'ordre ───────────────────────────────────────────

def test_les_blocs_une_fois_chacun_dans_l_ordre():
    for nom in ("bref", "comprendre", "detail"):
        assert DETAIL.count(f'data-etage="{nom}"') == 1, nom
    assert (DETAIL.index('data-etage="bref"') < DETAIL.index('data-etage="comprendre"')
            < DETAIL.index('data-etage="detail"'))
    # Au-delà de 1200 px, le Détail (graphique) est la colonne centrale et le
    # panneau des chiffres celle de droite.
    assert 'className="fiche-centre etage etage-detail"' in DETAIL
    assert ".fiche-note{grid-column:2;grid-row:1}" in SRC and ".fiche-centre{grid-column:1;grid-row:1}" in SRC


def test_chaque_bloc_est_a_sa_place():
    places = {
        "bref": ["<FicheEssentiel "],
        "comprendre": ["<IndicateursMetier ", "r.ratios_publies&&(r.ratios_publies.roe_12m"],
        "detail": [GRAPHIQUE, "<RSIGauge ", "r.niveaux", "<RisqueMesure ", "<DernierSemestre ",
                   "<EtatsFinanciers sym={sym}/>", "<ASavoir ", "r.fwd&&(",
                   "<SignauxTechniques r={r}/>", "<TickerNews sym={sym}/>", "<FicheSources r={r}/>"],
    }
    etages = {"bref": BREF, "comprendre": COMPRENDRE, "detail": DETAIL_ETAGE}
    for nom, blocs in places.items():
        for bloc in blocs:
            assert bloc in etages[nom], f"{bloc} absent de {nom}"
            for autre, texte in etages.items():
                if autre != nom:
                    assert bloc not in texte, f"{bloc} aussi dans {autre}"


# ── 3. une date par chiffre ──────────────────────────────────────────────────

def test_quatre_sortes_de_dates_au_meme_format():
    m = re.search(r"const DATES_FICHE=(\{[^}]*\});", SRC)
    assert m, "DATES_FICHE introuvable"
    assert re.findall(r"(\w+):", m.group(1)) == ["cours", "score", "comptes", "risque"]
    # Un seul format, JJ/MM/AAAA, pour toutes.
    corps = _entre("const DateChiffre=", "const DateScore=")
    assert "jjmmaaaa(d)" in corps and "date inconnue" in corps
    # Chaque date est placée à côté de son chiffre.
    assert 'className: "fe-date", "data-date": "cours"' in JS
    assert 'quoi="score" d={w.fin}' in AIDES and "feH(DateScore, { s: r.score_bvc })" in JS
    for x in ("`12 mois au ${jjmmaaaa(", "`fonds propres au ${jjmmaaaa(", "`au ${jjmmaaaa(dette.cloture)}",
              "comptes au ${jjmmaaaa(roe.date)}", "relevés le ${jjmmaaaa(m.fond_asof)}"):
        assert x in JS, x
    assert '<DateChiffre quoi="risque" d={q.asof}/>' in _entre("const RisqueMesure=", "const TexteLong=")


def test_la_date_du_score_n_est_ecrite_qu_une_fois():
    corps = _entre("const ScoreBVC=", "const RisqueMesure=")
    # En tête de fiche (sansValeur), la date de la semaine est dans « En bref ».
    assert "{!sansValeur&&s.semaine&&s.semaine.fin&&" in corps
    # Le dernier échange, quand le titre n'a pas coté le dernier jour, reste dit.
    assert "dernier échange le" in _entre("const DateScore=", "const SourcesRatios=")


# ── 4. Détail replié sur téléphone, ouvert ailleurs ─────────────────────────

def test_detail_replie_sur_telephone_ouvert_sur_ordinateur():
    pli = _entre("const Pli=", "const resumeSemestre=")
    assert "const [ouvert,setOuvert]=useState(false)" in pli       # replié par défaut
    assert "if(!tel)return <>{children}</>;" in pli                # ouvert hors téléphone
    assert "{ouvert&&" in pli                                      # monté à la première ouverture
    assert "minHeight:44" in pli                                   # cible tactile
    assert 'const REQ_TELEPHONE="(max-width:767px)";' in SRC       # même seuil que la grille
    assert "@media(max-width:767px){.detail-grid{grid-template-columns:minmax(0,1fr)!important" in SRC
    # Les blocs lourds du Détail sont dans un pli ; le graphique reste visible.
    for bloc in ("<RisqueMesure ", "<DernierSemestre ", "<EtatsFinanciers ", "<ASavoir ", "<TickerNews "):
        i = DETAIL_ETAGE.index(bloc)
        assert DETAIL_ETAGE.rfind("<Pli ", 0, i) > DETAIL_ETAGE.rfind("</Pli>", 0, i), bloc
    i = DETAIL_ETAGE.index(GRAPHIQUE)
    assert DETAIL_ETAGE.rfind("<Pli ", 0, i) == -1


def test_un_pli_replie_dit_ce_qu_il_cache():
    # Alertes du dernier semestre : comptées dans le titre du pli.
    assert "alerte" in _entre("const resumeSemestre=", "const Detail=")
    assert 'resume={resumeSemestre(r.comptes_s1)}' in DETAIL_ETAGE
    # Le prévisionnel garde « non vérifié » dans son titre replié.
    i = DETAIL_ETAGE.index('<Pli titre="Prévisionnel IDBourse DATA+"')
    assert "non vérifié" in DETAIL_ETAGE[i:DETAIL_ETAGE.index(">", DETAIL_ETAGE.index("resume=", i) + 60)]


# ── 5. rien d'honnête n'a disparu ────────────────────────────────────────────

def test_aucune_reserve_ni_motif_ne_disparait():
    fiche = DETAIL + AIDES + JS + SRC[SRC.index("const reservePrincipale="):SRC.index("const RisqueMesure=")]
    for texte in ("ne prédit pas", "r.score_bvc.motif",
                  "Données insuffisantes", "depuis le ${feDate(m.suspDepuis)}", "Reprise de cotation",
                  "Fiabilité plafonnée", "Aucun compte récent", "Changement de méthode comptable",
                  "les ratios peuvent ne pas en tenir compte", "Réserve des commissaires aux comptes",
                  "non vérifié", "Pivots non publiés", "formule {s.version}", "date inconnue"):
        assert texte in fiche, texte
    # Les réserves qui portent sur tout le titre sont dans l'essentiel, avant les chiffres.
    assert JS.index('className: "fe-avis"') < JS.index('"Combien paie-t-on la société ?"')
    assert DETAIL.index("<BandeauOffre ") < DETAIL.index('data-etage="bref"')


def test_la_liquidite_est_ecrite_une_fois():
    assert (DETAIL + JS).count("echange_median_dh") == 1


# ── 6. aucun mot d'action ────────────────────────────────────────────────────

def test_aucun_mot_d_action():
    # 19/11/2026 : « pression achat / pression vente » sous l'OBV devient
    # « cumul positif / négatif » — le signe du chiffre, pas une lecture.
    texte = (AIDES + DETAIL + JS).lower()
    for mot in ("acheter", "achat", "vendre", "vente", "éviter", "surveiller", "conserver", "renforcer",
                "potentiel", "objectif de cours", "recommand"):
        assert not re.search(rf"\b{mot}", texte), mot
