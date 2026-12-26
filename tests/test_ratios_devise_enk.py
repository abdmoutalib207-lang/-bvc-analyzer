"""Ennakl (ENK) : PER, P/B et ROE en dinars, au taux BCT daté (règle g, option 2).

Décision d'Abd Moutalib du 19/12/2026. Ce que ces tests gardent :
  · aucun ratio ne mêle MAD et TND ; le ROE ne dépend d'aucun taux ;
  · le résultat sur douze mois n'additionne qu'un seul référentiel ;
  · chaque ratio porte sa formule et ses pages ;
  · le Score BVC n'en lit que le ROE (accord du 26/12/2026, R8), ni le PER ni le P/B.
"""
import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from pipeline.change_bct import cap_en_devise  # noqa: E402
from pipeline.ratios_devise import ratios_en_devise  # noqa: E402

TAUX = {"2026-12-16": {"tnd_par_mad": 0.2996, "source": "BCT", "citation": "DIRHAM MAROCAIN MAD 10 2,9960"}}
EF = json.loads((RACINE / "datasets" / "etats_financiers" / "ENK.json").read_text(encoding="utf-8"))


def _v(p, k):
    return EF["periodes"][p]["donnees"][k]["valeur_mdh"]


def _bloc(asof="2026-12-18"):
    return ratios_en_devise("ENK", cap_en_devise(1305.0, asof, "TND", TAUX))


def test_capitalisation_au_dernier_taux_date():
    c = _bloc()["capitalisation"]
    assert (c["valeur"], c["taux"], c["date_taux"], c["date_cours"], c["ecart_jours"]) == \
        (round(1305.0 * 0.2996, 1), 0.2996, "2026-12-16", "2026-12-18", 2)
    assert "16/12/2026" in c["formule"]


def test_per_12m_recalcule_depuis_les_etats():
    r = _bloc()["ratios"]["per_12m"]
    rn12 = _v("FY2025", "resultat_net_part_groupe") + _v("H1-2026", "resultat_net_part_groupe") \
        - _v("H1-2025", "resultat_net_part_groupe")
    assert abs(r["resultat_12m"] - rn12) < 1e-3
    assert r["valeur"] == round(round(1305.0 * 0.2996, 1) / rn12, 1) == 7.3
    assert {s["periode"] for s in r["sources"]} == {"FY2025", "H1-2026", "H1-2025"}
    assert len({s["referentiel"] for s in r["sources"]}) == 1          # un seul référentiel
    assert all(s["document"] and s["page"] for s in r["sources"])


def test_pb_et_roe():
    b = _bloc()["ratios"]
    assert b["pb"]["valeur"] == round(round(1305.0 * 0.2996, 1) / _v("H1-2026", "capitaux_propres_part_groupe"), 2)
    roe = round(_v("FY2025", "resultat_net_part_groupe") / _v("FY2025", "capitaux_propres_part_groupe") * 100, 1)
    assert b["roe_2025"]["valeur"] == roe == 21.3
    assert b["roe_2025"]["taux_utilise"] is False and b["pb"]["taux_utilise"] is True


def test_sans_taux_dans_la_fenetre_pas_de_per_ni_pb():
    b = _bloc("2026-12-30")                                             # 14 jours après le dernier taux
    assert not {"per_2025", "per_12m", "pb"} & set(b["ratios"])
    assert "ni dans les 7 jours" in b["non_calcules"]["per_12m"]
    assert "roe_2025" in b["ratios"]                                    # ne dépend d'aucun taux


def test_titre_en_mad_rien():
    assert ratios_en_devise("ATW", cap_en_devise(1000.0, "2026-12-18", "MAD", TAUX)) is None


def test_le_score_ne_lit_que_le_roe():
    from pipeline.score_descriptif import roe_publie
    b = _bloc()
    assert roe_publie({"ratios_devise": b}) == 21.3
    # Un ROE en dirhams, quand il existe, passe toujours en premier.
    assert roe_publie({"ratios_publies": {"roe_2025": {"valeur": 8.0}}, "ratios_devise": b}) == 8.0
    seuls = {k: v for k, v in b["ratios"].items() if k != "roe_2025"}
    assert seuls and roe_publie({"ratios_devise": dict(b, ratios=seuls)}) is None
    assert roe_publie({}) is None and roe_publie({"ratios_devise": None}) is None
    assert "ratios_devise" not in (RACINE / "pipeline" / "score_bvc.py").read_text(encoding="utf-8")


def test_les_ratios_en_devise_sont_calcules_avant_le_score():
    src = (RACINE / "update_data.py").read_text(encoding="utf-8")
    assert src.count("import ratios_en_devise") == 1
    assert src.index("import ratios_en_devise") < src.index("import annexer_bvc as _bvc_annexer")


def test_publie_le_score_d_ennakl_compte_sa_rentabilite():
    d = json.loads((RACINE / "data.json").read_text(encoding="utf-8"))
    t = next(x for x in d["tickers"] if x["symbol"] == "ENK")
    f = ((t.get("score_bvc") or {}).get("facteurs") or {}).get("rentabilité") or {}
    if f.get("points") is None:
        pytest.skip("data.json antérieur au 26/12/2026 : le moteur n'a pas encore tourné")
    assert "21,3" in f["mesure"]


def test_le_terminal_affiche_taux_et_date():
    src = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    js = (RACINE / "fiche_essentiel.js").read_text(encoding="utf-8")
    assert "ratios_devise:t.ratios_devise" in src
    # toujours visibles sous les ratios, sans rien toucher
    assert "D && D.capitalisation && feH(" in js
    assert "String(D.capitalisation.taux)" in js and "dateFait(D.capitalisation.date_taux)" in js
