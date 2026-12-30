#!/usr/bin/env python3
"""Un niveau sans sa méthode est une opinion déguisée en nombre.

⚠️ CE QUE CES TESTS DÉFENDENT
─────────────────────────────
Un briefing extérieur lu le 25/09/2026 écrit : « SGTM — 620 = pivot ; reprise
635-645 = pullback digéré ». Les chiffres sont peut-être justes. **Rien ne dit
d'où ils viennent**, donc personne ne peut les reproduire ni les contester.

Ce module range les niveaux en deux familles qui ne s'arbitrent pas ensemble :

  FAITS        ce que le marché a fait, ou ce que la règle interdit de
               dépasser — bornes ±10 % (R10), extrêmes atteints, moyennes
               calculées sur des clôtures réelles.
  CONVENTIONS  de l'arithmétique sur une séance — les points pivots.

Les mélanger dans une même liste, c'est les confondre tout court. Un test
l'empêche.

⚠️ LA BORNE RÉGLEMENTAIRE EST LE NIVEAU LE PLUS SÛR, et personne ne le publie
comme tel : le cours de demain est borné PAR LA LOI, pas par une opinion.
Minière Touissit a touché ce plafond cinq séances d'affilée — c'est le seul
niveau qui ait décrit la réalité sur ce titre.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from pipeline import niveaux as nv  # noqa: E402


# ── ⚠️ Le fait et la convention ne se mélangent pas ────────────────────────

def test_les_deux_familles_sont_separees_dans_la_sortie():
    """⚠️ LE TEST CENTRAL. Un lecteur doit voir d'un coup d'œil ce qui est
    établi et ce qui est conventionnel."""
    r = nv.composer({"price": 620.0, "ma20": 636.38, "h52w": 989.0,
                     "_meta": {"n_candles": 165}},
                    {"d": "2026-09-24", "o": 640.0, "h": 645.0, "l": 616.0,
                     "c": 620.0})
    assert "bornes_seance" in r["faits"]
    assert "pivots" in r["conventions"]
    assert "pivots" not in r["faits"], (
        "un pivot rangé parmi les faits se lirait comme une mesure")


def test_chaque_famille_porte_sa_methode():
    """Un niveau publié sans sa méthode n'est pas vérifiable."""
    r = nv.composer({"price": 620.0, "ma20": 636.38, "h52w": 989.0,
                     "_meta": {"n_candles": 165}},
                    {"d": "2026-09-24", "o": 640.0, "h": 645.0, "l": 616.0,
                     "c": 620.0})
    assert "_methode" in r["faits"]["bornes_seance"]
    assert "_methode" in r["conventions"]["pivots"]
    assert "CONVENTION" in r["conventions"]["pivots"]["_methode"], (
        "la nature conventionnelle des pivots doit être écrite dans la sortie, "
        "pas seulement dans le code")


# ── ⚠️ Les bornes réglementaires : un fait, pas un avis ────────────────────

def test_les_bornes_valent_dix_pour_cent_de_la_cloture():
    """Attendu calculé à la main : 620 × 0,90 = 558 ; 620 × 1,10 = 682."""
    b = nv.bornes_reglementaires(620.0)
    assert b["plancher"] == 558.0
    assert b["plafond"] == 682.0


def test_les_bornes_existent_meme_sans_historique():
    """⚠️ C'est ce qui les rend précieuses : un titre fraîchement introduit,
    sans moyenne ni extrême annuel, a quand même une borne. Elle ne dépend
    d'aucune série."""
    r = nv.composer({"price": 100.0, "_meta": {"n_candles": 3}}, None)
    assert r["faits"]["bornes_seance"]["plafond"] == 110.0
    assert "moyennes" not in r["faits"]
    assert "conventions" not in r


def test_un_cours_absent_ne_produit_pas_de_borne():
    assert nv.bornes_reglementaires(None) is None
    assert nv.bornes_reglementaires(0) is None


