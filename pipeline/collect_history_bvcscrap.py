#!/usr/bin/env python3
import sys, json, math, time, argparse, logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    import pandas as pd
    import numpy as np
except ImportError as _e:
    sys.exit(f"Dépendance manquante : {_e}\nInstalle : pip install -r requirements_pipeline.txt")

sys.path.insert(0, str(Path(__file__).parent.parent))
from bvc_config import SPLITS, TICKERS_ALL, VALEURS_RADIEES
from pipeline.seance import clotures_echangees  # noqa: E402
# ⚠️ Règle unique du volume : un nombre de titres, jamais un montant ni un
# cours. Elle vit dans un module parce qu'elle était violée à quatre endroits.
from pipeline.volume_titres import (  # noqa: E402
    choisir_colonne as choisir_colonne_volume,
    designe_des_titres,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("BVCSCRAP_HIST")


def adjust_splits_df(ticker: str, df: "pd.DataFrame") -> "pd.DataFrame":
    """Ajuste les cours pré-split d'une source BRUTE (XLSX / BVCscrap).

    Ces sources identifient les sociétés par NOM et renvoient des cours NON
    ajustés : sans ce correctif, l'historique antérieur à un split reste à
    l'ancienne échelle (fausse chute de -90%, MA/Bollinger/52w faussés).

    ⚠️ À n'appliquer QUE sur des données fraîchement téléchargées. Les candles
    déjà stockées sont ajustées ; les repasser ici provoquerait un double split.
    """
    splits = SPLITS.get(ticker)
    if not splits or df.empty or "date" not in df.columns:
        return df
    df = df.copy()
    # Les sources renvoient souvent des cours entiers (dtype int64). Diviser
    # produit des décimales (5119/10 = 511.9) : sans ce cast, pandas 3 lève
    # "TypeError: Invalid value '[511.9 ...]' for dtype 'int64'".
    price_cols = [c for c in ("open", "high", "low", "close") if c in df.columns]
    for col in price_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("float64")
    for sp in splits:
        eff = pd.Timestamp(sp["date"])
        mask = df["date"] < eff
        if mask.any():
            for col in price_cols:
                df.loc[mask, col] = (df.loc[mask, col] / sp["ratio"]).round(2)
            log.info(f"  split {ticker} {sp['date']} 1:{sp['ratio']} — "
                     f"{int(mask.sum())} bougies ajustées")
    return df

MANUAL_MAP: dict[str, str] = {
    # ── Grandes capitalisations ───────────────────────────────────────────────
    "IAM":  "Maroc Telecom",
    "ATW":  "Attijariwafa",
    "BCP":  "BCP",
    "BOA":  "BOA",
    "CIH":  "CIH",
    "CDM":  "CDM",
    "WAF":  "Wafa Assur",
    "LHM":  "LafargeHolcim",
    "GAZ":  "Afriquia Gaz",
    "ATL":  "AtlantaSanad",    # ATL = AtlantaSanad (assurance) — PAS Auto Hall (= HAL)
    "HPS":  "HPS",
    "LBV":  "LABEL VIE",
    "LES":  "Lesieur Cristal",
    "TQA":  "TAQA Morocco",
    # ⚠️ "MRL": "SODEP" RETIRÉ LE 17/09/2026 — C'ÉTAIT UNE CONFUSION D'IDENTITÉ.
    # Le commentaire disait « SODEP = ancien nom BVCscrap pour Marsa Maroc (MRL) ».
    # Or MRL est MAROC LEASING, et Sodep-Marsa Maroc est MSA (déjà mappé plus bas).
    # Le programme a donc importé l'historique de Marsa Maroc sous le ticker de
    # Maroc Leasing : 22 séances entre 800 et 869 DH sur un titre qui cote 367.
    # Voir datasets/seances_retirees/MRL.json.
    #
    # ⚠️ AUCUN NOM DE REMPLACEMENT N'EST INSCRIT. La table des noms de BVCscrap
    # est servie par le fournisseur, qui répond 403 : nous ne pouvons donc PAS
    # vérifier sous quel libellé il connaît Maroc Leasing. Écrire un nom supposé
    # correct rouvrirait exactement le défaut qu'on referme. Pas de nom vaut
    # mieux qu'un nom invérifiable.
    "TMA":  "Total Maroc",
    "CMT":  "CMT",
    "MNG":  "Managem",
    "SMI":  "SMI",
    # ── Moyennes capitalisations ──────────────────────────────────────────────
    "AKD":  "Akdital",
    "ARD":  "Aradei Capital",
    "SAF":  "Sanlam Maroc",
    "OUL":  "Oulmes",
    "CIM":  "Ciments du Maroc",
    "CTM":  "CTM",
    "ZLD":  "Zellidja",
    "SOT":  "SOTHEMA",
    "MSA":  "Marsa Maroc",     # MSA = Marsa Maroc — PAS Mutandis (= MUT)
    "ADI":  "Alliances",
    "ADH":  "Addoha",
    "TGCC": "TGCC",
    "CFGB": "CFG Bank",        # CFGB = CFG Bank — PAS BMCI (= BMC)
    "CASH": "Cash Plus",
    "SGTM": "SGTM",
    "CMGP": "CMGP Group",
    "VCNE": "Vivo Energy",
    "RIS":  "Risma",
    "CSR":  "Cosumar",
    "SNA":  "Sonasid",
    "SRM":  "SRM",
    "RDS":  "Dar Saada",       # RDS = Résidences Dar Saada — DAR est Dari Couspate
    "ALU":  "Aluminium Maroc",
    "MGL":  "Maghrebail",
    "DAR":  "Dari Couspate",   # DAR = Dari Couspate (agroalim.) — PAS Dar Saada (= RDS)
    "IMI":  "Immr Invest",
    "DTT":  "Disty Technolog",
    # ── Petites capitalisations ───────────────────────────────────────────────
    "DSW":  "DISWAY",
    "MOX":  "Maghreb Oxygene",
    "STR":  "STROC Indus",
    "TIM":  "Timar",
    "SNP":  "SNEP",
    "SLM":  "SALAFIN",
    "JET":  "Jet Contractors",
    "M2M":  "M2M Group",
    "INV":  "INVOLYS",
    "S2M":  "S2M",
    "COL":  "Colorado",
    "AFM":  "AFMA",
    "AGM":  "Agma",
    "FNB":  "Fenie Brossette",
    "BAL":  "BALIMA",
    "NEJ":  "Auto Nejma",
    "HAL":  "Auto Hall",       # HAL = Auto Hall — PAS ATL (= AtlantaSanad)
    "BMC":  "BMCI",            # BMC = BMCI — PAS CFGB (= CFG Bank)
    "CAR":  "Cartier Saada",
    "AFI":  "Afric Indus",
    "MIC":  "Microdata",
    "MUT":  "Mutandis",        # MUT = Mutandis SCA — PAS MSA (= Marsa Maroc)
    "ENK":  "Enkaje",
    "EQD":  "EQDOM",
    "DHO":  "Delta Holding",
    "PPM":  "Papelera Tetuan",
    "REB":  "Rebab Company",
    "SBS":  "Super Cereales",  # SBS = Super Céréales — PAS Société des Boissons
    "STK":  "Stokvis Nord Afr",
    "UNI":  "Unimer",
    "IBM":  "IBMaroc",
}

XLSX_DIR = Path(__file__).parent.parent / "data" / "historique"


def load_xlsx(ticker: str) -> pd.DataFrame:
    path = XLSX_DIR / f"{ticker}.xlsx"
    if not path.exists():
        return pd.DataFrame()
    try:
        df = pd.read_excel(path, engine="openpyxl")
        df.columns = [c.lower().strip() for c in df.columns]
        col_map = {}
        for col in df.columns:
            if col == "date":
                col_map[col] = "date"
            elif col in ("close", "clôture", "cloture", "dernier", "cours"):
                col_map[col] = "close"
            elif col in ("open", "ouvert"):
                col_map[col] = "open"
            elif col in ("high", "haut", "max"):
                col_map[col] = "high"
            elif col in ("low", "bas", "min"):
                col_map[col] = "low"
        # ⚠️ `elif "vol" in col` retenait « volume (mad) », un montant, et
        # ignorait « titres échangés ». Voir `volume_titres.py`.
        _vol = choisir_colonne_volume(df.columns)
        if _vol is not None:
            col_map[_vol] = "volume"
        df = df.rename(columns=col_map)
        if "date" not in df.columns or "close" not in df.columns:
            return pd.DataFrame()
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date", "close"])
        df["close"] = pd.to_numeric(df["close"], errors="coerce")
        for c in ["open", "high", "low"]:
            if c not in df.columns:
                df[c] = df["close"]
            else:
                df[c] = pd.to_numeric(df[c], errors="coerce").fillna(df["close"])
        if "volume" not in df.columns:
            df["volume"] = 0
        else:
            df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0)
        df = df[df["close"] > 0].sort_values("date").reset_index(drop=True)
        return df[["date", "open", "high", "low", "close", "volume"]]
    except Exception as e:
        log.warning(f"Erreur lecture {path}: {e}")
        return pd.DataFrame()


