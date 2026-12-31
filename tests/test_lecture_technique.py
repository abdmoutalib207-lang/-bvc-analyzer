"""Lot 6, lecture : bulles, couleurs, phrase de synthèse, replis (31/12/2026).

La phrase est REFAITE ici depuis data.json, sans relire le code de l'écran, puis
comparée au texte rendu pour chaque titre.
"""
import itertools
import re
from pathlib import Path

import pytest

from test_glossaire import _glossaire
from test_titres_peu_echanges_a_l_ecran import INDEX, _muet, _rendre, ecran, titres  # noqa: F401

RACINE = Path(__file__).resolve().parent.parent
SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
FIN = "Une description, pas une prévision."


def _liste(n):
    return " et ".join([", ".join(map(str, n[:-1])), str(n[-1])]) if len(n) > 1 else str(n[0])


def _attendu(t):
    """Les quatre faits de la phrase, depuis les chiffres publiés."""
    p, cours, morceaux = [], t.get("price"), []
    moy = [(n, t.get(f"ma{n}")) for n in (20, 50, 200)] if cours else []
    moy = [(n, m) for n, m in moy if m]
    for mot, f in (("au-dessus", lambda m: cours > m), ("au-dessous", lambda m: cours < m),
                   ("au niveau", lambda m: cours == m)):
        n = [k for k, m in moy if f(m)]
        if n:
            nom = ("celles" if len(n) > 1 else "celle") if morceaux else ("ses moyennes" if len(n) > 1 else "sa moyenne")
            morceaux.append(f"{mot} de {nom} de {_liste(n)} séances")
    if morceaux:
        p.append("cours " + ", ".join(morceaux))
    v = t.get("rsi")
    if v is not None:
        p.append(("RSI à", v, "au-dessus de 70" if v > 70 else "sous 30" if v < 30 else "entre 30 et 70"))
    m, s = t.get("macd"), t.get("macd_signal")
    if m is not None and s is not None:
        p.append("MACD " + ("au-dessus de" if m > s else "au-dessous de" if m < s else "égal à") + " sa moyenne")
    a = t.get("adx")
    if a is not None:
        sens = "" if t["adx_pdi"] == t["adx_mdi"] else " à la hausse" if t["adx_pdi"] > t["adx_mdi"] else " à la baisse"
        p.append("pas de tendance nette" if a <= 20 else
                 ("tendance forte" if a > 40 else "tendance" if a > 25 else "tendance faible") + sens)
    return p


def test_la_phrase_de_synthese_est_exacte_sur_tous_les_titres(titres, ecran):  # noqa: F811
    lus = 0
    for t in titres:
        x, p = ecran[t["symbol"]], _attendu(t)
        if _muet(t) or not p:
            assert FIN not in x, t["symbol"]          # aucune lecture sur un titre non lisible
            continue
        phrase = re.search(r"Techniques (Au \d\d/\d\d : .*?\.) .*?" + re.escape(FIN), x)
        assert phrase, (t["symbol"], x[:300])
        morceaux = phrase[1].split(" : ", 1)[1].rstrip(".").split(" ; ")
        assert len(morceaux) == len(p), (t["symbol"], morceaux, p)
        for dit, vrai in zip(morceaux, p):
            if isinstance(vrai, tuple):
                r = re.fullmatch(r"RSI à (\d+), (.+)", dit)
                assert r and abs(int(r[1]) - vrai[1]) <= 0.5001 and r[2] == vrai[2], (t["symbol"], dit, vrai)
            else:
                assert dit == vrai, (t["symbol"], dit, vrai)
        der = t["echanges_60"]["dernier"]
        assert phrase[1].startswith(f"Au {der[8:10]}/{der[5:7]} :"), t["symbol"]
        lus += 1
    assert lus >= 30


def test_un_titre_a_l_egalite_ou_sans_moyenne_longue(titres):  # noqa: F811
    t = next(t for t in titres if not _muet(t) and t.get("ma200") and t.get("adx"))
    egal = _rendre([{**t, "ma20": t["price"], "ma50": t["price"] * 2, "ma200": None}])[t["symbol"]]
    assert "cours au-dessous de sa moyenne de 50 séances, au niveau de celle de 20 séances ;" in egal
    assert "200 séances" not in egal.split(FIN)[0]


def test_aucun_mot_d_action_dans_le_bloc(ecran):  # noqa: F811
    # « début » : un ADX de 20 à 25 peut baisser (HPS, Sonasid, Salafin, Vicenne au 30/12/2026).
    mots = re.compile(r"début de tendance|achet|achat|vend|vente|évite|surveill|haussier|baissier|surachet|\brange\b|émergente", re.I)
    assert {k: mots.findall(x) for k, x in ecran.items() if x and mots.search(x)} == {}


def test_bollinger_et_adx_nomment_leurs_chiffres(titres, ecran):  # noqa: F811
    for t in titres:
        x = ecran[t["symbol"]]
        if t.get("bb_upper") is not None:
            assert re.search(r"Bollinger [\d\s,]+ haute [\d\s,]+ basse", x), t["symbol"]
        if t.get("adx_pdi") is not None and t.get("adx") is not None:
            # À la moitié près : 8,5 s'écrit 9 à l'écran et 8 en Python. Ce test a isolé CTM à tort (31/12/2026).
            r = re.search(r"\+DI (\d+) · −DI (\d+)", x)
            assert r and abs(int(r[1]) - t["adx_pdi"]) <= 0.5001 and abs(int(r[2]) - t["adx_mdi"]) <= 0.5001, t["symbol"]


# ── Une couleur par calque ───────────────────────────────────────────────────