# ── ⚠️ Les pivots, et les cas où ils ne veulent rien dire ──────────────────

def test_les_pivots_suivent_la_formule_classique():
    """Attendu à la main sur H=645, B=616, C=620 :
        P  = (645 + 616 + 620) / 3 = 627,00
        R1 = 2×627 − 616 = 638,00      S1 = 2×627 − 645 = 609,00
        R2 = 627 + 29    = 656,00      S2 = 627 − 29    = 598,00
    """
    p = nv.pivots({"d": "2026-09-24", "h": 645.0, "l": 616.0, "c": 620.0})
    assert p["pivot"] == 627.0
    assert p["r1"] == 638.0 and p["s1"] == 609.0
    assert p["r2"] == 656.0 and p["s2"] == 598.0


def test_une_seance_d_amplitude_nulle_ne_produit_pas_de_pivots():
    """⚠️ LE CAS RÉEL, et il concerne 20 titres sur 80 au 25/09.

    Minière Touissit a clôturé au plafond : `o = h = l = c = 3923`, 51 titres
    échangés. Les pivots s'y réduisent tous à la clôture et n'apprennent rien.
    Une séance RÉPARÉE porte la même signature (`o = h = l = c`, `v = 0`).

    Publier P = R1 = S1 = 3923 donnerait cinq « niveaux » qui sont un seul
    chiffre recopié.
    """
    assert nv.pivots({"d": "2026-09-24", "o": 3923.0, "h": 3923.0,
                      "l": 3923.0, "c": 3923.0, "v": 51}) is None


def test_un_ohlc_incoherent_est_refuse():
    """Un plus-haut sous le plus-bas est une donnée fausse, pas un niveau."""
    assert nv.pivots({"h": 100.0, "l": 200.0, "c": 150.0}) is None
    assert nv.pivots({"h": 100.0, "c": 150.0}) is None
    assert nv.pivots("pas un dictionnaire") is None


# ── ⚠️ Les moyennes ne se publient pas sans leur fenêtre ───────────────────

def test_une_moyenne_est_tue_si_la_fenetre_manque():
    """⚠️ SGTM porte 165 chandelles : sa MA200 ne repose sur rien. Le champ
    peut exister dans le flux — le publier comme niveau serait affirmer une
    moyenne qu'on n'a pas les moyens de calculer."""
    r = nv.moyennes({"price": 620.0, "ma20": 636.0, "ma50": 672.0,
                     "ma200": 700.0, "_meta": {"n_candles": 165}})
    assert "ma20" in r and "ma50" in r
    assert "ma200" not in r, "une MA200 publiée sur 165 séances est une fiction"


def test_la_position_du_cours_est_explicite():
    """« 701 » ne dit pas si le titre est au-dessus ou en dessous."""
    r = nv.moyennes({"price": 680.5, "ma20": 701.21,
                     "_meta": {"n_candles": 810}})
    assert r["ma20"]["position"] == "en dessous"
    # attendu à la main : 680,5 / 701,21 − 1 = −2,95 %
    assert r["ma20"]["ecart_cours_pct"] == -2.95


def test_l_ecart_a_toujours_le_signe_de_la_position():
    """⚠️ SMI, 29/12/2026 : « cours en dessous · +114,6 % » pour un cours 53,4 % sous
    sa MA200. Les 230 moyennes publiées portaient le signe contraire du texte."""
    r = nv.moyennes({"price": 3010.0, "ma20": 3363.6, "ma50": 3010.0, "ma200": 2800.0,
                     "_meta": {"n_candles": 810}})
    assert (r["ma20"]["position"], r["ma20"]["ecart_cours_pct"]) == ("en dessous", -10.51)
    assert (r["ma50"]["position"], r["ma50"]["ecart_cours_pct"]) == ("au niveau", 0.0)
    assert (r["ma200"]["position"], r["ma200"]["ecart_cours_pct"]) == ("au-dessus", 7.5)