def _dernier_cours_publie(ticker, candles_dir):
    """La dernière clôture que nous servons déjà pour ce titre, ou None."""
    f = Path(candles_dir) / f"{ticker}.json"
    if not f.exists():
        return None
    try:
        s = json.loads(f.read_text(encoding="utf-8"))
        return float(s[-1]["c"]) if s else None
    except (json.JSONDecodeError, OSError, KeyError, ValueError, IndexError):
        return None


def _series_publiees(candles_dir, sauf):
    """{ticker: {date: clôture}} pour tous les AUTRES titres déjà publiés."""
    out = {}
    for f in Path(candles_dir).glob("*.json"):
        if f.stem == sauf:
            continue
        try:
            out[f.stem] = {b["d"]: float(b["c"])
                           for b in json.loads(f.read_text(encoding="utf-8"))}
        except (json.JSONDecodeError, OSError, KeyError, ValueError):
            continue
    return out


def extension_credible(ticker, ext_df, connu_dernier_cours, series_publiees):
    """Un historique rapatrié par NOM doit prouver qu'il est bien le nôtre.

    ⚠️ CE PROGRAMME IDENTIFIE LES SOCIÉTÉS PAR LEUR NOM, et la résolution du nom
    se fait CHEZ LE FOURNISSEUR — une table que nous ne pouvons ni lire ni
    auditer. C'est ainsi que Maroc Leasing a reçu l'historique de Marsa Maroc et
    AtlantaSanad celui d'Auto Hall, en juin 2026, sans qu'aucun contrôle ne
    bronche.

    Deux épreuves, parce qu'aucune seule ne suffit :

    1. LE RACCORD. La première clôture rapatriée doit tenir dans les ±10 % que
       la BVC autorise par séance (R10) face au dernier cours que nous
       connaissons. ATL est passé de 132,00 à 68,99 : −48 %, refusé.
       ⚠️ Cette épreuve est muette quand nous ne connaissons RIEN du titre —
       c'était le cas de Maroc Leasing, sans export. D'où la seconde.

    2. LA COLLISION. Si les clôtures rapatriées tombent sur celles d'un AUTRE
       titre déjà publié, plusieurs jours de suite, ce n'est pas une
       coïncidence : c'est son historique. Deux titres distincts ne cotent pas
       au centime le même prix trois séances durant.

    Renvoie (True, "") ou (False, motif).
    """
    if ext_df is None or ext_df.empty:
        return True, ""

    prem = float(ext_df["close"].iloc[0])
    if connu_dernier_cours and connu_dernier_cours > 0:
        ecart = prem / connu_dernier_cours - 1
        if abs(ecart) > 0.10:
            return False, (f"la première clôture rapatriée ({prem}) s'écarte de "
                           f"{ecart:+.0%} du dernier cours connu "
                           f"({connu_dernier_cours}) — au-delà du plafond "
                           f"réglementaire de ±10 % par séance")

    par_date = {str(d)[:10]: float(c)
                for d, c in zip(ext_df["date"], ext_df["close"])}
    for autre, serie in series_publiees.items():
        if autre == ticker:
            continue
        communes = [d for d in par_date if d in serie]
        if len(communes) < 3:
            continue
        egales = [d for d in communes if abs(par_date[d] - serie[d]) < 1e-9]
        if len(egales) >= 3:
            return False, (f"{len(egales)} clôtures identiques à celles de "
                           f"{autre} ({egales[0]} → {egales[-1]}) — cet "
                           f"historique est celui d'un autre émetteur")
    return True, ""


