"""Un titre dont la technique n'est pas lisible ne reçoit aucun mot de lecture.

29/12/2026, lot 2 des indicateurs techniques. Auto Nejma, 3 séances échangées
sur 60, affichait « ADX 54 — tendance forte ▲ », « zone haute » et « AU-DESSUS
DE 70 ». Le moteur savait que la technique n'était pas lisible
(`technique_neutralise`) ; l'écran ne le disait que dans un bloc replié.

On EXÉCUTE ici la fiche publiée (index.html, composant Detail) sur tous les
titres de data.json, avec un React réduit, et on lit son texte.
"""
import json
import re
import shutil
import subprocess
from datetime import date, timedelta
from pathlib import Path

import pytest

from bvc_config import SEUIL_LIQUIDITE_DH, SEUIL_LISIBLE_DH, SEUIL_NON_LISIBLE_DH
from pipeline.risque import calendrier_seances
from pipeline.technique_fiable import SEUIL_DH, echanges_recents, technique_non_fiable
from pipeline.volumes_lisibles import obv_recent, volumes_ecartes

RACINE = Path(__file__).resolve().parent.parent
INDEX = (RACINE / "index.html").read_text(encoding="utf-8")
SOURCE = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
TITRES = json.loads((RACINE / "data.json").read_text(encoding="utf-8"))["tickers"]
# Les mots de lecture des tuiles MACD, stochastique, ADX et de la jauge RSI.
LECTURE = re.compile(r"tendance|émergente|\brange\b|sa moyenne|zone haute|zone basse|neutre"
                     r"|AU-DESSUS DE 70|SOUS 30|ENTRE 30 ET 70|[▲▼]", re.I)

RENDU = r"""
const fs=require("fs"),vm=require("vm");const {code,titres}=JSON.parse(fs.readFileSync(0,"utf8"));
const rien=()=>{};const el=()=>new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>"":k==="matches"?false:k==="length"?0:el(),apply:()=>el(),set:()=>true});
const React={createElement:(type,props,...c)=>({type,props:{...(props||{}),children:c.length>1?c:c[0]}}),Fragment:"F",
 useState:i=>[typeof i==="function"?i():i,rien],useEffect:rien,useLayoutEffect:rien,useMemo:f=>f(),useCallback:f=>f,useRef:i=>({current:i}),
 useReducer:(f,i)=>[i,rien],useContext:c=>c&&c.v,createContext:v=>({v,Provider:"F"}),memo:c=>c,forwardRef:c=>c,Component:class{constructor(p){this.props=p}},PureComponent:class{constructor(p){this.props=p}},useId:()=>"x",useSyncExternalStore:(a,b)=>b()};
const c={React,ReactDOM:{createRoot:()=>({render:rien}),render:rien,createPortal:()=>null},document:el(),navigator:{userAgent:"",language:"fr"},location:{hash:"",search:"",href:"http://x/",pathname:"/"},
 localStorage:{getItem:()=>null,setItem:rien,removeItem:rien},sessionStorage:{getItem:()=>null,setItem:rien},matchMedia:()=>({matches:false,addEventListener:rien,removeEventListener:rien,addListener:rien}),
 addEventListener:rien,removeEventListener:rien,history:{replaceState:rien,pushState:rien},fetch:()=>new Promise(rien),setTimeout:rien,setInterval:rien,clearTimeout:rien,clearInterval:rien,requestAnimationFrame:rien,
 console:{log:rien,warn:rien,error:rien,info:rien},URL,URLSearchParams,Intl,innerWidth:1440,innerHeight:900,LightweightCharts:el(),ApexCharts:el(),IntersectionObserver:el(),ResizeObserver:el(),MutationObserver:el(),getComputedStyle:()=>el()};
c.window=c;c.globalThis=c;c.self=c;vm.createContext(c);
for(const x of code)vm.runInContext(x,c);
const Detail=vm.runInContext("Detail",c);
const carte=n=>{let t=null;const v=x=>{if(t||x==null||typeof x!=="object")return;if(Array.isArray(x))return x.forEach(v);
  if(/\bcarte\b/.test((x.props||{}).className||"")&&/^Indicateurs Techniques/.test(texte(x))){t=x;return;}
  if(typeof x.type==="function"&&x.type.name==="Pli")return v(x.props.children);v((x.props||{}).children);};v(n);return t;};
const texte=x=>{if(x==null||x===false||x===true)return"";if(typeof x!=="object")return String(x);if(Array.isArray(x))return x.map(texte).join(" ");
  const T=x.type;if(typeof T==="function"){if(T.prototype&&T.prototype.render)return texte(new T(x.props).render());return texte(T(x.props));}return texte((x.props||{}).children);};
const out={};for(const r of titres){const n=Detail({rows:titres,sel:r.symbol,setSel:rien});const k=carte(n);out[r.symbol]=k?texte(k).replace(/\s+/g," ").trim():null;}
process.stdout.write(JSON.stringify(out));
"""