def test_les_extremes_portent_leur_distance_au_cours():
    """⚠️ « 804 » ne dit rien seul quand le titre vaut 680. C'est « cours 15 %
    en dessous » qui informe."""
    r = nv.extremes({"price": 680.5, "h52w": 804.0, "l52w": 663.1})
    assert r["plus_haut_52s"]["ecart_cours_pct"] == -15.36
    assert r["plus_bas_52s"]["ecart_cours_pct"] == 2.62


# ── ⚠️ Ce que ces niveaux ne font pas ──────────────────────────────────────

def test_les_niveaux_n_entrent_dans_aucun_score():
    """⚠️ R8. Les y faire entrer déplacerait la note de tous les titres.
    Lu par l'AST : le module ne doit manipuler aucun champ de score."""
    import ast
    arbre = ast.parse((RACINE / "pipeline" / "niveaux.py").read_text(encoding="utf-8"))
    for n in ast.walk(arbre):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            assert n.value not in {"v53", "bvc", "score_tech", "score_fond",
                                   "score_nlp", "poids", "sig"}, (
                f"le module des niveaux manipule « {n.value} »")


def test_la_sortie_ne_donne_aucun_conseil_de_position():
    """⚠️ « Zone de défense », « aucun renforcement », « ne pas poursuivre à
    l'ouverture » sont des conseils. Ce module publie des nombres et leur
    méthode ; ce que le lecteur en fait lui appartient."""
    r = nv.composer({"price": 620.0, "h52w": 989.0, "_meta": {"n_candles": 165}},
                    {"d": "2026-09-24", "h": 645.0, "l": 616.0, "c": 620.0})
    texte = json.dumps(r, ensure_ascii=False).lower()
    for mot in ("acheter", "vendre", "renforcer", "alléger", "ne pas ",
                "prioriser", "conseill"):
        assert mot not in texte, f"la sortie contient un conseil : « {mot} »"


# ── Le flux publié et l'écran ──────────────────────────────────────────────

def _fautes(titres) -> list[str]:
    """Ce qui ne va pas dans les niveaux publiés, titre par titre."""
    out = []
    for x in titres:
        nx, s, meta = x.get("niveaux") or {}, x.get("symbol"), x.get("_meta") or {}
        f, pv = nx.get("faits") or {}, (nx.get("conventions") or {}).get("pivots")
        if meta.get("suspendu"):
            if f.get("bornes_seance") or pv:
                out.append(f"{s} : suspendu, avec des bornes ou des pivots")
        elif x.get("price") and not f.get("bornes_seance"):
            out.append(f"{s} : sans bornes réglementaires")
        for nom, m in {**(f.get("moyennes") or {}), **(f.get("extremes") or {})}.items():
            if nom.startswith("_"):
                continue
            sens = (x["price"] > m["niveau"]) - (x["price"] < m["niveau"])
            if m["ecart_cours_pct"] * sens < 0:
                out.append(f"{s} : {nom} de signe contraire")
            if "position" in m and m["position"] != ("au niveau", "au-dessus", "en dessous")[sens]:
                out.append(f"{s} : {nom} de position contraire")
    return out


def test_les_niveaux_publies_se_lisent_dans_le_bon_sens():
    """Tous les titres : écart du bon signe, bornes partout sauf chez un suspendu."""
    f = RACINE / "data.json"
    if not f.exists():
        pytest.skip("data.json absent de ce clone")
    contenu = f.read_text(encoding="utf-8")
    if "ecart_cours_pct" not in contenu:
        pytest.skip("data.json d'avant le 30/12/2026 : le moteur n'a pas encore tourné")
    assert not _fautes(json.loads(contenu).get("tickers") or [])