def fetch_bvcscrap_extension(name: str, from_date: pd.Timestamp) -> pd.DataFrame:
    try:
        import BVCscrap as bvc
        start = (from_date + timedelta(days=1)).strftime("%Y-%m-%d")
        end = datetime.now().strftime("%Y-%m-%d")
        if start >= end:
            return pd.DataFrame()
        df = bvc.loadata(name, start=start, end=end)
        if df is None or df.empty:
            return pd.DataFrame()
        df = df.reset_index()
        col_map = {}
        for col in df.columns:
            cl = col.lower()
            if any(k in cl for k in ["close", "clôture", "cloture", "dernier", "cours", "value"]):
                col_map[col] = "close"
            elif any(k in cl for k in ["open", "ouvert"]):
                col_map[col] = "open"
            elif any(k in cl for k in ["high", "haut", "max"]):
                col_map[col] = "high"
            elif any(k in cl for k in ["low", "bas", "min"]):
                col_map[col] = "low"
            elif "date" in cl:
                col_map[col] = "date"
        # L'index ne sert de date que s'il en porte : un numéro de ligne se lisait
        # « 1970-01-01 » (vu le 01/01/2027 ; la garde du lancement à la main l'arrêtait).
        if "date" not in col_map.values() and "index" in df.columns \
                and not pd.api.types.is_numeric_dtype(df["index"]):
            col_map["index"] = "date"
        # 01/01/2027 : sur cette source, seule une colonne qui annonce des titres
        # compte ; « Volume » seul ne dit pas son unité, « Volume (MAD) » est un montant : 0.
        _vol = next((c for c in df.columns if designe_des_titres(c)), None)
        df = df.drop(columns=[c for c in df.columns if c != _vol and c not in col_map
                              and "vol" in str(c).lower()])
        if _vol is not None:
            col_map[_vol] = "volume"
        df = df.rename(columns=col_map)
        if "date" not in df.columns:
            # 01/01/2027 : des dates étaient fabriquées (jours ouvrés jusqu'à
            # aujourd'hui, fériés compris). Une séance sans date ne s'écrit pas.
            log.warning(f"  loadata({name}) : aucune colonne de date, extension ignorée")
            return pd.DataFrame()
        df["date"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
        if "close" not in df.columns:
            return pd.DataFrame()
        for c in ["open", "high", "low"]:
            if c not in df.columns:
                df[c] = df["close"]
        if "volume" not in df.columns:
            df["volume"] = 0
        df = df[["date", "open", "high", "low", "close", "volume"]].copy()
        df = df.dropna(subset=["date", "close"])
        df["close"]  = pd.to_numeric(df["close"],  errors="coerce")
        df["high"]   = pd.to_numeric(df["high"],   errors="coerce").fillna(df["close"])
        df["low"]    = pd.to_numeric(df["low"],    errors="coerce").fillna(df["close"])
        df["open"]   = pd.to_numeric(df["open"],   errors="coerce").fillna(df["close"])
        df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0)
        df = df[df["close"] > 0].sort_values("date").reset_index(drop=True)
        return df
    except Exception as e:
        log.debug(f"loadata({name}): {e}")
        return pd.DataFrame()


def combine(xlsx_df: pd.DataFrame, ext_df: pd.DataFrame) -> pd.DataFrame:
    if ext_df.empty:
        return xlsx_df
    if xlsx_df.empty:
        return ext_df
    combined = pd.concat([xlsx_df, ext_df], ignore_index=True)
    combined = combined.drop_duplicates(subset=["date"]).sort_values("date").reset_index(drop=True)
    return combined


def fusionner_avec_existant(ticker: str, source_df: pd.DataFrame,
                            existant_df: pd.DataFrame) -> pd.DataFrame:
    """Fusionne sans permettre à une source secondaire d'écraser un import reçu."""
    if existant_df.empty:
        return source_df
    if source_df.empty:
        return existant_df

    fin_import = fin_historique_importe(ticker)
    if fin_import:
        apres = source_df[source_df["date"] > pd.Timestamp(fin_import)].copy()
        # `combine` conserve la première occurrence : l'existant réceptionné
        # gagne sur tout doublon, les seules nouveautés admises sont postérieures.
        return combine(existant_df, apres)

    newer = existant_df[existant_df["date"] > source_df["date"].iloc[-1]].copy()
    return combine(source_df, newer) if not newer.empty else source_df