def _palette():
    bloc = re.search(r"const COUL=\{(.*?)\};", SRC)[1].replace("FIG_COUL", re.search(r'FIG_COUL=("#\w+")', SRC)[1])
    d = dict(re.findall(r'(\w+):"(#[0-9a-f]{6})"', bloc))
    d["sr"] = re.search(r'const SR_COUL="(#[0-9a-f]{6})"', SRC)[1]
    return d


def _oklab(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    r, g, b = (c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in (r, g, b))
    m = (.4122214708 * r + .5363325363 * g + .0514459929 * b, .2119034982 * r + .6806995451 * g + .1073969566 * b,
         .0883024619 * r + .2817188376 * g + .6299787005 * b)
    x, y, z = (c ** (1 / 3) for c in m)
    return (.2104542553 * x + .793617785 * y - .0040720468 * z, 1.9779984951 * x - 2.428592205 * y + .4505937099 * z,
            .0259040371 * x + .7827717662 * y - .808675766 * z)


def _ecart(a, b):
    return 100 * sum((p - q) ** 2 for p, q in zip(_oklab(a), _oklab(b))) ** .5


def test_neuf_calques_neuf_couleurs_qui_se_distinguent():
    """MA20 et TEND partageaient un bleu, MA50 et FIG un violet, BB et FIB un jaune."""
    p = _palette()
    assert set(p) == {"ma20", "ma50", "ma200", "bb", "ichi", "sr", "fib", "fig", "tend"}
    proches = {(a, b): round(_ecart(p[a], p[b]), 1) for a, b in itertools.combinations(p, 2) if _ecart(p[a], p[b]) < 13}
    assert proches == {}
    assert _ecart("#4db8ff", "#66b0ff") < 5          # MA20 et Kijun, avant : le contrôle les voit
    # Le vert et le rouge restent au sens d'une variation de cours.
    assert min(_ecart(c, s) for c in p.values() for s in ("#00e5a0", "#ff4f5a")) > 10


def test_boutons_et_traces_lisent_la_meme_palette():
    i = SRC.index('<div className="barre-graphe"')
    barre = SRC[i:SRC.index("{showFib&&(", i)]
    for bouton, coul in (("MA20", "COUL.ma20"), ("MA50", "COUL.ma50"), ("MA200", "COUL.ma200"), ("BB", "COUL.bb"),
                         ("ICHI", "COUL.ichi"), ("FIB", "COUL.fib"), ("FIG", "COUL.fig"), ("TEND", "COUL.tend"),
                         ("S/R", "SR_COUL")):
        assert re.search(r"c=\{" + re.escape(coul) + r"\} [^\n]*>" + re.escape(bouton) + "</Btn>", barre), bouton
    for trace in ("20:COUL.ma20,50:COUL.ma50,200:COUL.ma200", "trace(FIB_RETRACEMENTS,COUL.fib", "trace(FIB_EXTENSIONS,COUL.fib",
                  "const c=COUL.tend", "const c=FIG_COUL"):
        assert SRC.count(trace) == 1, trace
    assert SRC.count("ligne({color:COUL.bb") == 2 and SRC.count("ligne({color:COUL.ichi") == 2


# ── Replis et bulles ─────────────────────────────────────────────────────────

def test_les_calques_rares_sont_replies_mais_jamais_allumes_sans_bouton():
    i = SRC.index("{raresVus&&<>")
    repli = SRC[i:SRC.index("</>}", i)]
    assert re.findall(r">(\w+)</Btn>", repli) == ["ICHI", "FIB", "FIG", "TEND", "GAP"]
    assert "const raresVus=rares||showIchi||showFib||showFig||showTend||showGap;" in SRC


def test_la_bulle_passe_devant_le_plein_ecran():
    bulle = int(re.search(r'className="infobulle"[\s\S]{0,160}?zIndex:(\d+)', SRC)[1])
    plein = int(re.search(r"const PleinEcran=[\s\S]{0,700}?zIndex:(\d+)", SRC)[1])
    assert bulle > plein


def test_la_legende_ne_nomme_que_ce_qui_est_trace_et_ouvre_une_bulle():
    i = SRC.index("const LegendeCalques=")
    leg = SRC[i:SRC.index("const StockChart=", i)]
    assert ".filter(x=>on[x[0]])" in leg
    ids = set(re.findall(r'\["\w+","[─╌┈]+","(\w+)"', leg)) | set(re.findall(r'<Terme id="(\w+)"', leg))
    assert ids == {"mm", "bollinger", "ichimoku", "sr", "fib", "figures", "tend", "gap"} and ids <= set(_glossaire(SRC))
    assert "FIG figure" not in INDEX and "TEND oblique" not in INDEX


@pytest.mark.parametrize("fichier", ["terminal.src.html", "index.html", "pipeline/redaction.py"])
def test_la_liste_du_jour_dit_ce_qu_elle_contient(fichier):
    """« Critères remplis » ne disait pas lesquels, et se lisait comme une sélection."""
    assert "ritères remplis" not in (RACINE / fichier).read_text(encoding="utf-8")


def test_la_marge_a_droite_ne_mange_pas_une_courte_periode():
    """5J n'occupait qu'un tiers du cadre : la marge suit le nombre de séances, 8 au plus."""
    f = re.search(r"to:n-0\.5\+(Math\.min\(TV_MARGE_DROITE,Math\.ceil\(\(n-Math\.max\(0,depuis\)\)/6\)\))\}", SRC)
    assert f
    import subprocess
    out = subprocess.run(["node", "-p", f"[1,5,22,65,900].map(n=>{{const TV_MARGE_DROITE=8,depuis=0;return {f[1]}}}).join()"],
                         capture_output=True, text=True, check=True).stdout.strip()
    assert out == "1,1,4,8,8"