def test_le_controle_voit_les_trois_defauts():
    """Un contrôle jamais vu échouer n'est pas un contrôle."""
    x = {"symbol": "ATW", "price": 90.0, "ma20": 100.0, "_meta": {"n_candles": 300}}
    bon = {**x, "niveaux": nv.composer(x)}
    assert _fautes([bon]) == []
    faux = json.loads(json.dumps(bon))
    faux["niveaux"]["faits"]["moyennes"]["ma20"]["ecart_cours_pct"] = 11.11
    assert _fautes([faux]) == ["ATW : ma20 de signe contraire"]
    del faux["niveaux"]["faits"]["bornes_seance"]
    assert "ATW : sans bornes réglementaires" in _fautes([faux])
    assert _fautes([{**bon, "_meta": {"suspendu": True}}]) == [
        "ATW : suspendu, avec des bornes ou des pivots"]


# ── Titre suspendu, séance en cours (30/12/2026) ───────────────────────────

VEILLE = {"d": "2026-12-28", "o": 100.0, "h": 104.0, "l": 98.0, "c": 101.0, "v": 10}
JOUR = {"d": "2026-12-29", "o": 101.0, "h": 101.0, "l": 95.0, "c": 95.0, "v": 5}


def test_un_titre_suspendu_n_a_ni_bornes_ni_pivots():
    """Diac Salaf et Delattre Levivier, suspendus depuis 2023, annonçaient les bornes
    de leur « prochaine séance »."""
    r = nv.composer({"symbol": "DIS", "price": 26.25, "h90": 30.0,
                     "_meta": {"suspendu": True}}, VEILLE)
    assert "bornes_seance" not in r["faits"] and "conventions" not in r
    assert "plus_haut_90j" in r["faits"]["extremes"], "un extrême atteint reste un fait"


def test_les_pivots_attendent_la_fin_de_la_seance():
    """29/12/2026, 11h59 : 53 titres avaient des pivots calculés sur la séance en cours."""
    serie = [VEILLE, JOUR]
    assert nv.derniere_seance_close(serie, "2026-12-29", True) == VEILLE
    assert nv.derniere_seance_close(serie, "2026-12-29", False) == JOUR
    assert nv.derniere_seance_close([VEILLE], "2026-12-29", True) == VEILLE
    assert nv.derniere_seance_close([JOUR], "2026-12-29", True) is None
    assert nv.derniere_seance_close([], "2026-12-29", False) is None


def test_en_seance_les_bornes_sont_celles_de_la_seance_en_cours():
    """Le cours de 11h59 n'est pas une clôture : il ne borne pas le lendemain."""
    t = {"symbol": "ATW", "price": 95.0, "reference": 101.0,
         "_meta": {"prix_asof": "2026-12-29"}}
    b = nv.composer(t, VEILLE, True)["faits"]["bornes_seance"]
    assert (b["seance"], b["plancher"], b["plafond"]) == ("en cours", 90.9, 111.1)
    b = nv.composer(t, JOUR, False)["faits"]["bornes_seance"]
    assert (b["seance"], b["plancher"], b["plafond"]) == ("prochaine", 85.5, 104.5)


def test_l_ecran_ecrit_le_signe_de_la_position():
    """« + » avec « au-dessus », « − » avec « en dessous », y compris sur un data.json
    d'avant le champ (ancien `distance_pct`, au signe contraire, jamais lu)."""
    from test_graphique_interactif import _instruction, _node
    ecran = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    vu = _node(_instruction(ecran, "const ecartCours=") + """
      console.log(JSON.stringify([ecartCours({niveau:100,ecart_cours_pct:7.5},107.5),
        ecartCours({niveau:6460.68,distance_pct:114.64,position:"en dessous"},3010),
        ecartCours({niveau:100,ecart_cours_pct:-0.01},99.99), ecartCours({niveau:100},null)]));""")
    assert vu == ["cours au-dessus +7,5\u00a0%", "cours en dessous −53,4\u00a0%", "cours au niveau", "—"]
    assert "distance_pct" not in ecran