# ⚠️ COPIE CONFORME DE `update_data.py::calc_rsi`, ET RIEN D'AUTRE.
# C'est CE calc_rsi-ci qui écrit les RSI de `historical_data.json`, et
# c'est ce cache que le moteur sert pour 73 titres sur 74 : corriger la
# fonction de `update_data.py` seule n'aurait presque rien changé à
# l'écran.
#
# ⚠️ Une première livraison de ce correctif embarquait le collecteur
# ENTIER de la branche de recherche — garde-fou d'identité, couche de
# contamination, import par export — dont les dépendances n'étaient pas
# jointes : appliqué sur la base publiée, il levait `ModuleNotFoundError:
# identites`. Ce fichier ne reçoit ici QUE la fonction.
def calc_rsi(closes: pd.Series, period: int = 14):
    """RSI de Wilder — amorçage par moyenne arithmétique, limites définies.

    ⚠️ DEUX DÉFAUTS REPRODUITS PAR LA REVUE DU 12/09, CORRIGÉS ICI.

    1. **Une hausse continue rendait `nan` au lieu de 100.**
       `ema_down.replace(0, np.nan)` transformait l'absence de baisse — qui est
       la DÉFINITION du RSI à 100 — en valeur indéfinie. Un `nan` traverse
       ensuite `calc_score_tech` sans déclencher aucune branche : le titre
       recevait le score neutre, en silence.

    2. **L'amorçage n'était pas celui de Wilder.**
       `ewm(com=period-1, adjust=False)` démarre le lissage sur la PREMIÈRE
       variation, ce qui laisse la série s'en souvenir longtemps. Wilder amorce
       par la MOYENNE ARITHMÉTIQUE des `period` premières variations, puis
       lisse. Sur les quinze clôtures alternées
       [100, 101, 100, … 101, 100], l'ancienne forme rendait 66,5 ; la
       définition en rend 50 — autant de hausses que de baisses, de même
       amplitude.

    AMORÇAGE ET LONGUEUR MINIMALE, DÉCLARÉS
    ───────────────────────────────────────
      · `period` variations sont nécessaires pour l'amorçage, donc
        **`period + 1` clôtures** au minimum — QUINZE pour un RSI(14).
      · en deçà, la fonction rend `None`. ⚠️ Pas 50 : un RSI absent n'est pas
        un RSI neutre, et le faire passer pour neutre revient à inventer une
        mesure.

    LIMITES, QUI DÉCOULENT DE LA DÉFINITION
    ───────────────────────────────────────
      · aucune baisse et au moins une hausse → RS infini → **100**
      · aucune hausse et au moins une baisse → RS nul    → **0**
      · ni hausse ni baisse (série plate)    → indéterminé → **50**, et c'est
        le seul cas où 50 est produit par le calcul lui-même.
    """
    # ⚠️ AUCUN FILTRAGE SILENCIEUX, ET LA DATE DU RÉSULTAT EST TENUE.
    # Ma première version écartait les valeurs absentes avant de calculer.
    # Conséquence : une série terminée par une absence rendait un RSI daté de
    # la séance PRÉCÉDENTE, présenté comme celui de la dernière — et une série
    # croissante terminée par `None` pouvait ainsi rendre 100. Le trou était
    # refermé sans que personne le sache.
    #
    # Le lissage de Wilder est RÉCURSIF : un trou au milieu propage sa
    # correction jusqu'au bout. Une série percée ne donne donc pas « un RSI
    # approximatif », elle donne un RSI d'une autre série.
    #
    # POLITIQUE DES VALEURS ABSENTES : la fonction REFUSE. Elle ne comble pas,
    # ne saute pas, ne rapproche pas. Le résultat porte toujours sur la
    # DERNIÈRE clôture de la série reçue, jamais sur une antérieure.
    brut = closes.tolist()
    if any(x is None or pd.isna(x) for x in brut):
        return None
    try:
        vals = [float(x) for x in brut]
    except (TypeError, ValueError):
        return None
    # ⚠️ FINITUDE. `+inf` traverse `pd.isna` sans être signalé et contamine
    # toute la récurrence : une moyenne infinie rend le RSI indéfini, ou 100
    # par accident. Un infini n'est pas un cours.
    if not all(math.isfinite(v) for v in vals):
        return None
    if len(vals) < period + 1:
        return None

    variations = [vals[i] - vals[i - 1] for i in range(1, len(vals))]
    gains = [max(d, 0.0) for d in variations]
    pertes = [max(-d, 0.0) for d in variations]

    # Amorçage de Wilder : moyenne arithmétique des `period` premières.
    mg = sum(gains[:period]) / period
    mp = sum(pertes[:period]) / period
    # Puis lissage : moyenne = (précédente × (period − 1) + courante) / period.
    for i in range(period, len(variations)):
        mg = (mg * (period - 1) + gains[i]) / period
        mp = (mp * (period - 1) + pertes[i]) / period

    if mp == 0:
        return 100.0 if mg > 0 else 50.0
    if mg == 0:
        return 0.0
    return round(100.0 - 100.0 / (1.0 + mg / mp), 1)

def calc_ma(closes: pd.Series, period: int) -> float:
    # ⚠️ MOINS DE SÉANCES QUE LA PÉRIODE : PAS DE MOYENNE, PAS D'À-PEU-PRÈS.
    # Cette fonction rendait la moyenne de CE QU'ELLE AVAIT. Un titre de
    # trente séances sortait donc une « MA200 » qui était une moyenne de
    # trente jours — et rien à l'écran ne le disait. Mesuré le 15/09/2026 :
    # 32 titres sur 74 affichaient une MA200 calculée sur 52 à 166 séances.
    # Le terminal rend une valeur absente par « — » ; c'est la seule
    # écriture honnête tant que la période n'est pas atteinte.
    if len(closes) < period:
        return None
    return round(float(closes.tail(period).mean()), 2)