def _codes():
    """Les scripts de la page, dans son ordre : fichiers locaux puis bloc compilé."""
    codes = []
    for attrs, corps in re.findall(r"<script([^>]*)>([\s\S]*?)</script>", INDEX):
        src = re.search(r'src="([^"]+)"', attrs)
        if src:
            f = RACINE / src.group(1).split("?")[0]
            if not src.group(1).startswith("http") and f.exists() and "vendor" not in src.group(1):
                codes.append(f.read_text(encoding="utf-8"))
        elif "json" not in attrs:
            codes.append(corps)
    return codes


def _rendre(titres, codes=None):
    if not shutil.which("node"):                    # pragma: no cover
        pytest.skip("node absent de cette machine")
    p = subprocess.run(["node", "-e", RENDU], capture_output=True, text=True, timeout=120,
                       input=json.dumps({"code": codes or _codes(), "titres": titres}))
    assert p.returncode == 0, p.stderr[-1500:]
    return json.loads(p.stdout)


@pytest.fixture(scope="module")
def titres():
    """data.json, complété de `echanges_60` et `obv_20` si le moteur n'a pas encore tourné."""
    series = {}
    for t in TITRES:
        f = RACINE / "pipeline" / "candles" / f"{t['symbol']}.json"
        b = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        series[t["symbol"]] = b if isinstance(b, list) else []
    cal = calendrier_seances(series)

    def neutralise(t):
        """Seuil, puis bande, changés le 29/12/2026 : un bloc publié avec l'ancienne
        règle est recalculé ; sans effet après un passage du moteur."""
        b = series[t["symbol"]]
        return technique_non_fiable(b) if len(b) >= 20 else t.get("technique_neutralise")

    return [{**t, "technique_neutralise": neutralise(t), "echanges_60": t.get("echanges_60") or echanges_recents(series[t["symbol"]], cal),
             "obv_20": t["obv_20"] if "obv_20" in t else obv_recent(
                 t["symbol"], series[t["symbol"]], cal, volumes_ecartes(t["symbol"], series[t["symbol"]]))}
            for t in TITRES]


@pytest.fixture(scope="module")
def ecran(titres):
    return _rendre(titres)


def _muet(t):
    return bool(t.get("technique_neutralise") or (t.get("_meta") or {}).get("suspendu"))


def _sans_phrase(texte):
    """Le bloc sans sa phrase de tête, qui peut dire « titre » ou une date."""
    return re.sub(r"^Indicateurs Techniques .*?(donnés sans lecture\.|n'est calculé\.)", "", texte)


def _defauts(titres, ecran):
    return {t["symbol"]: LECTURE.findall(_sans_phrase(ecran[t["symbol"]]))
            for t in titres if _muet(t) and LECTURE.search(_sans_phrase(ecran[t["symbol"]]))}


def test_le_bloc_technique_est_lu_sur_tous_les_titres(titres, ecran):
    assert len(titres) >= 80 and all(ecran[t["symbol"]] for t in titres)
    assert sum(_muet(t) for t in titres) >= 10       # sinon le contrôle ne contrôle rien


def test_aucun_titre_non_lisible_ne_montre_un_mot_de_lecture(titres, ecran):
    assert _defauts(titres, ecran) == {}
    assert not [t["symbol"] for t in titres if _muet(t) and "tendance" in ecran[t["symbol"]].lower()]


def test_un_titre_lisible_garde_ses_mots(titres, ecran):
    lisibles = [t for t in titres if not _muet(t) and t.get("adx") and t.get("rsi")]
    assert lisibles and all(LECTURE.search(ecran[t["symbol"]]) for t in lisibles)