def test_le_moteur_prend_la_serie_du_passage_pas_le_fichier():
    """Le fichier n'a pas encore la séance du jour : les pivots du soir restaient ceux
    d'un passage plus tôt (WTC : 269,37 puis 270,33 au passage suivant)."""
    src = (RACINE / "update_data.py").read_text(encoding="utf-8")
    i = src.index("from pipeline.niveaux import composer as _niv")
    bloc = src[i:src.index('_t["niveaux"] = _v', i)]
    assert "_close(_bougies_du_score(" in bloc and "_ouvert" in bloc
    assert "read_text" not in bloc


def test_l_ecran_distingue_visuellement_les_deux_familles():
    """⚠️ La séparation dans les données ne sert à rien si l'écran les
    aligne dans la même liste."""
    ecran = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    assert "r.niveaux" in ecran, "les niveaux sont calculés mais invisibles"
    i = ecran.find("r.niveaux")
    bloc = ecran[i:i + 3000]
    assert "Établis" in bloc and "Conventionnels" in bloc, (
        "les deux familles ne sont pas distinguées à l'écran")
    assert "seuil AMMC" in bloc and "bs.groupe" in bloc, (
        "la borne réglementaire s'affiche sans dire qu'elle vient de la règle, ni de quel groupe")


# ── ⚠️ Deux bornes coexistent, et elles ne disent pas la même chose ────────

def test_la_borne_publiee_est_le_plafond_journalier_pas_la_reservation():
    """⚠️ LA CONFUSION QUE CE TEST EMPÊCHE — elle a failli être commise.

    Le fournisseur sert `SeuilBas`/`SeuilHaut`, qu'on pourrait prendre pour
    la borne réglementaire. Relevé sur 81 instruments le 25/09/2026 :

        33 affichent exactement ±3,00 %
         1 affiche ±10 %
        47 sont ASYMÉTRIQUES

    Ce sont les bornes de RÉSERVATION intraday, qui glissent avec le cours.
    Les publier comme borne du jour donnerait une fourchette trois fois trop
    étroite présentée comme la règle.

        réservation ±3 %   borne un ÉCHANGE ; la franchir suspend la cotation
        plafond ±10 %      borne la VARIATION de la séance entière (R10)

    Attendu à la main : 100 × 1,10 = 110, et non 103.
    """
    b = nv.bornes_reglementaires(100.0)
    assert b["plafond"] == 110.0, "la borne publiée n'est pas le plafond du jour"
    assert b["plancher"] == 90.0


def test_la_methode_distingue_les_deux_mecanismes():
    """⚠️ La distinction doit être lisible dans la SORTIE, pas seulement dans
    le code : c'est le lecteur qui doit pouvoir la faire."""
    assert "réservation" in nv.bornes_reglementaires.__doc__.lower()
    assert "R10" in nv.bornes_reglementaires(100.0)["_methode"]


def test_le_moteur_collecte_le_montant_reellement_echange():
    """⚠️ Le fournisseur sert `Volumes` — le montant réel — et le projet ne
    lisait que la QUANTITÉ, approchant partout par `volume × clôture`.

    Écart mesuré contre deux briefings extérieurs sur la séance du 24/09 :
    TGCC 26,15 M DH réels contre 25,96 approchés ; MSA 16,86 contre 16,77.
    """
    src = (RACINE / "update_data.py").read_text(encoding="utf-8")
    assert '"echange_dh": _f(d.get("Volumes"))' in src, (
        "le montant réellement échangé n'est pas collecté")
    assert '"seuil_bas":  _f(d.get("SeuilBas"))' in src, (
        "les bornes de réservation ne sont pas collectées")


# ── ⚠️ Le seuil dépend du groupe de cotation (audit du 12/11/2026) ─────────

def test_un_titre_au_fixing_est_borne_a_6_pourcent():
    """Rebab, groupe 3 (fixing), clôture 90 : la borne réglementaire est
    84,60–95,40 (décision AMMC du 23/06/2026), et non 81–99."""
    b = nv.bornes_reglementaires(90.0, "REB")
    assert (b["plancher"], b["plafond"], b["pct"], b["groupe"]) == (84.6, 95.4, 6.0, 3)
    assert "fixing" in b["_methode"] and "groupe 3" in b["_methode"]