def calc_macd(closes: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    if len(closes) < slow + signal:
        return None, None, None
    ema_f = closes.ewm(span=fast, adjust=False).mean()
    ema_s = closes.ewm(span=slow, adjust=False).mean()
    macd  = ema_f - ema_s
    sig   = macd.ewm(span=signal, adjust=False).mean()
    hist  = macd - sig
    return (
        round(float(macd.iloc[-1]), 4),
        round(float(sig.iloc[-1]),  4),
        round(float(hist.iloc[-1]), 4),
    )


def calc_bollinger(closes: pd.Series, period: int = 20, n_std: float = 2.0):
    if len(closes) < period:
        return None, None, None
    tail = closes.tail(period)
    mid  = tail.mean()
    std  = tail.std(ddof=0)
    return (
        round(float(mid + n_std * std), 2),
        round(float(mid), 2),
        round(float(mid - n_std * std), 2),
    )


def calc_stoch(closes: pd.Series, highs: pd.Series, lows: pd.Series,
               k_period: int = 14, d_period: int = 3):
    if len(closes) < k_period:
        return None, None
    k_vals = []
    for i in range(d_period):
        idx = len(closes) - 1 - i
        if idx < k_period - 1:
            break
        c  = float(closes.iloc[idx])
        hh = float(highs.iloc[idx - k_period + 1: idx + 1].max())
        ll = float(lows.iloc[idx  - k_period + 1: idx + 1].min())
        d  = hh - ll
        k_vals.append(100 * (c - ll) / d if d > 0 else 50.0)
    if not k_vals:
        return None, None
    return round(k_vals[0], 2), round(float(np.mean(k_vals)), 2)


def _ancre_du_jour(as_of=None) -> pd.Timestamp:
    """La date d'ancrage des fenêtres glissantes, à MINUIT, sans fuseau.

    `as_of` absent : aujourd'hui (horloge de la machine). Présent (date ou
    horodatage, avec ou sans fuseau) : son jour calendaire tel qu'écrit.
    """
    t = pd.Timestamp.now() if as_of is None else pd.Timestamp(as_of)
    if t.tzinfo is not None:
        t = t.tz_localize(None)
    return t.normalize()


def compute_indicators(df: pd.DataFrame, *, as_of=None) -> dict:
    closes = df["close"]
    highs  = df["high"]
    lows   = df["low"]

    # Un rejeu historique doit utiliser la date du cache, pas celle du test.
    #
    # ⚠️ 22/10/2026 (audit) — L'ANCRE EST UNE DATE, PAS UNE HEURE. Comparée à
    # `pd.Timestamp.now()` avec l'heure, une séance tombant pile sur le bord
    # de la fenêtre (minuit) en sortait dès que le run passait minuit et une
    # seconde : le 21/10 au soir, STK publiait un plus-haut 52 semaines de
    # 132,8 au lieu de 137,0 (séance du 22/10/2025), IAM 121,2 au lieu de
    # 121,45, ZLD un plus-bas 90 jours de 200,0 au lieu de 197,95. Le même
    # extrême changeait donc selon l'heure du run. Ancre ramenée à minuit,
    # bord inclus — la convention de `update_data._indicateurs_depuis_candles`
    # et de `recalculer_cache.extremes_glissants`.
    now = _ancre_du_jour(as_of)
    w52_start = now - pd.Timedelta(weeks=52)
    w90_start = now - pd.Timedelta(days=90)

    df_52w = df[df["date"] >= w52_start]
    df_90  = df[df["date"] >= w90_start]

    h52w = round(float(df_52w["high"].max()), 2) if not df_52w.empty else round(float(highs.max()), 2)
    l52w = round(float(df_52w["low"].min()),  2) if not df_52w.empty else round(float(lows.min()),  2)
    h90  = round(float(df_90["high"].max()),  2) if not df_90.empty  else round(float(highs.max()), 2)
    l90  = round(float(df_90["low"].min()),   2) if not df_90.empty  else round(float(lows.min()),  2)

    # RSI sur les SÉANCES ÉCHANGÉES seulement — même règle que le moteur
    # (pipeline/seance.py, 30/09/2026).
    rsi           = calc_rsi(clotures_echangees(
        closes, df["volume"] if "volume" in df else None, highs, lows,
        df["open"] if "open" in df else None))
    ma20          = calc_ma(closes, 20)
    ma50          = calc_ma(closes, 50)
    ma200         = calc_ma(closes, 200)
    macd, ms, mh  = calc_macd(closes)
    bbu, bbm, bbl = calc_bollinger(closes)
    sk, sd        = calc_stoch(closes, highs, lows)

    candles_250 = df.tail(250).copy()
    candles = [
        {
            "d": str(row["date"])[:10],
            "o": round(float(row["open"]),  2),
            "h": round(float(row["high"]),  2),
            "l": round(float(row["low"]),   2),
            "c": round(float(row["close"]), 2),
            "v": int(row["volume"]),
        }
        for _, row in candles_250.iterrows()
    ]

    return {
        "rsi":         rsi,
        "ma20":        ma20,
        "ma50":        ma50,
        "ma200":       ma200,
        "h90":         h90,
        "l90":         l90,
        "h52w":        h52w,
        "l52w":        l52w,
        "macd":        macd,
        "macd_signal": ms,
        "macd_hist":   mh,
        "bb_upper":    bbu,
        "bb_mid":      bbm,
        "bb_lower":    bbl,
        "stoch_k":     sk,
        "stoch_d":     sd,
        "last_close":  round(float(closes.iloc[-1]), 2),
        "last_date":   str(df["date"].iloc[-1])[:10],
        "n_candles":   len(df),
        "candles":     candles,
    }


def save_candle_file(ticker: str, df: pd.DataFrame, candles_dir: Path) -> None:
    candles_dir.mkdir(parents=True, exist_ok=True)
    candles = [
        {
            "d": str(row["date"])[:10],
            "o": round(float(row["open"]),  2),
            "h": round(float(row["high"]),  2),
            "l": round(float(row["low"]),   2),
            "c": round(float(row["close"]), 2),
            "v": int(row["volume"]),
        }
        for _, row in df.iterrows()
    ]
    out = candles_dir / f"{ticker}.json"
    # Même format que les deux autres écrivains (seance.py, generate_candles) :
    # sans cela chaque passage réécrivait ~70 fichiers identiques au contenu
    # près, et le suivant les remettait — 1 594 « retours » de fichiers
    # mesurés du 05/09 au 14/10, dont 77 % de pure mise en forme.
    out.write_text(json.dumps(candles, ensure_ascii=False, separators=(",", ":")),
                   encoding="utf-8")


# ⚠️ Chemin inséré explicitement : ce fichier est tantôt exécuté comme script
# (son dossier est alors dans sys.path), tantôt chargé par son chemin depuis
# recalculer_cache.py. Sans cette ligne, l'import échouerait dans le second cas
# et le collecteur tomberait sur un ModuleNotFoundError en production — c'est
# exactement ce qui est arrivé le 12/09 avec `identites`.
sys.path.insert(0, str(Path(__file__).parent))
from candle_write_policy import (  # noqa: E402
    appliquer_corrections_avant_ecriture as appliquer_corrections,
    fin_historique_importe,
)

SERIES_ACCEPTEES = Path(__file__).parent.parent / "datasets" / "series_acceptees"


def serie_acceptee(ticker: str, dossier: Path | None = None) -> bool:
    """Ce titre porte-t-il une série RÉCEPTIONNÉE ?

    ⚠️ CE QUI EST ARRIVÉ LE 14/09/2026, ET POURQUOI CETTE GARDE EXISTE.
    La série CMT réceptionnée — 681 séances, dernière cotation le 16/07 à
    4 350 DH — a été fusionnée dans `main` le 14/09 à 19h38. À 19h55, ce
    programme a retéléchargé l'historique et réécrit `pipeline/candles/CMT.json`
    avec 536 séances. Dix-sept minutes.

    Les contrôles bloquants ont fait leur travail : ils ont refusé de publier,
    et `data.json` est resté figé sur la séance du 14/09 pendant que le moteur
    tournait quatre fois par jour sans rien pouvoir livrer. La donnée servie
    était juste ; c'est la donnée SUIVANTE qui ne partait plus.

    ⚠️ CE QUE CETTE GARDE N'EST PAS. Ce n'est pas un contrôle d'identité, et
    elle ne permet pas de cocher « moteur publié protégé » : ce programme
    identifie toujours les sociétés par NOM (`MANUAL_MAP`) et écrit sans
    vérifier ce qu'il écrit pour les 73 autres titres. Elle ne protège QUE les
    titres dont une série a été explicitement réceptionnée, et elle le déclare
    ticker par ticker dans le journal.

    ⚠️ ELLE FIGE LE TITRE. Tant que le fichier est là, aucune séance nouvelle
    n'entrera par l'import — ce qui est exactement ce qu'on veut d'un titre
    suspendu, et ce qu'il faudra défaire délibérément le jour où il reprend.
    Retirer le fichier de `datasets/series_acceptees/` est un acte, pas un
    effet de bord.
    """
    return ((dossier or SERIES_ACCEPTEES) / f"{ticker}.json").exists()


def tickers_des_exports(dossier: Path | None = None) -> set:
    """Titres de la cote ayant un export XLSX. Un export nommé d'un ancien code
    (TGC.xlsx, pour TGCC) est ignoré : il recréait une seconde série du même
    titre, comptée deux fois dans les mesures (ERRORS.md, famille 66)."""
    dossier = dossier or XLSX_DIR
    noms = {f.stem for f in dossier.glob("*.xlsx")} if dossier.exists() else set()
    return noms & (set(TICKERS_ALL) | set(VALEURS_RADIEES))


def run(tickers_filter: list[str] | None = None) -> dict:
    try:
        import BVCscrap  # noqa: F401
        bvcscrap_ok = True
    except ImportError:
        log.warning("BVCscrap non disponible — extension BVCscrap désactivée")
        bvcscrap_ok = False

    xlsx_tickers = tickers_des_exports()
    all_tickers = sorted(xlsx_tickers | set(MANUAL_MAP.keys()))

    if tickers_filter:
        all_tickers = [t for t in all_tickers if t in tickers_filter]

    log.info(f"{len(all_tickers)} tickers à traiter")

    candles_dir = Path(__file__).parent / "candles"
    results: dict = {}

    # ⚠️ Le cache existant est relu AVANT la boucle. Un titre écarté doit
    # garder son entrée : `save()` réécrit le fichier à partir de `results`
    # seul, donc un titre absent de `results` disparaîtrait de
    # `historical_data.json` — et le moteur perdrait ses indicateurs.
    cache_actuel = {}
    chemin_cache = Path(__file__).parent / "historical_data.json"
    if chemin_cache.exists():
        try:
            cache_actuel = json.loads(chemin_cache.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as e:
            log.warning(f"cache existant illisible ({e}) — aucune conservation possible")
    conserves = []

    for i, ticker in enumerate(all_tickers, 1):
        log.info(f"[{i}/{len(all_tickers)}] {ticker}")

        # ── Série réceptionnée : on ne retélécharge pas par-dessus ────────
        if serie_acceptee(ticker):
            entree = cache_actuel.get(ticker)
            if entree is not None:
                results[ticker] = entree
            conserves.append(ticker)
            log.warning(
                f"  {ticker}: série RÉCEPTIONNÉE "
                f"(datasets/series_acceptees/{ticker}.json) — import ignoré, "
                f"chandelles et indicateurs conservés"
                + ("" if entree is not None else " ⚠️ aucune entrée en cache à conserver"))
            continue

        # Sources BRUTES → ajustement split immédiat, avant toute fusion avec
        # les candles stockées (qui sont, elles, déjà ajustées).
        xlsx_df = adjust_splits_df(ticker, load_xlsx(ticker))

        if bvcscrap_ok and ticker in MANUAL_MAP:
            name = MANUAL_MAP[ticker]
            if not xlsx_df.empty:
                last_date = xlsx_df["date"].iloc[-1]
            else:
                last_date = pd.Timestamp(datetime.now() - timedelta(days=31))
            ext_df = adjust_splits_df(ticker, fetch_bvcscrap_extension(name, last_date))

            # ⚠️ ON N'AJOUTE PAS UN HISTORIQUE QU'ON N'A PAS IDENTIFIÉ.
            _dernier = (float(xlsx_df["close"].iloc[-1])
                        if not xlsx_df.empty else _dernier_cours_publie(ticker, candles_dir))
            _ok, _motif = extension_credible(
                ticker, ext_df, _dernier, _series_publiees(candles_dir, ticker))
            if not _ok:
                log.error(f"  ✗ {ticker}: extension REFUSÉE — {_motif}")
                ext_df = pd.DataFrame()

            df = combine(xlsx_df, ext_df)
            if not ext_df.empty:
                log.info(f"  +{len(ext_df)} bougies BVCscrap ajoutées")
        else:
            df = xlsx_df

        # Merge / base depuis le candle file existant.
        # Si df est vide (pas de XLSX, BVCscrap indisponible), on utilise le candle
        # file comme base — permet de débloquer les tickers sans XLSX.
        existing_path = candles_dir / f"{ticker}.json"
        if existing_path.exists():
            try:
                existing = json.loads(existing_path.read_text(encoding="utf-8"))
                if existing:
                    ex_df = pd.DataFrame(existing)
                    ex_df = ex_df.rename(columns={"d": "date", "o": "open", "h": "high",
                                                   "l": "low", "c": "close", "v": "volume"})
                    ex_df["date"] = pd.to_datetime(ex_df["date"], errors="coerce")
                    if "volume" not in ex_df.columns:
                        ex_df["volume"] = 0
                    for col in ["open", "high", "low", "close"]:
                        if col not in ex_df.columns:
                            ex_df[col] = ex_df.get("close", 0)
                    ex_df = ex_df[["date", "open", "high", "low", "close", "volume"]].copy()
                    ex_df["close"] = pd.to_numeric(ex_df["close"], errors="coerce")
                    _avant = len(df)
                    _fin_import = fin_historique_importe(ticker)
                    df = fusionner_avec_existant(ticker, df, ex_df)
                    if _avant == 0:
                        log.info(f"  candle file utilisé comme base ({len(ex_df)} bougies)")
                    elif _fin_import:
                        log.info(
                            f"  historique importé protégé jusqu'au {_fin_import} ; "
                            "seules les séances postérieures peuvent s'ajouter")
                    elif len(df) > _avant:
                        log.info(
                            f"  +{len(df) - _avant} bougies préservées depuis candle file")
            except Exception as e:            # noqa: BLE001
                # 26/12/2026 (audit) : l'échec était avalé, puis la série
                # téléchargée écrasait seule l'historique du disque.
                log.error(f"  ✗ {ticker}: fusion avec l'historique impossible ({e!r}) — fichier conservé")
                continue

        # ── Séances corrigées et RÉCEPTIONNÉES, réimposées ────────────────
        #
        # ⚠️ ELLES DOIVENT ÊTRE RÉIMPOSÉES ICI, ET PAS SEULEMENT DANS LE
        # FICHIER. Mesuré le 15/09/2026 sur MSA : `data/historique/MSA.xlsx`
        # s'arrête au 12/05/2026, soit la veille de la première séance
        # contaminée. Les 22 séances en cause viennent donc de l'extension
        # BVCscrap — identification par NOM, la voie même par laquelle les
        # cours de Mutandis sont entrés — et le bloc ci-dessus ne reprend les
        # chandelles stockées que pour les dates POSTÉRIEURES au téléchargé.
        # Une correction posée à la main aurait vécu moins d'une journée, et
        # la valeur fausse serait revenue sans bruit.
        #
        # ⚠️ Placé AVANT `compute_indicators` à dessein : sinon le cache
        # décrirait la série fausse et le fichier la série juste.
        if not df.empty:
            bougies = [{"d": str(r["date"])[:10], "o": r["open"], "h": r["high"],
                        "l": r["low"], "c": r["close"], "v": r["volume"]}
                       for _, r in df.iterrows()]
            corrigees, rapport = appliquer_corrections(ticker, bougies)
            # ⚠️ `.get`, PAS `[...]`. `appliquer()` ne renvoie NI `refus` NI
            # `seances_absentes` quand aucun lot n'existe pour le titre — et
            # c'est le cas ordinaire, 61 titres sur 73. L'indexer levait
            # KeyError('refus'), qui remontait jusqu'à `main()` et faisait
            # échouer le workflow entier : `fetch_historical_data` est rouge
            # depuis le 15/09 pour cette seule raison.
            #
            # ⚠️ J'AVAIS CORRIGÉ CE DÉFAUT DANS generate_candles.py LE 16/09 ET
            # PAS ICI, après avoir écrit moi-même que « trois programmes
            # écrivent dans candles/, en protéger un seul ne protège rien ».
            _refus = rapport.get("refus") or []
            _absentes = rapport.get("seances_absentes") or []
            _annulees = rapport.get("seances_annulees_retirees") or []
            if rapport["corrections"] or _refus or _absentes or _annulees:
                log.warning(
                    f"  {ticker}: {rapport['corrections']} séance(s) corrigée(s) "
                    f"réimposée(s), {rapport['deja_conformes']} déjà conforme(s)"
                    + (f", {len(_refus)} REFUS" if _refus else "")
                    + (f", {len(_absentes)} absente(s) de la série"
                       if _absentes else "")
                    + (f", {len(_annulees)} séance(s) annulée(s) retirée(s)"
                       if _annulees else ""))
                for r in _refus:
                    log.warning(f"     refus {r['seance']} : {r['motif']}")

            # ⚠️ UN REFUS INTERDIT D'ÉCRIRE. Il ne se journalise pas pour
            # mémoire : il arrête le geste. Ce programme faisait exactement ce
            # que faisait `generate_candles.py` le 16/09 — refuser les
            # corrections réceptionnées de Sothema, puis écrire par-dessus.
            # « Conservez les données et indicateurs antérieurs valides lorsqu'un
            # nouvel import est refusé. »
            if _refus:
                log.error(f"  ✗ {ticker}: {len(_refus)} correction(s) réceptionnée(s) "
                          f"refusée(s) — fichier CONSERVÉ, rien n'est écrit")
                entree = cache_actuel.get(ticker)
                if entree is not None:
                    results[ticker] = entree
                continue

            if rapport["corrections"] or _annulees:
                df = pd.DataFrame([{"date": pd.Timestamp(b["d"]), "open": b["o"],
                                    "high": b["h"], "low": b["l"], "close": b["c"],
                                    "volume": b["v"]} for b in corrigees])

        if df.empty or len(df) < 14:
            log.warning(f"  {ticker}: historique insuffisant ({len(df)} bougies) — ignoré")
            continue

        try:
            ind = compute_indicators(df)
            results[ticker] = ind
            log.info(
                f"  {len(df)} bougies → RSI={ind['rsi']} "
                f"MA20={ind['ma20']} MA50={ind['ma50']} "
                f"H52w={ind['h52w']} L52w={ind['l52w']}"
            )
            save_candle_file(ticker, df, candles_dir)
        except Exception as e:
            log.warning(f"  {ticker}: calcul indicateurs échoué: {e}")

        time.sleep(0.2)

    if conserves:
        log.warning(f"{len(conserves)} titre(s) à série réceptionnée, non "
                    f"réimporté(s) : {', '.join(sorted(conserves))}")

    # ⚠️ LES TITRES QUE CETTE BOUCLE NE CONNAÎT PAS DOIVENT SURVIVRE.
    #
    # La conservation ci-dessus ne couvre que les titres ÉCARTÉS pendant la
    # boucle. Or `all_tickers` vaut `xlsx ∪ MANUAL_MAP` : un titre qui n'a ni
    # export ni entrée manuelle n'est jamais parcouru, donc jamais conservé, et
    # `save()` réécrivant le fichier depuis `results` seul, il DISPARAÎT.
    #
    # Mesuré : T2S a été ajouté au cache le 19/09, puis effacé par le run du
    # 21/09. Le moteur a alors recalculé ses indicateurs à la volée, et le
    # contrôle qui compare cache et recalcul a divergé d'un centime sur `ma20`
    # — assez pour faire échouer la publication du 22/09. Deux jours de
    # bulletin perdus pour une entrée absente.
    #
    # Une entrée de cache est une donnée publiée : elle ne se perd pas parce
    # que le collecteur ignore le titre.
    orphelins = conserver_orphelins(results, cache_actuel)
    if orphelins:
        log.warning(f"{len(orphelins)} titre(s) hors du périmètre de collecte, "
                    f"entrée de cache CONSERVÉE : {', '.join(orphelins)}")

    return results


# Champs qui décrivent la série elle-même, pas un indicateur.
_CHAMPS_SERIE = {"candles", "last_close", "last_date", "n_candles"}


def _purger_fantome(results: dict) -> None:
    """Retire la séance fantôme des chandelles ET des indicateurs, sur place.

    `seance.purger_seance_fantome()` nettoie les fichiers de chandelles ; les
    indicateurs, eux, viennent d'être calculés en mémoire sur la série avec le
    doublon. Les laisser tels quels décalerait les moyennes mobiles — MA20 d'ADH
    à 34,80 au lieu de 34,67, écart faible mais qui se propage au scoring.

    `n_candles` est décrémenté d'une séance et non recompté : il compte la série
    source complète, pas la liste stockée qui est tronquée à 250 points.
    """
    try:
        from seance import purger_seance_fantome
    except ImportError:
        from pipeline.seance import purger_seance_fantome

    date_fantome, n = purger_seance_fantome()
    if not date_fantome:
        return
    log.warning(f"Séance fantôme {date_fantome} : {n} fichiers de chandelles purgés")

    recales = 0
    for ticker, v in results.items():
        candles = v.get("candles")
        if not isinstance(candles, list) or not candles:
            continue
        gardees = [c for c in candles if c.get("d") != date_fantome]
        if len(gardees) == len(candles):
            continue
        df = pd.DataFrame([
            {"date": pd.Timestamp(c["d"]), "open": c["o"], "high": c["h"],
             "low": c["l"], "close": c["c"], "volume": c.get("v", 0)}
            for c in gardees
        ])
        try:
            indicateurs = compute_indicators(df)
        except Exception as e:
            log.warning(f"  {ticker}: recalcul indicateurs échoué après purge: {e}")
            continue
        # Ne recopier que les indicateurs. `compute_indicators` renvoie aussi
        # candles / last_close / last_date / n_candles, qui décrivent la série
        # tronquée à 250 points qu'il vient de construire — les laisser passer
        # ferait retomber n_candles de 784 à 249.
        for cle, val in indicateurs.items():
            if cle in v and cle not in _CHAMPS_SERIE:
                v[cle] = val
        v["candles"]    = gardees
        v["last_close"] = gardees[-1]["c"]
        v["last_date"]  = gardees[-1]["d"]
        v["n_candles"]  = max(0, v.get("n_candles", len(gardees)) - 1)
        recales += 1
    if recales:
        log.warning(f"Indicateurs recalculés sans le {date_fantome} : {recales} tickers")


def conserver_orphelins(results: dict, cache_actuel: dict) -> list:
    """Recopie dans `results` les entrées de cache que ce run ne produit pas.

    Fonction pure au sens utile : elle ne lit ni disque ni réseau, et mute
    `results` — qui est précisément ce qu'on veut sauver. Renvoie la liste
    triée des titres conservés.

    ⚠️ POURQUOI ELLE EXISTE — T2S, EFFACÉ DEUX FOIS
    ───────────────────────────────────────────────
    `save()` réécrit `historical_data.json` à partir de `results` SEUL. Un
    titre absent de `results` disparaît donc du fichier. La garde en tête de
    `run()` protège les titres ÉCARTÉS pendant la boucle — mais `all_tickers`
    vaut `xlsx ∪ MANUAL_MAP`, et un titre absent des deux n'entre jamais dans
    la boucle. Il n'est pas écarté : il est INCONNU, et rien ne le rattrapait.

    Mesuré : T2S ajouté au cache le 19/09, effacé par le run du 21/09. Le
    moteur a recalculé ses indicateurs à la volée, le contrôle de
    reproductibilité a divergé d'un centime sur `ma20` (229,75 contre 229,76),
    et la publication du 22/09 a été bloquée. Deux jours de bulletin perdus.

    Une entrée de cache est une donnée publiée. Elle ne se perd pas parce que
    le collecteur ignore le titre.
    """
    orphelins = sorted(t for t in cache_actuel
                       if not t.startswith("_") and t not in results)
    for t in orphelins:
        results[t] = cache_actuel[t]
    return orphelins


def save(results: dict, out_path: Path) -> None:
    output = {
        "_updated": datetime.now(timezone.utc).isoformat(),
        "_source":  "xlsx 3ans + BVCscrap extension",
        "_tickers": len(results),
        **results,
    }
    out_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info(f"Sauvegardé : {out_path} ({len(results)} tickers)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Collecte historique BVCscrap")
    parser.add_argument("--tickers", type=str, default="",
                        help="Liste CSV de tickers (défaut: tous)")
    parser.add_argument("--dry-run", action="store_true",
                        help="N'écrit pas le fichier de sortie")
    args = parser.parse_args()

    tickers_filter = [t.strip().upper() for t in args.tickers.split(",") if t.strip()] or None

    results = run(tickers_filter=tickers_filter)

    if not results:
        log.error("Aucun résultat")
        sys.exit(1)

    # Séance fantôme : la source date parfois ses cours d'un jour où la Bourse
    # n'a pas ouvert. Le 14/08 (férié), la clôture du 13 est revenue estampillée
    # du 14 et s'est écrite ici comme partout ailleurs. Le contrôle ne peut se
    # faire qu'après coup, à l'échelle du marché : titre par titre, une clôture
    # inchangée d'une séance à l'autre est parfaitement banale.
    _purger_fantome(results)

    # ⚠️ Les balayages que font déjà les deux autres écrivains (update_data,
    # generate_candles) — 14/10/2026. Celui-ci ne les faisait pas : chaque
    # soir il réécrivait 177 bougies hors invariant OHLC (h < o, l > o), que
    # le run suivant d'update_bvc réparait. Mesuré le 13/10 : 0 → 177 → 0.
    try:
        from seance import reparer_ohlc, purger_suspensions
    except ImportError:
        from pipeline.seance import reparer_ohlc, purger_suspensions
    _no, _fo = reparer_ohlc(dry_run=args.dry_run)
    if _no:
        log.warning(f"Invariant OHLC : {_no} bougie(s) réparée(s) dans {_fo} fichier(s)")
    _ns, _fs = purger_suspensions(dry_run=args.dry_run)
    if _ns:
        log.info(f"Suspensions : {_ns} bougie(s) fantôme(s) retirée(s) de {_fs} fichier(s)")

    log.info(f"Résultats : {len(results)} tickers traités")
    missing = [t for t in MANUAL_MAP if t not in results]
    if missing:
        log.info(f"Manquants MANUAL_MAP : {missing}")

    if not args.dry_run:
        try:
            out = Path(__file__).parent / "historical_data.json"
        except NameError:
            out = Path("pipeline/historical_data.json")
        save(results, out)
        print(f"\nFichier : {out}")
    else:
        log.info("[dry-run] Aucune écriture")
        for t, v in sorted(results.items()):
            print(f"  {t:6s}: RSI={v['rsi']:5.1f} MA20={v['ma20']:8.2f} MA50={v['ma50']:8.2f} "
                  f"n={v['n_candles']}")


if __name__ == "__main__":
    main()
