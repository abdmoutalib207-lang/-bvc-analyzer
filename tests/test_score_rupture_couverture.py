"""Audit externe du 12/11/2026, point 5 : la portée du score se lit dans le classement.

- T2S : 80,6/100 avec 90 % de couverture (MM200 indisponible, points ramenés à
  100) — la couverture n'était visible qu'au survol.
- CMT : 100 % de couverture alors que ses MM50 et MM200 incorporent des cours
  d'avant la reprise du 16/09/2026, où l'AMMC a remis la référence à neuf.
25/12/2026 — demande d'Abd Moutalib : « répare le problème de rupture sur CMT ».
Une moyenne qui mêle les deux références n'est plus ni publiée ni notée.
"""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from pipeline import score_bvc as sb  # noqa: E402

ECRAN = (RACINE / "terminal.src.html").read_text(encoding="utf-8")


def _b(dates):
    return [{"d": d, "c": 100.0, "v": 10} for d in dates]


def test_rupture_vient_du_registre_et_compte_les_seances():
    avant = [f"2026-06-{j:02d}" for j in range(1, 30)]
    apres = [f"2026-09-{j:02d}" for j in range(16, 31)] + [f"2026-10-{j:02d}" for j in range(1, 31)]
    r = sb.rupture_de_reference("CMT", _b(avant + apres))
    assert r == {"reprise": "2026-09-16", "seances": len(apres), "moyennes": ["MM50", "MM200"]}


def test_registre_illisible_se_signale_sans_casser_le_score(monkeypatch, capsys):
    # R5 : un registre qui ne s'importe plus ne doit pas effacer la mention de
    # CMT en silence. sys.modules[...] = None fait lever ImportError à l'import.
    monkeypatch.setitem(sys.modules, "bvc_config", None)
    monkeypatch.setattr(sb, "_RUPTURE_SIGNALEE", [])
    assert sb.rupture_de_reference("CMT", _b(["2026-09-16"])) is None
    assert sb.rupture_de_reference("ADH", _b(["2026-09-16"])) is None
    err = capsys.readouterr().err
    assert "rupture_de_reference" in err and "CMT" in err and "SUSPENSIONS" in err
    assert err.count("rupture_de_reference") == 1, "un seul message par run, pas un par titre"


def test_une_suspension_sans_reference_neuve_n_est_pas_une_rupture():
    # MNG : suspension de deux séances (rumeurs), référence inchangée
    assert sb.rupture_de_reference("MNG", _b(["2026-11-03", "2026-11-04"])) is None
    assert sb.rupture_de_reference("ATW", _b(["2026-11-03"])) is None


def _serie(avant=250, apres=69):
    from datetime import date, timedelta
    d0 = date(2026, 9, 16)
    b = [{"d": (d0 - timedelta(days=62 + k)).isoformat(), "c": 4500.0, "h": 4510.0, "l": 4490.0, "v": 500}
         for k in range(avant, 0, -1)]
    return b + [{"d": (d0 + timedelta(days=k)).isoformat(), "c": 3000.0 + k, "h": 3010.0 + k,
                 "l": 2990.0 + k, "v": 500} for k in range(apres)]


def _rec(b, sym="CMT"):
    return {"symbol": sym, "price": b[-1]["c"], "ma20": 3050.0, "ma50": 3040.0, "ma200": 3990.0, "rsi": 60.0,
            "_meta": {"stale": False, "prix_asof": b[-1]["d"], "suspendu": False}}


def test_une_moyenne_a_cheval_sur_la_reprise_n_est_ni_publiee_ni_notee():
    b = _serie()
    assert sb.moyennes_apres_reprise("CMT", b, 1.0, 2.0, 3.0) == (1.0, 2.0, None)
    assert sb.moyennes_apres_reprise("CMT", _serie(apres=30), 1.0, 2.0, 3.0) == (1.0, None, None)
    assert sb.moyennes_apres_reprise("CMT", _serie(apres=200), 1.0, 2.0, 3.0) == (1.0, 2.0, 3.0)
    mm = sb.score_titre_bvc(_rec(b), b)["facteurs"]["moyennes_mobiles"]
    assert mm["poids"] == 25 and mm["points"] == 25
    assert "MM200 indisponible" in mm["mesure"] and "reprise du 16/09/2026 (69 séances)" in mm["mesure"]
    assert mm["apres_reprise"]["moyennes"] == ["MM200"]
    assert "rupture" not in mm


def test_controle_negatif_un_titre_sans_reference_neuve_garde_ses_moyennes():
    b = _serie()
    for sym in ("ATW", "MNG"):
        assert sb.moyennes_apres_reprise(sym, b, 1.0, 2.0, 3.0) == (1.0, 2.0, 3.0)
        mm = sb.score_titre_bvc(_rec(b, sym), b)["facteurs"]["moyennes_mobiles"]
        assert mm["poids"] == 35 and "apres_reprise" not in mm


def test_le_moteur_publie_la_meme_abstention_que_le_score():
    src = (RACINE / "update_data.py").read_text(encoding="utf-8")
    i = src.index("ma20, ma50, ma200 = moyennes_apres_reprise(")
    assert src.index("rsi = ma20 = ma50 = h90 = l90 = ma200 = None") < i < src.index('"ma200":  round(ma200, 2)')


def test_le_graphique_ne_trace_pas_de_moyenne_a_cheval():
    from bvc_config import SUSPENSIONS
    from pipeline.seance import suspensions_publiees
    assert suspensions_publiees(SUSPENSIONS["CMT"], [])[0]["reference_neuve"] == 2217.0
    assert all("reference_neuve" not in p for p in suspensions_publiees(SUSPENSIONS["MNG"], []))
    # 29/12/2026 : la moyenne inclut la séance du jour, sa fenêtre commence à i-p+1.
    # tests/test_courbes_egales_fiche.py exécute ce code sur la cote.
    assert "k0>0&&i>=k0&&i-p+1<k0?null:x" in ECRAN


def test_le_classement_dit_la_couverture_et_plus_la_rupture():
    assert "couv. ${s.couverture_pct} %" in ECRAN
    assert "⚠ rupture" not in ECRAN
    assert "pas encore assez de séances depuis la reprise du" in ECRAN
