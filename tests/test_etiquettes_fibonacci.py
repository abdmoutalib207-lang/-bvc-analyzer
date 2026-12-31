"""FIB et S/R : une seule étiquette par niveau, sur l'axe des prix (relevé sur iPhone, BCP, 31/12/2026)."""
import json
import re
import subprocess
from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / "terminal.src.html").read_text(encoding="utf-8")


def _node(expr):
    fmt = re.search(r"const fmtPrixFR=.*", SRC)[0]
    bloc = SRC[SRC.index("const texteFib="):SRC.index("const creerEtiquettesAxe=")]
    out = subprocess.run(["node", "-e", f"{fmt}\n{bloc}\nconsole.log(JSON.stringify({expr}))"],
                         capture_output=True, text=True, check=True, timeout=30).stdout
    return json.loads(out)


def test_le_calque_fib_ne_pose_aucune_etiquette_double():
    i = SRC.index("    if(showFib){")
    bloc = SRC[i:SRC.index("x.etiqAxe.poser(etiq", i)]
    lignes = re.findall(r"createPriceLine\(\{[^}]*\}", bloc)
    assert len(lignes) == 2
    assert all("axisLabelVisible:false" in l and "title" not in l for l in lignes)
    assert bloc.count("etiq.push(") == 2      # les niveaux, et le point 1 posé au doigt


def test_le_calque_sr_ne_pose_aucune_etiquette_double():
    """S/R est allumé à l'ouverture : son nom couvrait les dernières bougies de toutes les fiches."""
    bloc = SRC[SRC.index("const srData=(showSR&&sr)"):SRC.index("    if(showFib){")]
    assert '[["S",srData.sup],["R",srData.res]]' in bloc
    assert bloc.count("createPriceLine(") == bloc.count("axisLabelVisible:false") == 1 and "title" not in bloc
    assert "etiq.push({prix:L.niveau,texte:`${cote} ${fmtPrixFR(L.niveau)}`,fond:SR_COUL})" in bloc
    # Même liste que FIB : allumés ensemble, leurs étiquettes s'écartent. Plus aucun titre posé sur les bougies.
    assert SRC.count("x.etiqAxe.poser(etiq") == 1 and not re.search(r"createPriceLine\(\{[^}]*title:", SRC)


def test_texte_prix_puis_niveau():
    t = [x.replace("\u202f", " ").replace("\xa0", " ") for x in
         _node("[texteFib(.618,304.16),texteFib(0,230),texteFib(1,3090.5),texteFib(.236,10147.48)]")]
    assert t == ["304,16 · 0,618", "230,00 · 0", "3 090,5 · 1", "10 147 · 0,236"]


def test_aucune_etiquette_ne_couvre_celle_du_cours_ni_sa_voisine():
    cas = [([10, 60, 100, 104, 107, 300], 103), ([100, 101, 102, 103], 101), ([5, 6, 7], None), ([50, None, 52], 51)]
    for ys, cours in cas:
        out = _node(f"rangerEtiquettes({json.dumps(ys)},{json.dumps(cours)})")
        vus = sorted([y for y in out if y is not None] + ([cours] if cours is not None else []))
        assert all(b - a >= 18 for a, b in zip(vus, vus[1:])), (ys, cours, out)
        assert [y is None for y in out] == [y is None for y in ys]
        rang = [o for _, o in sorted((y, o) for y, o in zip(ys, out) if y is not None)]
        assert rang == sorted(rang)          # l'ordre des prix est gardé


def test_la_vue_garde_ses_seances_quand_l_axe_s_elargit():
    """Sans le verrou, Maroc Telecom en TOUT perdait ses 25 dernières séances (mesuré le 31/12/2026)."""
    assert SRC.count("minBarSpacing:.1,lockVisibleTimeRangeOnResize:true") == 2      # le cours et le MACD
    assert 'bas.priceScale("right").applyOptions({minimumWidth:cadre.priceScale("right").width()})' in SRC
    assert SRC.count("minBarSpacing:.1") == 2   # TOUT tient sur un téléphone