def test_la_phrase_dit_le_motif_et_ce_qui_l_explique(titres, ecran):
    """Le montant médian et le seuil quand c'est le montant ; les séances
    échangées quand il en manque plus d'une sur six. « Peu liquide, 60 séances
    échangées sur 60 » se lisait comme une contradiction (contrôle du 29/12)."""
    vus = {"montant": 0, "seances": 0}
    for t in titres:
        neu, e, x = t.get("technique_neutralise"), t["echanges_60"], ecran[t["symbol"]]
        if not neu:
            assert "non lisibles" not in x, t["symbol"]
            continue
        assert neu["motif"].lower() in x.lower(), t["symbol"]
        court = neu["motif"].startswith(("historique", "aucune"))
        montant = re.search(r"Environ ([\d ]+) DH par séance échangée \(médiane\), "
                            r"(sous le seuil de 90 000 DH|il en faut 110 000 DH pour redevenir lisible)", x)
        assert bool(montant) == ("peu liquide" in neu["motif"]), (t["symbol"], x[:250])
        if montant:
            dit, vrai = int(montant[1].replace(" ", "")), neu["montant_median_dh"]
            assert ("90 000" in montant[2]) == (vrai < SEUIL_NON_LISIBLE_DH)
            assert dit < (90_000 if vrai < SEUIL_NON_LISIBLE_DH else 110_000)
            assert abs(dit - vrai) <= max(1000 if vrai >= 1e4 else 50, 5), (t["symbol"], dit, vrai)
            vus["montant"] += 1
        rare = not court and e["n"] * 6 < e["sur"] * 5
        s60 = re.search(r"(\d+) séances? échangées? sur les (\d+) dernières", x)
        assert bool(s60) == rare, (t["symbol"], e, x[:250])
        if s60:
            assert (int(s60[1]), int(s60[2])) == (e["n"], e["sur"]), t["symbol"]
            vus["seances"] += 1
    assert vus["montant"] >= 10 and vus["seances"] >= 5


def test_le_seuil_de_l_ecran_est_celui_du_moteur(titres):
    assert SEUIL_DH == SEUIL_LIQUIDITE_DH == 100_000
    assert "const SEUIL_LIQUIDE_DH=__SEUIL_LIQUIDITE_DH__," in SOURCE       # écrit à la compilation
    assert re.search(rf"const SEUIL_LIQUIDE_DH = {SEUIL_DH},\s*LISIBLE_DH = {SEUIL_LISIBLE_DH},"
                     rf"\s*NON_LISIBLE_DH = {SEUIL_NON_LISIBLE_DH};", INDEX)
    assert not re.search(r"__SEUIL\w*_DH__", INDEX)
    # Juste sous une borne : l'arrondi ne doit pas écrire « 90 000, sous 90 000 ».
    t = next(t for t in titres if "peu liquide" in (t.get("technique_neutralise") or {}).get("motif", ""))
    for borne, dit in ((SEUIL_NON_LISIBLE_DH, "89 000"), (SEUIL_LISIBLE_DH, "109 000")):
        t = {**t, "technique_neutralise": {**t["technique_neutralise"], "motif": "peu liquide", "montant_median_dh": borne - 1}}
        assert f"Environ {dit} DH" in _rendre([t])[t["symbol"]]


def _fiche_a(titre, *montants):
    """La fiche d'un titre qui échange 20 séances à chaque montant, moteur puis écran."""
    b = [{"d": str(date(2026, 1, 1) + timedelta(days=i)), "o": 100.0, "h": 102.0, "l": 98.0, "c": 100.0, "v": m / 100}
         for i, m in enumerate(m for m in montants for _ in range(20))]
    return _rendre([{**titre, "technique_neutralise": technique_non_fiable(b)}])[titre["symbol"]]


def test_un_titre_juste_sous_et_un_juste_au_dessus_de_100_000(titres):
    t = next(t for t in titres if not _muet(t) and t.get("adx") and t.get("rsi") and t.get("macd"))
    sous, pile, dessus = (_fiche_a(t, m) for m in (99_900, 100_000, 100_100))
    assert "titre peu liquide" in sous and "Environ 100 000 DH" in sous and "il en faut 110 000 DH" in sous
    assert not LECTURE.search(_sans_phrase(sous))
    for x in (pile, dessus):
        assert "non lisibles" not in x and "seuil" not in x and LECTURE.search(x)


def test_entre_les_deux_bornes_le_titre_garde_son_etat(titres):
    """Bande 90 000 / 110 000 : le même montant du jour, deux passés, deux réponses."""
    t = next(t for t in titres if not _muet(t) and t.get("adx") and t.get("rsi") and t.get("macd"))
    lisible = lambda *m: "non lisibles" not in _fiche_a(t, *m)          # noqa: E731
    assert lisible(200_000, 95_000) and not lisible(50_000, 95_000)
    assert lisible(200_000, 90_000) and not lisible(200_000, 89_900)     # la borne basse est comprise
    assert lisible(50_000, 110_000) and not lisible(50_000, 109_900)     # la borne haute aussi
    assert not lisible(200_000, 80_000, 105_000) and lisible(50_000, 120_000, 95_000)
    x = _fiche_a(t, 50_000, 105_000)
    assert "Environ 105 000 DH" in x and "il en faut 110 000 DH pour redevenir lisible" in x
    assert "sous le seuil" not in x and not LECTURE.search(_sans_phrase(x))