def test_un_titre_en_continu_reste_a_10_pourcent():
    b = nv.bornes_reglementaires(681.0, "ATW")
    assert (b["plancher"], b["plafond"], b["groupe"]) == (612.9, 749.1, 1)


def test_composer_passe_le_titre():
    r = nv.composer({"symbol": "SRM", "price": 440.0, "_meta": {"n_candles": 3}}, None)
    assert r["faits"]["bornes_seance"]["plafond"] == 466.4      # 440 × 1,06


def test_registre_des_groupes_egal_au_releve_conserve():
    """Le registre se recalcule depuis la pièce conservée (relevé des 81
    fiches, apparié par ISIN), au lieu d'être recopié à la main (relecture #350)."""
    import bvc_config as C
    releve = json.loads((RACINE / "datasets" / "pieces_reglementaires"
                         / f"groupes_cotation_{C.GROUPES_COTATION_RELEVE}.json").read_text(encoding="utf-8"))
    par_isin = {v: k for k, v in C.ISIN_MAP.items()}
    attendu = {par_isin[f["isin"]]: int(f["groupe"].split()[-1])
               for f in releve["fiches"] if f["isin"] in par_isin and f["groupe"] != "Groupe 1"}
    assert attendu == C.GROUPES_COTATION
    assert all(t in C.TICKERS_ALL for t in C.GROUPES_COTATION)


def test_les_pieces_conservees_ont_leur_empreinte():
    import hashlib
    d = RACINE / "datasets" / "pieces_reglementaires"
    idx = json.loads((d / "index.json").read_text(encoding="utf-8"))
    for p in idx["pieces"]:
        if p["fichier"]:
            assert hashlib.sha256((d / p["fichier"]).read_bytes()).hexdigest() == p["sha256"], p["fichier"]


RELEVE_GROUPES_MAX_JOURS = 183


def _avertir_si_releve_ancien(releve: str, aujourd_hui) -> int:
    """« Révisée au moins une fois par semestre » (Règlement général, art.
    4.3.49). Passé six mois, le registre peut donner une borne fausse sans le
    dire : il faut relever les 81 fiches de nouveau (même méthode, ISIN).

    ⚠️ AVERTISSEMENT, PAS ÉCHEC — décision d'Abd Moutalib, 16/12/2026. Ce
    test tourne à l'étape bloquante du moteur : en échec, il arrêtait toute
    publication à partir du 17/05/2027 pour une pièce à relire à la main. Un
    relevé ancien reste signalé (UserWarning, R5), il n'arrête plus le
    bulletin."""
    import warnings
    from datetime import date
    age = (aujourd_hui - date.fromisoformat(releve)).days
    assert age >= 0, f"relevé des groupes daté dans le futur : {releve}"
    if age > RELEVE_GROUPES_MAX_JOURS:
        warnings.warn(f"relevé des groupes de cotation vieux de {age} jours (> "
                      f"{RELEVE_GROUPES_MAX_JOURS}) : à refaire sur les fiches "
                      "instrument de la Bourse", UserWarning, stacklevel=2)
    return age


def test_le_releve_des_groupes_a_moins_de_six_mois():
    from datetime import date
    import bvc_config as C
    _avertir_si_releve_ancien(C.GROUPES_COTATION_RELEVE, date.today())


def test_un_releve_trop_ancien_avertit_sans_bloquer():
    from datetime import date
    with pytest.warns(UserWarning, match="vieux de 184 jours"):
        assert _avertir_si_releve_ancien("2026-11-12", date(2027, 5, 15)) == 184


def test_un_releve_recent_ne_dit_rien():
    import warnings
    from datetime import date
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert _avertir_si_releve_ancien("2026-11-12", date(2027, 5, 14)) == 183
