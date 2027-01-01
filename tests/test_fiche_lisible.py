"""Fiche lisible (14/10/2026) : l'explication affichée ne lit QUE ce que le
moteur publie, et le détail de la confiance recoupe son total."""
import json
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
JS = (RACINE / "fiche_essentiel.js").read_text(encoding="utf-8")


def test_les_replis_sont_au_toucher_et_dans_la_fiche():
    # 06/11/2026 : « Pourquoi cette note ? » (décomposition de la note v5.3)
    # quitte la fiche avec la note v5.3 ; la composition du Score BVC et les
    # mesures bancaires, en données, la remplacent.
    for x in ("feH(ScoreBVC, { s: r.score_bvc, conf: m.conf, muet: techniqueMuette(r), sansValeur: true })", "<IndicateursMetier sym={r.symbol||r.ticker}/>",
              "feH(DetailConfiance, { r })", "<details className=\"repli\""):
        assert x in SRC + JS, x
    assert "note_fond:t.note_fond" in SRC          # le champ traverse la fusion


def test_les_garanties_recoupent_la_confiance():
    d = json.loads((RACINE / "data.json").read_text(encoding="utf-8"))
    t = d["tickers"]
    t = t if isinstance(t, list) else list(t.values())
    avec = [x for x in t if isinstance((x.get("_meta") or {}).get("garanties"), list)]
    if not avec:
        pytest.skip("data.json produit avant la publication des garanties")
    for x in avec:
        m = x["_meta"]
        assert len(m["garanties"]) == 5
        # Les plafonds (sans comptes, ISIN, note incalculable, liquidité) ne
        # peuvent que BAISSER la confiance sous le nombre de garanties remplies.
        assert m["confidence"] <= sum(g["ok"] for g in m["garanties"]), x.get("symbol")


def test_les_ratios_ont_un_info_au_toucher():
    # 25/12/2026 : les ratios s'expliquent dans leur ligne (FeLigne) ; reste la rentabilité sur 12 mois.
    assert SRC.count("<InfoCellule texte=") == 1
    assert "explRatio(cle, r, price)" in JS and '"aria-expanded": o' in JS
    assert 'cursor:"help"}}>\n                  <div style={{fontSize:8' not in SRC
    for champ in ("bpa_12m:t.bpa_12m", "div_dh:t.div_dh"):  # l'explication lit des champs fusionnés
        assert champ in SRC, champ


def test_favoris_changements_sur_donnees_chargees():
    assert "<ChangementsFavoris rows={rows} fav={fav}" in SRC
    # l'instantané n'est pris que sur les données chargées (avec _meta)
    assert "const charges=suivis.length>0&&suivis.every(r=>r._meta);" in SRC
    assert '},[charges,cle]);' in SRC


def test_sous_la_note_couverture_reserve_liquidite():
    assert "feH(ResumeNote, { r })" in JS
    assert "du poids de la grille" in SRC              # pas « des critères »
    assert "Fiabilité des données" in SRC
    assert 'titre="Confiance' not in SRC and "`Confiance ${" not in SRC


def test_essais_et_indicateurs_geles_replies_en_analyse_avancee():
    i = SRC.index('<details className="avance carte"')
    j = SRC.index("</details>", i)
    assert "<SignauxTechniques r={r}/>" in SRC[i:j]
    # 28/10/2026 : la carte NLP gelée est retirée avec le corpus.
    assert "{/* NLP */}" not in SRC and "Smart Sentiment" not in SRC
    # 06/11/2026 : la note par métier, mise « en comparaison » avec la note
    # v5.3, n'a plus de note à laquelle se comparer : elle quitte la fiche
    # (le moteur la publie toujours, `note_fond_metier`).
    assert '<Repli titre="Analyse avancée — note par métier' not in SRC and "<NoteFond" not in SRC


def test_la_reserve_des_commissaires_se_coupe_sur_telephone():
    """24/12/2026 : le nom de fichier cité par Med Paper élargissait la fiche à 490 px sur 390."""
    assert "Réserve des commissaires aux comptes" in JS and 'className: "fe-avis"' in JS
    assert "overflow-wrap:anywhere" in SRC[SRC.index(".fe-avis{"):].split("}")[0]