def test_le_seuil_n_est_ecrit_qu_une_fois():
    """Aucune autre copie, ni dans le moteur, ni dans la source de l'écran."""
    copie = re.compile(r"(?<![\d_])(?:100_000|100000|125_947|125947)(?![\d_])")
    code = lambda p: re.sub(r"#.*", "", (RACINE / p).read_text(encoding="utf-8"))   # noqa: E731
    assert copie.findall(code("bvc_config.py")) == ["100_000"]
    assert not copie.findall(code("pipeline/technique_fiable.py"))
    bornes = re.compile(r"(?<![\d_])(?:110_000|110000|90_000|90000)(?![\d_])")
    assert bornes.findall(code("bvc_config.py")) == ["110_000", "90_000"]
    assert not bornes.findall(code("pipeline/technique_fiable.py")) and not bornes.findall(SOURCE)
    assert not re.search(r"echange\w*[^\n]*(?:<|>=) *100_000", code("update_data.py"))
    assert not re.search(r"< *(?:100000|125947)\b", SOURCE)


def test_un_dernier_echange_ancien_porte_sa_date(titres, ecran):
    seance = max(t["_meta"].get("prix_asof") or "" for t in titres)
    for t in titres:
        der = (t["echanges_60"] or {}).get("dernier") or t["_meta"].get("prix_asof")
        attendu = f"Dernier échange le {'/'.join(reversed(der.split('-')))}" if der and der < seance else None
        x = ecran[t["symbol"]]
        assert (attendu in x) if attendu else ("Dernier échange" not in x), (t["symbol"], der)


def test_l_obv_dit_un_nombre_de_titres_sur_vingt_seances(titres, ecran):
    """Lot 3 : le nombre, son unité, sa fenêtre ; une phrase sur le signe pour un
    titre lisible, la seule définition pour les autres. Rien si rien n'est calculé."""
    vus = {"hausse": 0, "baisse": 0, "muet": 0}
    for t in titres:
        o, x = t["obv_20"], ecran[t["symbol"]]
        if not o:
            assert "OBV" not in x, t["symbol"]
            continue
        m = re.search(r"OBV sur 20 séances ([+−]?)([\d ]+) titres? (.*?)(?= ADX| RSI|$)", x)
        assert m, (t["symbol"], x[:300])
        assert int(m[2].replace(" ", "")) == abs(o["titres"]), t["symbol"]
        assert m[1] == ("+" if o["titres"] > 0 else "−" if o["titres"] < 0 else ""), t["symbol"]
        if _muet(t):
            attendu, cle = "jours de hausse moins jours de baisse", "muet"
        elif o["titres"] == 0:
            attendu, cle = "autant les jours de hausse que de baisse", None
        else:
            cle, autre = ("hausse", "baisse") if o["titres"] > 0 else ("baisse", "hausse")
            attendu = f"plus de titres échangés les jours de {cle} que de {autre}"
        assert m[3].strip().startswith(attendu), (t["symbol"], m[3])
        if cle:
            vus[cle] += 1
    assert vus["muet"] >= 10 and vus["hausse"] + vus["baisse"] >= 10
    tout = " ".join(ecran.values())
    assert "cumul positif" not in tout and "cumul négatif" not in tout and "masqué" not in tout


def test_les_champs_arrivent_jusqu_a_la_fiche():
    assert "echanges_60:t.echanges_60" in SOURCE
    assert "technique_neutralise:t.technique_neutralise" in SOURCE


def test_controle_negatif_sans_la_regle_le_test_voit_les_mots(titres):
    """Règle retirée du code publié : les mots reviennent, et on les voit."""
    codes = [re.sub(r"const techniqueMuette\s*=\s*r\s*=>[^;]*;", "const techniqueMuette=r=>false;", c)
             for c in _codes()]
    assert codes != _codes()
    assert len(_defauts(titres, _rendre(titres, codes))) >= 10


# ── le compte du moteur ─────────────────────────────────────────────────────

def _j(n):
    return f"2026-01-{n:02d}"


def test_echanges_recents_compte_sur_les_seances_du_marche():
    cal = [_j(n) for n in range(1, 11)]
    serie = [{"d": _j(1), "v": 5}, {"d": _j(4), "v": 0}, {"d": _j(8), "v": 2}, {"d": "2025-12-31", "v": 9}]
    assert echanges_recents(serie, cal) == {"n": 2, "sur": 10, "dernier": _j(8)}
    assert echanges_recents(serie, cal, fenetre=5) == {"n": 1, "sur": 5, "dernier": _j(8)}


def test_un_titre_recent_se_compte_depuis_sa_premiere_bougie():
    cal = [_j(n) for n in range(1, 11)]
    assert echanges_recents([{"d": _j(9), "v": 1}], cal) == {"n": 1, "sur": 2, "dernier": _j(9)}
    assert echanges_recents([], cal) is None and echanges_recents(None, cal) is None
    assert echanges_recents([{"d": _j(9), "v": 0}], cal) == {"n": 0, "sur": 2, "dernier": None}
