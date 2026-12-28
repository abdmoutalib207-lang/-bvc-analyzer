"""Radar : un titre d'actualité est du texte, jamais du code (28/12/2026).

`radar.html` écrivait le titre, le résumé, la source et l'adresse des articles
tels que reçus de sites tiers. Un titre contenant « <img onerror=…> » se serait
exécuté chez chaque lecteur. Ces tests ouvrent la page avec un article piégé.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
NODE = shutil.which("node")
PIEGE = '<img src=x onerror="alert(1)"><script>alert(2)</script>'

# Un faux navigateur : juste de quoi exécuter la page et relire ce qu'elle écrit.
_NAVIGATEUR = """
const els={};const el=()=>({innerHTML:"",textContent:"",style:{},classList:{add(){}},dataset:{},addEventListener(){}});
const document={getElementById:i=>els[i]||(els[i]=el()),addEventListener(){},createElement:el,body:{}};
const location={pathname:"/"},navigator={};
const D=JSON.parse(require("fs").readFileSync(0,"utf8"));
const fetch=u=>Promise.resolve({ok:true,json:()=>Promise.resolve(/^news/.test(u)?D.news:D.data)});
"""


def _ouvrir(articles, tickers=(), recherche=""):
    page = (RACINE / "radar.html").read_text(encoding="utf-8")
    scripts = re.findall(r"<script>([\s\S]*?)</script>", page)
    assert len(scripts) == 1
    suite = f"recherche={json.dumps(recherche)};fenetre=0;dessiner();"
    prog = (_NAVIGATEUR + scripts[0] + f"\nsetTimeout(()=>{{{suite}console.log(JSON.stringify(els))}},20);")
    entree = json.dumps({"news": {"articles": articles}, "data": {"tickers": list(tickers)}})
    r = subprocess.run([NODE, "-e", prog], input=entree, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return {k: v["innerHTML"] for k, v in json.loads(r.stdout).items()}


def _article(**k):
    return {"id": "a", "title": "Résultats de Cosumar", "summary": "Le sucrier publie.", "source": "AMMC",
            "url": "https://www.ammc.ma/x.pdf", "category": "bvc", "tickers": [],
            "date": datetime.now(timezone.utc).isoformat(), **k}


@pytest.mark.skipif(NODE is None, reason="Node absent")
def test_un_article_piege_s_affiche_comme_du_texte():
    ecrit = _ouvrir([_article(title="Titre " + PIEGE, summary="Résumé " + PIEGE, source="Source " + PIEGE,
                              category=PIEGE, tickers=[PIEGE])],
                    [{"price": 1, "chg": 0, "symbol": PIEGE}])
    tout = "".join(ecrit.values())
    assert "Titre &lt;img" in ecrit["liste"] and "Résumé &lt;img" in ecrit["liste"] and "Source &lt;img" in ecrit["liste"]
    assert "<img" not in tout and "<script" not in tout


@pytest.mark.skipif(NODE is None, reason="Node absent")
@pytest.mark.parametrize("url", ["javascript:alert(1)", " JaVaScRiPt:alert(1)", "data:text/html,<b>x</b>",
                                 "//site.example/x", "", None])
def test_seule_une_adresse_http_devient_un_lien(url):
    ecrit = _ouvrir([_article(id="b", url=url, title="Article à l'adresse douteuse"), _article()])
    assert re.findall(r'<a class="corps" href="([^"]*)"', ecrit["liste"]) == ["https://www.ammc.ma/x.pdf"]


@pytest.mark.skipif(NODE is None, reason="Node absent")
def test_une_adresse_ne_sort_pas_de_son_attribut():
    ecrit = _ouvrir([_article(url='https://site.example/"onmouseover="alert(1)')])
    assert '"onmouseover=' not in ecrit["liste"] and "&quot;onmouseover=" in ecrit["liste"]


@pytest.mark.skipif(NODE is None, reason="Node absent")
def test_les_accents_et_apostrophes_se_lisent_toujours():
    ecrit = _ouvrir([_article(title="L'IPO & la dette : « déjà » 5 < 6")])
    assert "L&#39;IPO &amp; la dette : « déjà » 5 &lt; 6" in ecrit["liste"]


@pytest.mark.skipif(NODE is None, reason="Node absent")
def test_la_recherche_sans_resultat_est_du_texte():
    assert "<img" not in _ouvrir([_article()], recherche=PIEGE)["liste"]


def test_le_collecteur_ecarte_les_adresses_douteuses():
    from pipeline import fetch_news as N
    assert N._adresse_sure({"url": "https://www.ammc.ma/a%20b.pdf"}) and N._adresse_sure({"url": "HTTP://x.ma/a"})
    for u in ("javascript:alert(1)", "data:text/html,x", "", None, "ftp://x.ma/a"):
        assert not N._adresse_sure({"url": u}), u


def test_le_terminal_n_ouvre_que_des_adresses_http():
    src = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    assert "href={a.url}" not in src and src.count("href={lienSur(a.url)}") == 3
