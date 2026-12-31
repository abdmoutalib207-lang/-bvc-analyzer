"""Un RSI par usage, chacun daté (audit du 20/12/2026).

Constat mesuré : sur Dari Couspate, la fiche montrait 32,3 (RSI du jour, jauge,
classement, export) et 41,7 (RSI de la semaine close, détail du Score BVC),
sans date ni l'un ni l'autre. Décision du 20/12 (troisième voie) : le RSI du
jour est daté partout, et le détail du score dit que son RSI est celui de la
semaine close. Le score n'est pas modifié (R8).
"""
from pathlib import Path

SRC = (Path(__file__).resolve().parent.parent / "terminal.src.html").read_text(encoding="utf-8")


def test_jauge_datee():
    assert "const RSIGauge=({value,asof,muet})=>" in SRC
    assert "<RSIGauge value={rsiVal} asof={meta(r).asof} muet={muet}/>" in SRC


def test_ligne_graphique_datee():
    assert 'RSI{meta(r).asof?` au ${jjmm(meta(r).asof)}`:""}{"\\u00a0: "}' in SRC


def test_classement_date_le_rsi():
    assert '{h==="RSI"&&seanceRSI&&' in SRC


def test_export_porte_les_deux_dates():
    assert '"RSI_JOUR","DATE_RSI","SCORE_BVC","SEMAINE_SCORE_BVC"' in SRC
    assert 'meta(r).asof||"",v==null?"":String(v),(s.semaine||{}).fin||""' in SRC


def test_detail_du_score_nomme_son_rsi():
    assert "RSI de la semaine close (${jjmm(s.semaine.fin)}), utilisé par le score" in SRC
