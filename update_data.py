#!/usr/bin/env python3
"""
BVC ANALYZER — update_data.py v6.4
═══════════════════════════════════════════════════════════════════════════════
Récupère les cours live BVC (IDBourse → Médias24), recalcule les indicateurs
techniques (RSI, MA20/50, MACD, Bollinger, Stochastique, Fibonacci) et les
scores v5.3, puis met à jour data.json pour le site GitHub Pages.

Usage depuis Colab ou terminal :
    python update_data.py
    python update_data.py --push --token VOTRE_GITHUB_TOKEN
    python update_data.py --dry-run          # aperçu sans écrire

Dépendances : requests, numpy, pandas (auto-installées si absentes)
═══════════════════════════════════════════════════════════════════════════════
"""

import sys, os, re, json, time, argparse, logging, subprocess, collections, unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from pipeline.candle_write_policy import appliquer_corrections_avant_ecriture
from pipeline.comptes_releves import comptes_releves
from pipeline.seance import clotures_echangees
from pipeline.technique_fiable import motif_serie_courte, technique_non_fiable

# Auto-install deps si besoin (Colab)
for pkg in ["requests", "numpy", "pandas"]:
    try:
        __import__(pkg)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", pkg, "-q"], check=True)

import math
import requests
import numpy as np
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger("BVC_UPDATE")

# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────

IDB_BASE = "https://www.idbourse.com"
MED_BASE = "https://medias24.com/content/api"
HEADERS  = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Accept-Language": "fr-FR,fr;q=0.9"}

# Chemin vers data.json (à côté de ce script)
try:
    OUTPUT = Path(__file__).parent / "data.json"
except NameError:
    OUTPUT = Path("data.json")  # Colab : dossier courant

from bvc_config import SEUIL_LIQUIDITE_DH, decalage_maroc
from bvc_config import (ISIN_MAP, IDB_NAME_MAP, IDB_TICKER_MAP, TICKERS_ALL,
                        COMPANY_NAMES, COMPANY_SECTORS, est_ferie_fixe, est_ferie_prevu,
                        est_suspendu, SPLITS, SUSPENSIONS, sans_comptes,
                        SEANCES_ANNULEES, seance_annulee, rupture_methode,
                        offre_publique, derniere_reprise_remise_a_neuf,
                        plafond_variation_pct, INTRODUCTIONS, HISTORIQUE_ACTIONS)

TICKERS = TICKERS_ALL

# Ticker officiel BVC/IDBourse → le nôtre. La table est déclarée dans l'autre
# sens (le nôtre → IDBourse) ; l'ingestion, elle, part du code renvoyé par la
# source. Sans collision : vérifié à la construction.
IDB_TICKER_INV = {idb: nous for nous, idb in IDB_TICKER_MAP.items()}
assert len(IDB_TICKER_INV) == len(IDB_TICKER_MAP), \
    "IDB_TICKER_MAP : deux tickers pointent sur le même code IDBourse"

# Les codes officiels BVC, normalisés comme un libellé → NOTRE symbole. Sert
# à reconnaître qu'une source a écrit un CODE là où on attendait un NOM — le
# cas de la colonne « nom » de BMCE, qui mêle raisons sociales et codes. Un
# code se traduit ; il ne se lit jamais comme s'il était le nôtre.
_CODES_OFFICIELS_BVC = {re.sub(r"[^A-Z0-9]", "", str(idb).upper()): nous
                        for nous, idb in IDB_TICKER_MAP.items() if idb}

# Date de la séance renvoyée par IDBourse (≠ date du run). Renseignée par
# fetch_all_idb() ; sert à n'écrire une bougie que pour une séance réellement
# cotée. Vide tant que la source n'a pas répondu.
IDB_ASOF = ""
# Faux pendant un essai à blanc (`run(dry_run=True)`) : aucune collecte annexe
# ne doit écrire sur disque. Le 05/10/2026, un essai à blanc a modifié
# pipeline/marche_history.json — la collecte du MASI ignorait le mode.
ECRITURE_AUTORISEE = True

# ─────────────────────────────────────────────────────────────────────────────
# MÉTADONNÉES TICKERS (nom complet + secteur)
# Source de vérité : bvc_config.COMPANY_NAMES / COMPANY_SECTORS
# ─────────────────────────────────────────────────────────────────────────────
TICKER_INFO = {
    sym: {
        "name":   COMPANY_NAMES.get(sym, sym),
        "sector": COMPANY_SECTORS.get(sym, "")
    }
    for sym in TICKERS_ALL
}

# `SIG_BVC` — table de signaux saisie le 03/06, retirée le 29/09/2026 et
# supprimée de l'arbre le 29/10/2026 avec le NLP (historique git :
# archive/sig_bvc_2026-06-03.py). La note v5.3 elle-même est retirée le 06/11/2026.

# ─────────────────────────────────────────────────────────────────────────────
# SCORES FONDAMENTAUX
# Priorité 1 : fondamentaux.json → compute_fond_score() (formule dynamique)
# Priorité 2 : FOND_SCORES ci-dessous (table statique — fallback pour tickers non couverts)
# ─────────────────────────────────────────────────────────────────────────────
try:
    from pipeline.smart_money.fond_score import compute_fond_score as _cfs, score_all as _fond_all
    _FOND_COMPUTED = _fond_all()   # {sym: score} pour tous les tickers dans fondamentaux.json
    logger.info(f"fond_score: {len(_FOND_COMPUTED)} tickers chargés depuis fondamentaux.json")
except Exception as _e:
    _FOND_COMPUTED = {}
    logger.warning(f"fond_score: chargement fondamentaux.json échoué — scores statiques utilisés ({_e})")

# ⚠️ LA DATE DES FONDAMENTAUX, PAR SOCIÉTÉ — ajoutée le 24/09/2026.
#
# `fondamentaux.json` porte un `date_maj` par titre depuis toujours ; il n'était
# simplement jamais propagé. Le terminal affichait donc « données : 24/09 » sur
# une note dont la moitié du poids vient de chiffres de MAI ET JUIN.
#
# Relevé au 24/09 : 3 sociétés au 12/05, 32 au 18/06, 15 au 22/06, 27 au 24/06.
# La PLUS RÉCENTE a 92 jours. Et ce bloc pèse 47 à 52 % du score.
#
# Ce n'est pas un défaut de calcul — les chiffres sont ce qu'ils sont — mais un
# défaut de déclaration : « un score qui agrège des données de fraîcheurs
# différentes doit le dire ligne par ligne, sinon on croit lire un état du jour
# alors qu'on lit un mélange ». La remarque vient d'une lecture extérieure du
# terminal, transmise par Abd Moutalib le 24/09.
_FOND_ASOF: dict = {}
_FOND_BRUT: dict = {}   # les fiches complètes — lues par detecter_alertes()
try:
    with open(Path(__file__).parent / "fondamentaux.json", encoding="utf-8") as _f:
        _FOND_BRUT = {k: v for k, v in (json.load(_f) or {}).items()
                      if isinstance(v, dict)}
        _FOND_ASOF = {k: v.get("date_maj") for k, v in _FOND_BRUT.items()
                      if v.get("date_maj")}
    logger.info(f"fondamentaux: {len(_FOND_ASOF)} dates de mise à jour lues")
except Exception as _e:
    logger.warning(f"fondamentaux: dates de mise à jour illisibles ({_e})")


def _age_jours(date_iso: str | None, reference=None) -> int | None:
    """Âge d'une donnée en jours, ou None si la date est inconnue.

    ⚠️ `None` signifie « on ne sait pas », et ne doit JAMAIS devenir 0 : un âge
    de zéro affirmerait que la donnée est du jour, ce qui est exactement
    l'affirmation que ce champ existe pour éviter.
    """
    if not date_iso:
        return None
    try:
        d = datetime.strptime(str(date_iso)[:10], "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None
    return (((reference or datetime.now(timezone.utc).date())) - d).days

FOND_SCORES = {
    # Tickers actifs (19)
    "CMT":7.73,"SMI":7.73,"CASH":7.95,"MNG":4.32,"AKD":7.50,"SOT":7.50,
    "SGTM":8.18,"MSA":6.59,"CFGB":7.73,"RIS":5.23,"ADI":7.05,"VCNE":6.59,
    "CMGP":6.59,"CSR":5.23,"TGCC":8.41,"ADH":4.09,"SRM":4.32,"SNA":4.09,"RDS":2.27,
    # Grandes capitalisations
    "IAM":7.50,"ATW":7.73,"BCP":7.50,"BOA":6.82,"CIH":7.05,"CDM":7.05,
    "WAF":7.27,"LHM":7.73,"GAZ":7.50,"ATL":7.27,"HPS":7.50,"LBV":7.05,
    "LES":7.05,"TQA":7.50,"MRL":7.27,"TMA":7.05,
    # Moyennes capitalisations
    "ARD":6.82,"SAF":6.82,"OUL":6.59,"CIM":7.05,"CTM":6.59,"ZLD":5.68,
    "ALU":6.36,"MGL":5.91,"DAR":5.45,"IMI":6.59,"DTT":6.36,
    # Petites capitalisations
    "DSW":6.14,"MOX":6.14,"STR":5.91,"TIM":5.68,"SNP":5.45,"SLM":6.36,
    "JET":5.91,"M2M":6.36,"INV":5.68,"S2M":5.91,"COL":6.14,
    "AFM":6.36,"AGM":6.36,"FNB":5.91,"BAL":6.14,
}
# `BVC_SCORES_BASE` — note saisie le 03/06 — archivée le 29/09/2026 :
# archive/bvc_scores_base_2026-06-03.py.

FOND_DATA = {
    # ── Grandes capitalisations (nouvelles) ──────────────────────────
    "IAM": {"pe":18.5,"pb":6.2,"div":5.5,"cap":121000,"bear":120,  "base":145,  "bull":175,  "upside":5.0, "flags":1},
    "ATW": {"pe":13.5,"pb":1.8,"div":3.5,"cap":115000,"bear":420,  "base":530,  "bull":660,  "upside":8.0, "flags":0},
    "BCP": {"pe":11.5,"pb":1.3,"div":3.2,"cap":42000, "bear":205,  "base":260,  "bull":325,  "upside":7.0, "flags":0},
    "BOA": {"pe":12.0,"pb":1.3,"div":3.5,"cap":15000, "bear":170,  "base":215,  "bull":270,  "upside":7.0, "flags":0},
    "CIH": {"pe":12.5,"pb":1.5,"div":4.2,"cap":8000,  "bear":275,  "base":350,  "bull":440,  "upside":6.0, "flags":0},
    "CDM": {"pe":11.0,"pb":1.2,"div":4.5,"cap":5000,  "bear":520,  "base":660,  "bull":825,  "upside":6.0, "flags":0},
    "WAF": {"pe":14.5,"pb":2.2,"div":4.8,"cap":6500,  "bear":3500, "base":4400, "bull":5500, "upside":5.0, "flags":0},
    "LHM": {"pe":14.5,"pb":2.5,"div":4.2,"cap":16000, "bear":1520, "base":1900, "bull":2380, "upside":8.0, "flags":0},
    "GAZ": {"pe":16.5,"pb":3.1,"div":4.8,"cap":7000,  "bear":2940, "base":3700, "bull":4625, "upside":6.0, "flags":0},
    "ATL": {"pe":13.8,"pb":2.0,"div":4.5,"cap":3500,  "bear":65,   "base":82,   "bull":103,  "upside":7.0, "flags":0},
    "HPS": {"pe":24.5,"pb":4.0,"div":2.2,"cap":3800,  "bear":3100, "base":4000, "bull":5000, "upside":2.0, "flags":0},
    "LBV": {"pe":18.0,"pb":2.1,"div":2.8,"cap":4500,  "bear":4200, "base":5300, "bull":6625, "upside":4.0, "flags":0},
    "LES": {"pe":16.5,"pb":2.6,"div":4.8,"cap":3700,  "bear":148,  "base":185,  "bull":230,  "upside":6.0, "flags":0},
    "TQA": {"pe":18.5,"pb":3.8,"div":6.5,"cap":8500,  "bear":900,  "base":1150, "bull":1440, "upside":5.0, "flags":0},
    "MRL": {"pe":16.8,"pb":3.5,"div":4.5,"cap":7500,  "bear":195,  "base":250,  "bull":315,  "upside":6.0, "flags":0},
    "TMA": {"pe":15.5,"pb":3.0,"div":5.0,"cap":5000,  "bear":1450, "base":1850, "bull":2310, "upside":6.0, "flags":0},
    # ── Moyennes capitalisations (nouvelles) ─────────────────────────
    "ARD": {"pe":20.0,"pb":1.5,"div":5.5,"cap":3200,  "bear":365,  "base":465,  "bull":580,  "upside":6.0, "flags":0},
    "SAF": {"pe":13.5,"pb":1.8,"div":4.0,"cap":3000,  "bear":1000, "base":1270, "bull":1590, "upside":6.0, "flags":0},
    "OUL": {"pe":15.0,"pb":2.2,"div":3.0,"cap":2500,  "bear":1150, "base":1460, "bull":1825, "upside":6.0, "flags":0},
    "CIM": {"pe":13.5,"pb":2.0,"div":3.8,"cap":4000,  "bear":1200, "base":1540, "bull":1925, "upside":6.0, "flags":0},
    "CTM": {"pe":16.0,"pb":2.5,"div":3.5,"cap":1900,  "bear":1380, "base":1750, "bull":2190, "upside":6.0, "flags":0},
    "ZLD": {"pe":12.0,"pb":0.9,"div":3.5,"cap":1200,  "bear":350,  "base":445,  "bull":560,  "upside":6.0, "flags":1},
    "ALU": {"pe":13.0,"pb":1.8,"div":4.5,"cap":650,   "bear":880,  "base":1110, "bull":1390, "upside":6.0, "flags":0},
    "MGL": {"pe":11.0,"pb":1.2,"div":3.0,"cap":1500,  "bear":268,  "base":340,  "bull":425,  "upside":6.0, "flags":1},
    "DAR": {"pe":9.0, "pb":0.8,"div":2.0,"cap":2800,  "bear":88,   "base":112,  "bull":140,  "upside":7.0, "flags":2},
    "IMI": {"pe":19.0,"pb":1.4,"div":5.5,"cap":1800,  "bear":133,  "base":170,  "bull":213,  "upside":6.0, "flags":0},
    "DTT": {"pe":20.0,"pb":3.0,"div":2.5,"cap":2200,  "bear":375,  "base":475,  "bull":595,  "upside":6.0, "flags":0},
    # ── Petites capitalisations (nouvelles) ──────────────────────────
    "DSW": {"pe":14.0,"pb":2.0,"div":3.5,"cap":800,   "bear":350,  "base":445,  "bull":555,  "upside":5.0, "flags":0},
    "MOX": {"pe":12.5,"pb":1.6,"div":4.0,"cap":750,   "bear":300,  "base":380,  "bull":475,  "upside":5.0, "flags":0},
    "STR": {"pe":11.0,"pb":1.4,"div":3.5,"cap":600,   "bear":215,  "base":275,  "bull":344,  "upside":5.0, "flags":0},
    "TIM": {"pe":13.0,"pb":1.5,"div":3.0,"cap":500,   "bear":162,  "base":207,  "bull":258,  "upside":5.0, "flags":0},
    "SNP": {"pe":10.5,"pb":1.2,"div":3.5,"cap":1100,  "bear":890,  "base":1130, "bull":1415, "upside":5.0, "flags":1},
    "SLM": {"pe":12.0,"pb":1.8,"div":5.0,"cap":1200,  "bear":445,  "base":565,  "bull":706,  "upside":5.0, "flags":0},
    "JET": {"pe":13.5,"pb":1.5,"div":3.0,"cap":800,   "bear":324,  "base":415,  "bull":519,  "upside":6.0, "flags":0},
    "M2M": {"pe":18.0,"pb":2.5,"div":2.0,"cap":1500,  "bear":253,  "base":323,  "bull":404,  "upside":6.0, "flags":0},
    "INV": {"pe":14.0,"pb":1.8,"div":3.0,"cap":300,   "bear":100,  "base":128,  "bull":160,  "upside":5.0, "flags":0},
    "S2M": {"pe":15.0,"pb":2.0,"div":2.5,"cap":450,   "bear":150,  "base":191,  "bull":239,  "upside":5.0, "flags":0},
    "COL": {"pe":14.5,"pb":2.0,"div":4.0,"cap":1000,  "bear":74,   "base":93,   "bull":116,  "upside":6.0, "flags":0},
    "AFM": {"pe":13.0,"pb":1.7,"div":4.5,"cap":600,   "bear":484,  "base":615,  "bull":769,  "upside":5.0, "flags":0},
    "AGM": {"pe":12.5,"pb":1.5,"div":4.0,"cap":500,   "bear":3000, "base":3820, "bull":4775, "upside":5.0, "flags":0},
    "FNB": {"pe":11.0,"pb":1.3,"div":3.5,"cap":800,   "bear":733,  "base":935,  "bull":1169, "upside":5.0, "flags":0},
    "BAL": {"pe":12.0,"pb":1.5,"div":4.5,"cap":600,   "bear":190,  "base":240,  "bull":300,  "upside":5.0, "flags":0},
    # ── Tickers actifs (19) ──────────────────────────────────────────
    "CMT": {"pe":22.7,"pb":2.0,"div":0.50,"cap":8300,  "bear":4500,"base":5700, "bull":7125, "upside":13.9,"flags":0},
    "SMI": {"pe":24.8,"pb":1.4,"div":1.04,"cap":3550,  "bear":6900,"base":8800, "bull":11000,"upside":14.3,"flags":0},
    "CASH":{"pe":13.8,"pb":1.8,"div":3.2, "cap":2800,  "bear":244, "base":313,  "bull":392,  "upside":12.0,"flags":0},
    "MNG": {"pe":64.0,"pb":3.1,"div":0.27,"cap":178000,"bear":13000,"base":17000,"bull":22000,"upside":13.4,"flags":2},
    "AKD":{"pe":28.4,"pb":4.2,"div":0.8,"cap":6280,  "bear":535, "base":660,  "bull":750,  "upside":18.0,"flags":0},
    "SOT":{"pe":19.5,"pb":2.5,"div":2.8,"cap":1100,  "bear":322, "base":413,  "bull":516,  "upside":12.0,"flags":0},
    "SGTM":{"pe":16.2,"pb":1.9,"div":3.1,"cap":2800, "bear":724, "base":928,  "bull":1160, "upside":27.0,"flags":0},
    "MSA":{"pe":14.7,"pb":1.8,"div":4.2,"cap":3200,  "bear":558, "base":715,  "bull":894,  "upside":-13.0,"flags":0},
    "CFGB":{"pe":11.8,"pb":1.4,"div":2.5,"cap":1800, "bear":187, "base":239,  "bull":299,  "upside":17.0,"flags":1},
    "RIS":{"pe":10.2,"pb":0.9,"div":3.8,"cap":890,   "bear":208, "base":267,  "bull":334,  "upside":-20.0,"flags":2},
    "ADI":{"pe":22,  "pb":0.8,"div":1.2,"cap":8600,  "bear":374, "base":479,  "bull":599,  "upside":17.0,"flags":0},
    "VCNE":{"pe":12.4,"pb":1.6,"div":5.1,"cap":5200, "bear":331, "base":425,  "bull":531,  "upside":9.0, "flags":1},
    "CMGP":{"pe":13.1,"pb":1.3,"div":2.9,"cap":680,  "bear":272, "base":349,  "bull":436,  "upside":-3.0,"flags":1},
    "CSR":{"pe":8.9, "pb":0.7,"div":1.5,"cap":420,   "bear":121, "base":156,  "bull":195,  "upside":-15.0,"flags":2},
    "TGCC":{"pe":17.9,"pb":2.0,"div":2.2,"cap":3800, "bear":738, "base":946,  "bull":1182, "upside":27.0,"flags":0},
    "ADH":{"pe":7.2, "pb":0.6,"div":0.0,"cap":3200,  "bear":25.5,"base":32.8, "bull":41,   "upside":0.0, "flags":3},
    "SRM":{"pe":11.5,"pb":1.1,"div":0.5,"cap":310,   "bear":407, "base":522,  "bull":652,  "upside":8.0, "flags":4},
    "SNA":{"pe":8.2, "pb":0.7,"div":1.0,"cap":1100,  "bear":495, "base":540,  "bull":610,  "upside":-11.0,"flags":3},
    "RDS":{"pe":6.1, "pb":0.5,"div":0.0,"cap":280,   "bear":81,  "base":103,  "bull":129,  "upside":-38.0,"flags":4},
}

# ─────────────────────────────────────────────────────────────────────────────
# ⚠️ PLUS DE TABLE `SENTIMENT` — 28/10/2026, décision d'Abd Moutalib : « le
# corpus à supprimer et tout ce qui est NLP » (retrait en quatre lots ; ici le
# lot 2, le moteur). La table écrite en dur (corpus WhatsApp arrêté au
# 02/07/2026) et son chargement depuis `whatsapp_analysis/output/*.csv` sont
# retirés. Le pilier pesait 0 depuis le 25/09 et ses bonus étaient gelés depuis
# le 29/09 : la note, le signal et la confiance n'en dépendaient plus.
# L'historique du dépôt garde la table. Garde-fou : tests/test_retrait_nlp.py.
# ─────────────────────────────────────────────────────────────────────────────


# 26/12/2026 (accord d'Abd Moutalib) : les prévisions de l'export IDBourse DATA+ du
# 01/07/2026 ne sont plus publiées — six mois d'âge, avant les comptes du S1, jamais
# recoupées. Fichier gardé : archive/donnees/idbourse_dataplus_2026-07-01.json.

# ─────────────────────────────────────────────────────────────────────────────
# CONNECTEUR IDBOURSE / MÉDIAS24
# ─────────────────────────────────────────────────────────────────────────────

def idb_get(endpoint, timeout=10):
    # Depuis le 05/08/2026 (~12h Casablanca), IDBourse contrôle la provenance :
    # sans Referer, /api/proxy/* renvoie HTTP 403 {"error":"Forbidden"} — d'où
    # "IDBourse: 0/77 tickers reçus" et le basculement de tout le moteur sur les
    # fallbacks. Le Referer de la page publique suffit à rétablir l'accès.
    hdrs = {**HEADERS, "Referer": f"{IDB_BASE}/masi", "Origin": IDB_BASE,
            "Accept": "application/json, text/plain, */*"}
    try:
        r = requests.get(f"{IDB_BASE}{endpoint}", headers=hdrs, timeout=timeout)
        if r.status_code == 200:
            return r.json()
        logger.warning(f"IDBourse {endpoint}: HTTP {r.status_code} — {r.text[:80]}")
    except Exception as e:
        logger.debug(f"IDBourse {endpoint}: {e}")
    return None

def med_get(params, timeout=12):
    try:
        r = requests.get(MED_BASE, params={**params, "format": "json"},
                         headers=HEADERS, timeout=timeout)
        if r.status_code == 200 and len(r.text) > 20:
            return r.json()
    except Exception as e:
        logger.debug(f"Médias24 {params.get('method')}: {e}")
    return None

def fetch_med24_quote(ticker):
    """Cours individuel Médias24 via getStockInfo (prix live + volume du jour)."""
    isin = ISIN_MAP.get(ticker)
    if not isin:
        return None
    data = med_get({"method": "getStockInfo", "ISIN": isin})
    r = (data or {}).get("result")
    if not r:
        return None
    try:
        price = float(r.get("cours") or 0)
        if price <= 0:
            return None
        return {
            "price": price,
            "chg":   float(r.get("variation") or 0),
            "vol":   int(float(r.get("volume") or r.get("volumeEchange") or 0)),
            "open":  float(r.get("ouverture") or price),
        }
    except Exception:
        return None

def _cloture_precedente(df, asof):
    """Dernière clôture STRICTEMENT antérieure à la séance `asof`.

    `.iloc[-1]` ne convient pas : l'étape 6c écrit la bougie de la séance en
    cours à la fin de chaque run, si bien que dès le second run du jour la
    dernière bougie EST la séance cotée. Comparer le prix à elle-même donnait
    une variation de 0,00% sur tout le marché.
    """
    if df is None or "c" not in df:
        return None
    serie = df["c"]
    if asof and "d" in df:
        serie = df.loc[df["d"].astype(str) < asof, "c"]
    elif len(df) > 1:
        serie = df["c"].iloc[:-1]
    serie = pd.to_numeric(serie, errors="coerce").dropna()
    return float(serie.iloc[-1]) if len(serie) else None


def _idb_cours(valeur):
    """« 1 742,00 » → 1742.0 ; vide, « - », nul ou illisible → None."""
    s = re.sub(r"\s", "", str(valeur or "")).replace(",", ".")
    try:
        return float(s) or None
    except ValueError:
        return None


def fetch_all_idb():
    """Toutes les cotations IDBourse en un seul appel.

    Champs IDBourse confirmés :
      dernier_cours  — prix (float)
      variation      — % variation (float, 53/86 non-nuls en séance)
      volume_en_titres — nb titres échangés (string "3 726", espaces à supprimer)
      volume         — montant en DH (NE PAS utiliser pour le nb de titres)
      ouverture      — prix d'ouverture (string "181,10", virgule décimale)
      url            — contient le code BVC : .../instruments/CSR → extrait "CSR"
      updated_at     — date de la séance cotée (≠ date du run)

    Renseigne au passage IDB_ASOF, la date de séance de la source. Sans elle
    on ne peut pas distinguer « le marché a coté aujourd'hui » de « la source
    ressert la dernière clôture », les deux renvoyant exactement le même prix.
    """
    global IDB_ASOF
    data = idb_get("/api/proxy/get_all_data")
    if not isinstance(data, list):
        return {}
    dates = sorted({str(d["updated_at"])[:10] for d in data if d.get("updated_at")})
    IDB_ASOF = dates[-1] if dates else ""
    # IDBourse sert plusieurs lignes pour un même instrument, sous des raisons
    # sociales successives et avec des dates de séance différentes :
    #   AGMA   → 6860 (07/08)  et  6700 (05/08)
    #   LHM    → « Holcim Maroc S.A » 1750 (05/08) et « LAFARGEHOLCIM MAROC »
    #            1800 (03/06)
    # Le code gardait la dernière ligne rencontrée, soit une fois sur deux la
    # plus ancienne. On trie par date de séance pour que la plus récente écrase.
    data = sorted(data, key=lambda d: str(d.get("updated_at") or ""))
    out = {}
    for d in data:
        if not d.get("name") or not d.get("dernier_cours"):
            continue
        # La date de séance de la ligne est conservée telle quelle. Une ligne
        # antérieure à IDB_ASOF n'est pas la cotation du jour mais un reliquat
        # non rafraîchi : elle ne doit pas primer sur les chandelles (Holcim
        # restait à 1750 du 05/08 alors que la clôture du 07/08 valait 1800).
        # On ne la jette plus pour autant — c'est le dernier cours réellement
        # coté, et il vaut mieux que le statique pour un titre peu liquide
        # comme Diac Salaf. Le consommateur arbitre, et marque `stale`.
        # Extraire le code BVC depuis l'URL (.../instruments/CODE)
        # `or ""` volontaire : IDBourse renvoie url:null sur certains titres
        # (DIAC SALAF, STROC, HOLCIM) — .get("url","") laisserait passer None.
        url = d.get("url") or ""
        ticker_from_url = url.split("/instruments/")[-1].upper() if "/instruments/" in url else ""
        # Le code de l'URL est le ticker OFFICIEL BVC, qui n'est pas toujours
        # le nôtre. Le traduire AVANT de le chercher dans ISIN_MAP, sinon :
        #   — un code inconnu de nous fait rejeter la ligne (SID=Sonasid,
        #     SBM=Bs.Maroc, ZDJ=Zellidja… 29 titres perdus silencieusement) ;
        #   — pire, un code qui existe chez nous mais désigne une AUTRE société
        #     écrase la bonne. C'est le cas de SNA : BVC l'attribue à Stokvis,
        #     nous à Sonasid. Sonasid affichait donc 74 DH au lieu de 2000.
        # IDB_TICKER_MAP est déjà la table de correspondance officielle (02/07).
        sym = IDB_TICKER_INV.get(ticker_from_url, ticker_from_url)
        if not (sym and sym in ISIN_MAP):
            n = d["name"].upper()
            sym = IDB_NAME_MAP.get(n, n)
            if sym not in ISIN_MAP:
                continue
        try:
            # volume_en_titres = "3 726" (nombre de titres, espaces à supprimer)
            vol_str = str(d.get("volume_en_titres") or "0").replace(" ", "").replace(" ", "").replace(",", "")
            vol_int = int(float(vol_str)) if vol_str and vol_str not in ("0", "-", "") else 0
            # ouverture : "181,10", mais aussi "1 742,00" au-delà du millier et
            # "-" quand la séance n'a pas ouvert. Ne pas retirer l'espace des
            # milliers faisait lever ValueError, et l'except emportait TOUTE la
            # ligne : Holcim disparaissait du batch pour un séparateur.
            opn_str = (str(d.get("ouverture") or "")
                       .replace(" ", "").replace(" ", "").replace(",", "."))
            opn_val = float(opn_str) if opn_str and opn_str != "-" else None
            # capitalisation_boursiere est en DH ; le terminal l'affiche en
            # millions. C'est la seule capitalisation calculée sur le cours du
            # jour — celle de FOND_DATA est figée depuis des mois.
            cap_str = (str(d.get("capitalisation_boursiere") or "")
                       .replace(" ", "").replace(" ", "").replace(",", "."))
            try:
                cap_mdh = round(float(cap_str) / 1e6) if cap_str and cap_str != "-" else None
            except ValueError:
                cap_mdh = None
            out[sym] = {
                "price": float(d["dernier_cours"]),
                "chg":   float(d.get("variation") or 0),
                "open":  opn_val,
                "high":  _idb_cours(d.get("haut")),
                "low":   _idb_cours(d.get("bas")),
                "vol":   vol_int,
                "cap":   cap_mdh,
                "asof":  str(d.get("updated_at") or "")[:10],
            }
        except (ValueError, TypeError):
            continue
    if out:
        mapping_str = "  ".join(
            f"{s}={v['price']}(chg={v['chg']:+.2f}%,vol={v['vol']})"
            for s, v in list(out.items())[:8]
        )
        logger.info(f"IDBourse [{len(out)} tickers]: {mapping_str}")
    return out

def prendre_prix_live(ligne, seance):
    """Porte d'entrée de la chaîne de repli (R3) : la ligne live est-elle utilisable ?

    Renvoie (price, chg, open, src_prix, prix_asof, perime). Un prix nul signifie
    que la ligne est rejetée et que la chaîne de repli doit prendre le relais —
    chandelles, historique, puis fichiers figés.

    `perime` distingue les deux raisons d'un prix nul : la source n'avait rien,
    ou elle avait une ligne trop ancienne. La différence compte plus bas dans la
    chaîne — un dernier repli `idbourse_perime` réutilise le cours écarté ici,
    en l'annonçant honnêtement pour ce qu'il est.

    ⚠️ **Une ligne antérieure à la séance de référence est rejetée**, même si
    elle porte un prix. Règle établie le 10/08 : les sources conservent des
    reliquats non rafraîchis — Holcim et Stroc sont restés au 05/08 pendant des
    jours. Les laisser passer affichait un cours périmé comme dernier connu,
    sans que rien ne le signale.

    ⚠️ Rejeter, ce n'est pas jeter la donnée : c'est refuser de l'annoncer comme
    fraîche. La chaîne de repli retrouvera généralement le même cours via les
    chandelles, mais avec la bonne date et le bon `source_prix`. La différence
    est invisible sur le chiffre et décisive sur ce que le terminal en dit.

    `src_prix` reste vide quand le prix est nul : c'est ce vide qui déclenche
    les replis successifs plus bas dans la boucle.

    ⚠️ Le `chg = 0.0` d'une ligne périmée n'est qu'un BOUCHE-TROU de calcul
    (la ligne est rejetée, son prix vaut 0) : les gardes arithmétiques qui
    suivent (plafond R10, recalcul depuis les chandelles) attendent un nombre.
    Il n'est jamais publié comme tel — depuis le 22/10/2026, un cours retenu
    antérieur à la séance de référence sort avec `chg: null` et `open: null`
    (`non_cote_a_la_seance`, juste avant la neutralisation ISIN).
    """
    asof = ligne.get("asof") or ""
    perime = bool(seance and asof and asof < seance)
    price = 0 if perime else (ligne.get("price") or 0)
    return (
        price,
        0.0 if perime else ligne.get("chg", 0),
        None if perime else ligne.get("open"),
        (ligne.get("src") or "idbourse") if price else "",
        (asof or seance) if price else "",
        perime,
    )


def recalculer_variation(ticker, price, chg, candles, seance, asof_prix="",
                         reference_servie=None, dividendes=None):
    """Recalcule la variation depuis la dernière clôture connue. Renvoie `chg`.

    Les sources renvoient parfois `variation=0` alors que le cours a bougé —
    IDBourse sert le cours de référence de la veille comme cours du jour pour
    les titres peu échangés (R9). La clôture précédente, elle, est dans nos
    chandelles et ne ment pas.

    ⚠️ Garde-fou R10 : la BVC plafonne la variation à ±10 % par séance. Au-delà,
    ce n'est jamais un mouvement réel mais un cours de référence erroné — on
    garde 0 et on alerte, plutôt que d'afficher une variation impossible qui
    ferait paniquer un lecteur.

    ⚠️ Le seuil de 0,01 DH évite de recalculer pour un écart d'arrondi : sans
    lui, chaque run réécrirait une variation infinitésimale et journaliserait
    une correction qui n'en est pas une.
    """
    # ⚠️ Un titre SUSPENDU sort d'ici inchangé, et c'est le cœur du problème.
    #
    # `chg=0` avec `vol=0` est la signature que R9 traque comme une donnée non
    # rafraîchie. Sur un titre suspendu, c'est LA VÉRITÉ : il n'a pas coté, il
    # n'a donc pas varié. Le remède de R9 — recalculer depuis la dernière
    # clôture connue — fabrique alors une variation à partir d'un écart vieux
    # de deux mois : CMT ressortait à −3,35 %, l'écart entre le cours diffusé
    # (4 350) et sa dernière séance échangée (4 501 le 16/07).
    #
    # C'est la troisième voie de calcul de `chg` qu'il a fallu neutraliser. La
    # leçon est celle de la famille 11 : R9 sait reconnaître la SIGNATURE d'une
    # suspension, mais pas la distinguer d'une panne de rafraîchissement — et
    # son correctif, appliqué au mauvais cas, aggrave ce qu'il devait réparer.
    # ⚠️ « maintenant », pas « à la date de la séance de référence » : même
    # circularité que partout ailleurs. Sur un titre suspendu, la séance de
    # référence précède forcément la suspension.
    if _suspendu_maintenant(ticker):
        return 0.0

    # ⚠️ ET LE JOUR DE LA REPRISE, LA CLÔTURE PRÉCÉDENTE N'EST PLUS LA RÉFÉRENCE.
    #
    # C'est ici que le 0,00 % du 16/09 se fabriquait, et nulle part ailleurs :
    # cette fonction est le dernier écrivain de `chg`. Elle comparait les
    # 2 438 de la reprise aux 4 350 diffusés pendant la suspension, trouvait
    # −43,95 %, et son garde-fou R10 rendait 0. Trois raisonnements justes
    # aboutissant à un chiffre faux — R9 interdit ce zéro-là.
    #
    # La référence retenue par l'opérateur est au registre, adossée au
    # bulletin. Ce n'est pas un ajustement de série : aucune bougie n'est
    # touchée, seule la variation DU JOUR de la reprise change de base.
    _ref = reference_de_reprise(ticker, asof_prix or seance or "")
    if _ref and price and price > 0:
        return round((price - _ref) / _ref * 100, 2)

    # ⚠️ LE JOUR DE L'ADMISSION, IL N'Y A PAS DE CLÔTURE PRÉCÉDENTE — 08/12/2026.
    #
    # Label Vie Groupe (LBG) cote pour la première fois le 15/12/2026 : aucune
    # bougie avant ce jour, donc la suite de cette fonction rendait le `chg` de
    # la source tel quel. Une source servant 5 100 avec chg=0 et vol=120
    # faisait publier 0,00 % au lieu de +1,61 % sur le cours d'admission de
    # 5 019 — le zéro que R9 interdit. La référence de la séance 1 est le cours
    # d'admission inscrit au registre, avec sa pièce (INTRODUCTIONS).
    _ref_adm = reference_d_admission(ticker, asof_prix or seance or "")
    if _ref_adm and price and price > 0:
        calcule = round((price - _ref_adm) / _ref_adm * 100, 2)
        # Plafond de la séance 1 : ±20 % (cinq premières séances), sur CETTE base.
        _plafond = plafond_variation_pct(ticker, asof_prix or seance)
        if abs(calcule) > _plafond:
            logger.warning(
                f"  {ticker}: variation sur le cours d'admission {calcule:+.2f}%"
                f" > ±{_plafond:.0f}% — cours suspect (prix={price}, admission={_ref_adm})")
            return 0.0
        if calcule != chg:
            _avant = "—" if chg is None else f"{chg:+.2f}%"
            logger.info(f"  {ticker}: chg corrigé {_avant} → {calcule:+.2f}%"
                        f" (prix={price}, cours d'admission={_ref_adm})")
        return calcule

    if candles is None or len(candles) < 1 or not price or price <= 0:
        return chg
    try:
        veille = _cloture_precedente(candles, seance) or 0
    except Exception:
        return chg
    # Un dividende détaché depuis notre dernière clôture : la Bourse a baissé la
    # référence d'autant (IMI, 21/12/2026).
    _ref_div = reference_ex_dividende(ticker, candles, veille, asof_prix or seance,
                                      reference_servie, dividendes)
    if _ref_div:
        logger.info(f"  {ticker}: dividende détaché — variation calculée sur la référence"
                    f" {_ref_div} (dernière clôture {veille})")
        veille = _ref_div
        # Sous le centime, la variation est nulle : celle de la source ou
        # celle calculée plus haut sur la clôture d'avant ne vaut plus.
        if abs(price - veille) <= 0.01:
            return 0.0
    if veille <= 0 or abs(price - veille) <= 0.01:
        return chg
    calcule = round((price - veille) / veille * 100, 2)
    # 17/11/2026 : ±20 % pendant les cinq premières séances d'une introduction
    # inscrite au registre (bvc_config.INTRODUCTIONS), ±10 % sinon (R10).
    _plafond = plafond_variation_pct(ticker, asof_prix or seance)
    if abs(calcule) > _plafond:
        logger.warning(
            f"  {ticker}: variation calculée {calcule:+.2f}% > ±{_plafond:.0f}%"
            f" — cours de référence suspect (prix={price}, ref={veille})")
        return 0.0
    if calcule != chg:
        # ⚠️ `chg` peut valoir None (source muette sur la variation) : le
        # format `:+.2f` levait alors une TypeError dans le journal (03/11/2026).
        _avant = "—" if chg is None else f"{chg:+.2f}%"
        logger.info(f"  {ticker}: chg corrigé {_avant} → {calcule:+.2f}%"
                    f" (prix={price}, clôture_j-1={veille})")
    return calcule


# Nombre de séances qu'il faut avoir cotées APRÈS une reprise pour que les
# indicateurs techniques décrivent de nouveau le titre. Vingt : c'est la plus
# longue des fenêtres courtes (MA20), et elle couvre le RSI de 14.
SEANCES_APRES_REPRISE = 20


def reference_de_reprise(ticker: str, jour: str) -> float | None:
    """La référence retenue par l'opérateur le jour où un titre reprend.

    ⚠️ CE JOUR-LÀ, LA CLÔTURE D'AVANT NE SERT PLUS DE POINT DE COMPARAISON.
    Minière Touissit a été suspendue le 17/07 sur 4 501, son cours diffusé est
    resté 4 350 pendant deux mois, et elle a repris le 16/09 à 2 438. Comparer
    2 438 à 4 350 donne −43,95 % : un chiffre qui ne décrit aucun échange, mais
    le changement de référence décidé lors de la reprise.

    Le garde-fou de R10 rabotait cette valeur à 0,00 %, et le terminal publiait
    donc « inchangé » un jour où le titre avait fait +9,97 %. R9 l'interdit
    explicitement : jamais de 0 % sans vérification.

    ⚠️ CE N'EST PAS UN AJUSTEMENT DE SÉRIE. Les cours d'avant restent ce qu'ils
    étaient — aucune bougie n'est retouchée. Seule la variation DU JOUR DE LA
    REPRISE se calcule sur la référence que le bulletin implique, et elle est
    inscrite au registre avec sa pièce.
    """
    for p in SUSPENSIONS.get(ticker, []):
        if p.get("reprise") and jour == p["reprise"]:
            ref = p.get("reference_impliquee")
            if ref and float(ref) > 0:
                return float(ref)
    return None


def reference_d_admission(ticker: str, jour: str) -> float | None:
    """Le cours d'admission, le jour même de la première cotation ; None sinon.

    ⚠️ CE JOUR-LÀ, IL N'Y A PAS DE CLÔTURE PRÉCÉDENTE. La variation de la
    séance 1 se lit contre le cours d'admission fixé par la Bourse
    (`INTRODUCTIONS[t]["prix"]`, inscrit avec sa pièce) : 5 019,00 MAD pour
    Label Vie Groupe le 15/12/2026 (avis AV-2026-149), 143,00 pour NRJ le
    16/11, 341,00 pour LPH le 25/11.

    Même nature que `reference_de_reprise` : aucune bougie n'est touchée,
    seule la variation DU JOUR de l'admission prend cette base. Le lendemain,
    la clôture de la séance 1 redevient la référence ordinaire.
    """
    e = INTRODUCTIONS.get(ticker) or {}
    if not jour or str(jour)[:10] != e.get("date"):
        return None
    try:
        prix = float(e.get("prix") or 0)
    except (TypeError, ValueError):
        return None
    return prix if prix > 0 else None


def _charger_dividendes_detaches(chemin: Path | None = None) -> dict:
    """Le calendrier des détachements ({ticker: [{detachement, montant_ajuste_split…}]})."""
    f = chemin or Path(__file__).parent / "datasets" / "dividendes_bvc.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("dividendes") or {}
    except (OSError, ValueError, AttributeError) as e:
        logger.warning(f"calendrier des dividendes illisible ({e}) — variation non ajustée des détachements")
        return {}


def reference_ex_dividende(ticker, candles, veille, jour, servie=None, dividendes=None):
    """La base de la variation quand un dividende a été DÉTACHÉ entre notre
    dernière clôture (exclue) et la séance `jour` (incluse) ; None sinon.

    ⚠️ 22/12/2026 — IMMORENTE INVEST. Dividende de 1,00 DH détaché le 21/12 : la
    Bourse a ramené la référence de 91,69 à 90,69 (bulletin de la cote du
    21/12, colonne « cours de référence »). Le moteur est resté sur la clôture
    de 91,69 : à 91,00 il publiait −0,75 % au lieu de +0,34 %. Le contrôle de
    chaîne a refusé la séance, à juste titre — et la séance refusée n'étant pas
    enregistrée, la base est restée fausse le 22/12 (91,69 au lieu de 91,00) :
    le refus s'entretenait seul. D'où la fenêtre « depuis notre dernière
    clôture » et non « le jour même ».

    Base retenue : la référence SERVIE par l'opérateur pour cette séance ; à
    défaut, notre dernière clôture moins les dividendes détachés depuis.

    Le détachement se lit au calendrier (R11), il ne se déduit pas d'un écart
    de cours. AUCUNE bougie n'est touchée : seule la variation change de base.
    """
    if not veille or veille <= 0 or not jour or candles is None or "d" not in candles:
        return None
    jour = str(jour)[:10]
    avant = [str(d)[:10] for d in candles["d"] if str(d)[:10] < jour]
    if not avant:
        return None
    derniere = max(avant)
    if dividendes is None:
        dividendes = _charger_dividendes_detaches()
    try:
        total = sum(float(x.get("montant_ajuste_split") or x.get("montant") or 0)
                    for x in dividendes.get(ticker) or []
                    if derniere < str(x.get("detachement") or "")[:10] <= jour)
    except (TypeError, ValueError):
        return None
    if total <= 0:
        return None
    if servie and float(servie) > 0:
        return float(servie)
    base = round(veille - total, 2)
    return base if base > 0 else None


def _reprise_sur_reference_inscrite(ticker: str) -> bool:
    """Le registre SUSPENSIONS porte-t-il, pour ce titre, une reprise sur une
    référence remise à neuf (`reference_impliquee`) ? Seul ce fait, établi sur
    pièce, autorise une valeur servie à contredire notre dernier cours (CMT,
    16/09/2026). R11 : on le lit, on ne le déduit pas."""
    return any(p.get("reprise") and p.get("reference_impliquee")
               for p in SUSPENSIONS.get(ticker, []))


def reprise_trop_recente(ticker: str, df_candles) -> int | None:
    """Combien de séances depuis la reprise de cotation, ou None si sans objet.

    ⚠️ CE CONTRÔLE VIENT DU 16/09/2026, ET IL ÉTAIT URGENT. Ce jour-là, Minière
    Touissit a repris sa cotation après deux mois de suspension pour OPA — à
    2 438 DH, sur UN titre échangé, contre 4 350 à la dernière séance de
    juillet. L'opérateur avait remis la référence à 2 217 : ce n'est pas une
    chute de 44 %, c'est un autre point de départ.

    Le moteur a alors publié **ACHETER ★★ avec une confiance de 5 sur 5**. Il
    avait ses raisons, et elles étaient toutes fausses de la même façon : le
    cours était frais, les fondamentaux présents, la série longue de 681
    bougies — mais RSI, MA20, MA50 et MA200 décrivaient encore le régime de
    prix d'avant la suspension, deux fois plus haut. Un cours très au-dessous
    de ses moyennes se lit « survendu », donc « acheter ».

    ⚠️ Le garde-fou existant ne pouvait pas le voir : `neutraliser_si_isin_suspect`
    cherche un facteur 3 entre le prix et la MA20, et l'écart n'était que de
    1,65. Le facteur 3 attrape une identité croisée ; il n'attrape pas un
    changement de référence.

    Tant que la série ne porte pas assez de séances POSTÉRIEURES à la reprise,
    ses indicateurs ne décrivent pas le titre qui cote aujourd'hui. On ne les
    corrige pas — on les retire, et le signal s'abstient.

    ⚠️ 03/11/2026 (accord R8/R11) : seule une reprise à RÉFÉRENCE REMISE À NEUF
    (`reference_impliquee` au registre) déclenche cette abstention, et
    seulement si elle précède la date d'analyse — voir
    `bvc_config.derniere_reprise_remise_a_neuf`. MNG, repris le 03/11 sur sa
    clôture du 29/10, n'est pas concerné.
    """
    reprise = derniere_reprise_remise_a_neuf(ticker, date_analyse())
    if reprise is None:
        return None
    try:
        dates = [str(d)[:10] for d in df_candles["d"]] if df_candles is not None else []
    except Exception:
        return None
    apres = [d for d in dates if d >= reprise]
    return len(apres) if len(apres) < SEANCES_APRES_REPRISE else None


def reancrer_extremes_du_cache(cache: dict, maintenant) -> list:
    """Recale les extrêmes glissants (52 semaines, 90 jours) de TOUTES les
    entrées du cache à `maintenant`, la date que porte `_updated`.

    03/11/2026 : sans ce recalage, les titres non synchronisés gardaient les
    extrêmes de la veille sous un horodatage du jour (33 titres au 03/11).
    Même règle que la synchronisation (`extremes_glissants`) : calcul sur la
    copie stockée ; une fenêtre non couverte laisse la valeur en place.
    Rend la liste des titres modifiés.
    """
    from recalculer_cache import extremes_glissants
    modifies = []
    for t, e in cache.items():
        if t.startswith("_") or not isinstance(e, dict) or not e.get("candles"):
            continue
        x = extremes_glissants(e["candles"], maintenant=maintenant,
                               serie_complete=len(e["candles"]) >= (e.get("n_candles") or 10**9))
        if x and any(e.get(k) != v for k, v in x.items()):
            e.update(x)
            modifies.append(t)
    return modifies


def neutraliser_si_isin_suspect(ticker, price, rsi, ma20, ma50, h90, l90):
    """Neutralise les indicateurs quand le prix et la MA20 sont incohérents.

    Renvoie le sextuplet (rsi, ma20, ma50, h90, l90, suspect).

    Une moyenne mobile qui s'écarte du prix d'un facteur 3 ne décrit pas le même
    instrument : c'est la signature d'un ISIN erroné, où l'on croise le cours
    d'une société avec l'historique d'une autre. Le cas d'école est Sothema —
    cours réel autour de 360 DH, MA20 à 1 666 DH par un ISIN faux.

    Le facteur 3 est délibérément large. La BVC plafonnant les variations à
    ±10 % par séance, une MA20 ne peut pas s'éloigner du prix de plus de
    quelques dizaines de pourcents en fonctionnement normal ; un facteur 3
    n'arrive jamais par le marché.

    ⚠️ On neutralise plutôt que d'écarter le titre : le prix, lui, peut être
    juste. Ce sont les indicateurs techniques dérivés de l'historique qui sont
    contaminés. Le drapeau `suspect` renvoyé plafonne la confiance à 1 dans
    `_meta_ticker`, ce qui fait griser le signal — sans ce câblage, le titre
    gardait 5 sur 5 et affichait un ACHETER en couleur pleine.
    """
    if not (price and price > 0 and ma20 and ma20 > 0):
        return rsi, ma20, ma50, h90, l90, False
    if not (ma20 > 3.0 * price or price > 3.0 * ma20):
        return rsi, ma20, ma50, h90, l90, False

    logger.warning(
        f"  {ticker}: ANOMALIE ISIN — MA20={ma20} vs prix={price} "
        f"(ratio {max(ma20, price) / min(ma20, price):.1f}x) — "
        f"indicateurs resetés à neutres")
    # ⚠️ « NEUTRALISER » = RETIRER, pas remplacer — 29/09/2026. Cette
    # fonction rendait RSI 50, MA20 = MA50 = cours, extrêmes à ±15 % : des
    # valeurs INVENTÉES, que calc_score_tech lisait comme des mesures (RSI
    # « sain » +1, position « médiane » +0,4). Une donnée absente s'abstient.
    return (None, None, None, None, None, True)


def fusionner_cotations(live_prices, idb_asof, cdg=None, bmce=None, lignes_cdg=None,
                        derniere_bougie=None):
    """Fusionne les trois sources de cotation. Renvoie la séance de référence.

    ⚠️ `live_prices` est modifié SUR PLACE — il arrive rempli par IDBourse et
    ressort enrichi. Seule la séance de référence est renvoyée, parce qu'elle
    peut avancer si CDG cote plus frais qu'IDBourse.

    ORDRE DE LA CHAÎNE : CDG → BMCE → IDBourse (R3).

    CDG passe en PREMIÈRE source depuis le 27/08/2026, sur trois constats :
    c'est une société de bourse agréée là où IDBourse est une plateforme
    d'information qui lit elle-même une copie ; son univers EST celui de la BVC
    (80 titres sur 81 appariés) ; et elle laisse les champs VIDES quand un titre
    n'a pas coté, au lieu de rediffuser la veille comme s'il s'agissait du jour
    — c'était la source de la moitié de nos incidents de séance fantôme.

    ⚠️ IDBourse reste indispensable : elle est la SEULE à fournir la
    capitalisation boursière, absente des 26 champs de CDG. D'où le `cap`
    récupéré sur la ligne IDBourse à chaque fusion.

    BMCE est le troisième maillon et le seul réellement indépendant : CDG et
    Wafabourse partagent l'éditeur `nt-soft.ma`, la convention de champs et
    jusqu'à la faute de frappe « CoursDeReferance ». Leur accord ne prouve donc
    rien. BMCE ne prime pas sur CDG — elle comble ce que CDG ne cote pas.

    L'arbitrage se fait ligne par ligne et par la DATE, jamais par la
    préférence : si CDG prend du retard un jour, IDBourse reprend la main
    d'elle-même. C'est ce mécanisme, dans l'autre sens, qui a sauvé la séance
    du 27/08.

    `cdg`, `bmce`, `lignes_cdg` et `derniere_bougie` ne sont explicites que
    pour les tests, qui ne doivent jamais toucher le réseau ni le disque. En
    production, les sources sont interrogées ici.
    """
    if cdg is None:
        cdg = fetch_all_cdg()
        if not cdg:
            cdg, lignes_cdg = _relais_officiel()
    if derniere_bougie is None:
        derniere_bougie = _derniere_bougie_stockee
    cdg_asof = ""

    if cdg:
        repris = complete = 0
        for sym, v in cdg.items():
            idb = live_prices.get(sym) or {}
            # La capitalisation vient d'IDBourse quoi qu'il arrive : CDG ne la
            # publie pas, et la perdre viderait le classement par taille.
            fusion = {**v, "src": v.get("src") or "cdg", "cap": idb.get("cap")}
            if v["asof"] >= (idb.get("asof") or ""):
                live_prices[sym] = fusion
                repris += 1
            else:
                complete += 1
        # Titres connus d'IDBourse mais absents de CDG : ils gardent leur ligne
        # IDBourse, datée, que la chaîne de repli traitera selon sa fraîcheur.
        absents = [s for s in live_prices if s not in cdg]
        cdg_asof = max(v["asof"] for v in cdg.values())
        logger.info(f"CDG première source : {repris} titres retenus, "
                    f"{complete} plus anciens qu'IDBourse, "
                    f"{len(absents)} titres hors de son périmètre")
        if not idb_asof or cdg_asof > idb_asof:
            if idb_asof:
                logger.warning(f"IDBourse en retard (séance {idb_asof}) — "
                               f"séance de référence portée au {cdg_asof} par CDG")
            idb_asof = cdg_asof
    else:
        logger.warning("CDG Capital Bourse muette — IDBourse reste la source de tête")
        _relais_idbourse(live_prices, idb_asof, derniere_bougie)

    # BMCE n'est interrogée que si CDG a répondu : ses libellés sont appariés
    # contre la table officielle que CDG fournit. Sans elle, l'appariement par
    # raison sociale n'a pas de référence, et un appariement faux est pire
    # qu'un appariement manquant (R2).
    if cdg:
        source_lignes = _cdg_lignes if lignes_cdg is None else lignes_cdg
        libelles = {_normaliser_libelle(r["Libelle"]):
                    IDB_TICKER_INV.get(str(r.get("Symbol") or "").upper())
                    for r in source_lignes if r.get("Libelle")}
        libelles = {k: v for k, v in libelles.items() if v}
        if bmce is None:
            bmce = fetch_all_bmce(libelles)
        comble = double = refuse = 0
        # ⚠️ BMCE REDIFFUSE LA DERNIÈRE TRANSACTION D'UN TITRE QUI N'A PAS
        # COTÉ — 30/09/2026. Sa page ne porte pas de date, seulement l'heure du
        # dernier échange : `_bmce_parser` date chaque ligne du jour du relevé.
        # Un titre qui n'a pas échangé depuis vendredi y figure avec la
        # transaction de vendredi, et nous l'écrivions comme séance du jour.
        # Prouvé sur la séance du 29/09 par le bulletin CDG : les 12 bougies
        # identiques à la veille (M2M 391/391/390/390 pour 51 titres, trois
        # jours de suite) sont EXACTEMENT 12 des titres que le bulletin déclare
        # non cotés — cours 0,00, quantité 0, heure « NaN ». Aucune autre.
        # Relevé dans les chandelles : 4 répétitions le 22/09, puis 6, 10, 15,
        # 15 et 12 le 29.
        #
        # Deux preuves, dans cet ordre :
        #  1. CDG, À JOUR, déclare le titre non coté : `Cours` vide, seul le
        #     cours de référence est rempli. C'est un fait de la source de
        #     tête, pas une déduction.
        #  2. À défaut (CDG en retard, le cas du 17/09), la ligne BMCE est
        #     IDENTIQUE — ouverture, extrêmes ET quantité — à notre dernière
        #     bougie d'une séance antérieure. Une vraie séance ne reproduit
        #     pas au titre près la quantité échangée de la précédente.
        #
        #     ⚠️ LE COURS N'ENTRE PAS DANS LA COMPARAISON (15/12/2026). Le
        #     cours BMCE est le DERNIER ÉCHANGE ; notre bougie porte la
        #     CLÔTURE officielle. Les 27 fausses bougies du 11/12 avaient
        #     l'ouverture, les extrêmes et la quantité du 10/12 sur 27/27, et
        #     un cours différent sur 27/27 : comparer le cours les laissait
        #     toutes passer. Sur tout l'historique des chandelles (15 359
        #     paires de séances échangées depuis le 01/01/2026), aucune vraie
        #     séance n'a reproduit ouverture, extrêmes et quantité avec une
        #     autre clôture. La garde horaire de `_bmce_parser` ne couvre pas
        #     un relevé de 15h45 ou de 18h00 sur une page restée à la veille ;
        #     celle-ci, si.
        non_cotes_cdg = {
            IDB_TICKER_INV.get(str(r.get("Symbol") or "").upper())
            for r in source_lignes
            if r.get("Cours") in ("", None) and r.get("Symbol")}
        non_cotes_cdg.discard(None)
        rediffusions, ecartes = [], set()
        for sym, v in bmce.items():
            actuel = live_prices.get(sym) or {}
            a_act = str(actuel.get("asof") or "")[:10]

            if v["asof"] < a_act:
                continue                      # plus ancienne : jamais

            if sym in non_cotes_cdg and cdg_asof and cdg_asof >= v["asof"]:
                rediffusions.append(f"{sym} (non coté selon CDG)")
                ecartes.add(sym)
                continue
            b = derniere_bougie(sym)
            if (b and str(b.get("d") or "")[:10] < v["asof"]
                    and (v.get("vol") or 0) > 0
                    and all(v.get(k) is not None for k in ("open", "high", "low", "vol"))
                    and (v["open"], v["high"], v["low"], v["vol"])
                    == (b.get("o"), b.get("h"), b.get("l"), b.get("v"))):
                rediffusions.append(f"{sym} (copie exacte du {b.get('d')})")
                ecartes.add(sym)
                continue

            # ⚠️ À SÉANCE ÉGALE, CDG GARDE LA MAIN, et c'est une question
            # d'IDENTITÉ, pas de préférence. CDG apparie par code officiel ;
            # BMCE est appariée par RAISON SOCIALE, contre la table que CDG
            # fournit. Un appariement par nom est ce qui a mis les cours de
            # Marsa Maroc dans Maroc Leasing (voir ERRORS.md, famille 13) : à
            # information égale, on préfère celle qui porte un code.
            if v["asof"] == a_act and actuel.get("src") in SOURCES_TETE:
                continue

            # ⚠️ ET QUAND BMCE EST STRICTEMENT PLUS FRAÎCHE, ELLE PREND LA MAIN.
            #
            # Ce n'était pas le cas : la condition `actuel.get("src") != "cdg"`
            # interdisait à BMCE de remplacer une ligne CDG, même vieille d'un
            # jour. Le 17/09 à 11h18, séance ouverte, CDG servait 69 titres
            # datés du 16 et BMCE 53 titres datés du 17 — le terminal a publié
            # la veille. La docstring de cette fonction dit pourtant, trois
            # paragraphes plus haut, que « l'arbitrage se fait par la DATE,
            # jamais par la préférence » (R3). Le code disait l'inverse.
            #
            # La garde qui manquait n'est pas la préférence, c'est la
            # CONTINUITÉ : un appariement par nom qui se trompe de société
            # produit un saut de cours. La BVC plafonne à ±10 % par séance
            # (R10) ; au-delà, ce n'est pas le même titre.
            ref = actuel.get("price")
            if ref and ref > 0 and abs(v["price"] / ref - 1) > 0.10:
                logger.error(
                    f"  ✗ {sym}: BMCE cote {v['price']} au {v['asof']} contre "
                    f"{ref} au {a_act} — {v['price'] / ref - 1:+.0%}, au-delà du "
                    f"plafond réglementaire. Ligne REFUSÉE (appariement par "
                    f"raison sociale suspect).")
                refuse += 1
                continue

            live_prices[sym] = {**v, "src": "bmce", "cap": actuel.get("cap")}
            if actuel.get("src") in SOURCES_TETE:
                double += 1
            else:
                comble += 1

        if comble or double or refuse:
            logger.info(f"BMCE : {comble} titres comblés, {double} rafraîchis "
                        f"sur une séance plus récente que CDG, {refuse} refusés")
        if rediffusions:
            logger.warning(f"BMCE : {len(rediffusions)} ligne(s) écartée(s), "
                           f"rediffusion d'une séance antérieure — "
                           f"{', '.join(rediffusions)}")

        # La séance de référence n'avance qu'avec des lignes RETENUES : une
        # rediffusion écartée ne doit pas porter la date du jour.
        bmce = {k: v for k, v in bmce.items() if k not in ecartes}

        # ⚠️ LA MÊME REDIFFUSION ARRIVE PAR IDBOURSE. Exécution à blanc du
        # 30/09 à 00h12 : BMCE muette, mais IDBourse servait Sanlam daté du 29
        # avec 6 titres échangés — la transaction du 28 — et `stale: false`.
        # Quand CDG, À JOUR, dit « non coté », AUCUNE source ne peut dater ce
        # titre de cette séance. La ligne n'est pas supprimée — elle porte la
        # capitalisation, qu'IDBourse est seule à fournir — elle est REDATÉE :
        # de la dernière séance réellement enregistrée si le cours y
        # correspond, sinon laissée sans date (donc périmée).
        if cdg_asof:
            redatees = []
            for sym in sorted(non_cotes_cdg):
                v = live_prices.get(sym)
                if not v or v.get("src") in SOURCES_TETE or str(v.get("asof") or "")[:10] < cdg_asof:
                    continue
                b = derniere_bougie(sym)
                vraie = (str(b.get("d") or "")[:10]
                         if b and b.get("c") == v.get("price")
                         and str(b.get("d") or "")[:10] < cdg_asof else "")
                live_prices[sym] = {**v, "asof": vraie, "rediffusion": True}
                redatees.append(f"{sym} → {vraie or 'sans date'}")
            if redatees:
                logger.warning(f"{len(redatees)} ligne(s) non cotée(s) selon CDG le "
                               f"{cdg_asof}, redatée(s) : {', '.join(redatees)}")

        # ⚠️ LA SÉANCE DE RÉFÉRENCE DOIT POUVOIR AVANCER AVEC BMCE.
        # Elle ne se calculait que sur IDBourse et CDG : même en servant des
        # cours du jour, BMCE laissait la référence sur la veille, et les
        # titres qu'elle rafraîchissait étaient alors comptés « en avance »
        # plutôt que les autres « en retard ».
        bmce_asof = max((v["asof"] for v in bmce.values()), default="")
        if bmce_asof > (idb_asof or ""):
            logger.warning(f"CDG et IDBourse en retard (séance {idb_asof}) — "
                           f"séance de référence portée au {bmce_asof} par BMCE")
            idb_asof = bmce_asof

    return idb_asof


# La source de tête, et le site de l'opérateur qui la relaie quand elle est
# muette : une ligne par titre échangé, les non-cotés déclarés comme tels.
SOURCES_TETE = ("cdg", "bourse_officielle")

# None hors d'un passage du moteur : un test n'atteint jamais le réseau par ce
# chemin. `run()` l'arme ; la page est lue une seule fois par passage.
_RELAIS_OFFICIEL = None


def _relais_officiel():
    """(cotations, lignes) du site officiel de la Bourse, ou ({}, []).

    Décision du product owner du 30/12/2026, le temps que la source de tête
    revienne. Détail et limites : `pipeline/bourse_officielle.py`."""
    if _RELAIS_OFFICIEL is None:
        return {}, []
    if "cotations" not in _RELAIS_OFFICIEL:
        from pipeline.bourse_officielle import cotations, lire
        bloc = lire("actions")
        _RELAIS_OFFICIEL["actions"] = bloc.get("actions") or []
        _RELAIS_OFFICIEL["cotations"] = cotations(
            IDB_TICKER_INV, _derniere_bougie_stockee, _jour_sans_seance, bloc=bloc)
    return _RELAIS_OFFICIEL["cotations"]


def _indice_officiel(code):
    """`MASI` ou `MSI20` du site officiel, daté de la séance des actions."""
    cotes, _ = _relais_officiel()
    if not cotes:
        return None
    from pipeline.bourse_officielle import indice, lire, synthese
    if "indices" not in _RELAIS_OFFICIEL:
        _RELAIS_OFFICIEL["indices"] = lire("indices")
    seance = max(v["asof"] for v in cotes.values())
    i = indice(code, seance, _RELAIS_OFFICIEL["indices"])
    if i and code == "MASI" and ECRITURE_AUTORISEE:
        try:
            from pipeline.marche_history import enregistrer
            enregistrer(synthese(_RELAIS_OFFICIEL["actions"], i), seance)
        except Exception as _e:                           # noqa: BLE001
            logger.warning(f"état du marché non enregistré ({_e})")
    return i


def _relais_idbourse(live_prices, seance, derniere_bougie):
    """La source de tête ne répond pas : IDBourse la relaie, chandelles comprises.

    ⚠️ 30/12/2026. Le serveur de la source de tête était en panne (HTTP 521) et
    BMCE injoignable. Les cours d'IDBourse passaient, mais sans chandelle :
    cours et dernière bougie se contredisaient sur tout le marché, et la garde
    aurait refusé la séance entière. Mesuré le même jour sur la séance du
    29/12 : ouverture, extrêmes, clôture et quantité d'IDBourse sont égaux aux
    nôtres sur 62 titres sur 62.

    Deux cas, par titre daté de la séance :
      — il a échangé : la ligne reçoit `relais`, que `session_candles.preparer`
        exige pour écrire une bougie depuis cette source ;
      — il n'a pas échangé (quantité nulle), ou la ligne recopie une séance
        antérieure (ouverture, extrêmes et quantité identiques) : IDBourse date
        TOUTE sa liste du jour. La ligne est redatée de notre dernière bougie si
        le cours y correspond, sinon laissée sans date — comme le fait la fusion
        quand la source de tête déclare un titre non coté.
    """
    if not seance:
        return
    relayes, redatees = 0, []
    for sym, v in live_prices.items():
        if v.get("src") or str(v.get("asof") or "")[:10] != seance:
            continue
        b = derniere_bougie(sym) or {}
        jour = str(b.get("d") or "")[:10]
        copie = bool(jour and jour < seance and (v.get("vol") or 0) > 0 and all(
            b.get(c) == v.get(k) for c, k in
            (("o", "open"), ("h", "high"), ("l", "low"), ("v", "vol"))))
        if (v.get("vol") or 0) > 0 and not copie:
            v["relais"] = True
            relayes += 1
        elif jour < seance:
            v["asof"] = jour if b.get("c") == v.get("price") else ""
            v["rediffusion"] = True
            redatees.append(f"{sym} → {v['asof'] or 'sans date'}")
    logger.warning(f"Relais IDBourse : {relayes} titres échangés le {seance}"
                   + (f", {len(redatees)} non cotés redatés : {', '.join(redatees)}"
                      if redatees else ""))


def _derniere_bougie_stockee(sym):
    """La dernière chandelle enregistrée d'un titre, ou None. Ne lève jamais."""
    try:
        f = Path(__file__).parent / "pipeline" / "candles" / f"{sym}.json"
        d = json.loads(f.read_text(encoding="utf-8"))
        b = d if isinstance(d, list) else d.get("candles", [])
        return b[-1] if b else None
    except Exception:
        return None


def _ecarter_seances_annulees(live_prices, idb_asof):
    """Une séance annulée par l'opérateur n'a pas eu lieu. Renvoie la séance retenue.

    ⚠️ CE N'EST NI UN FÉRIÉ NI UNE SÉANCE FANTÔME, et c'est pour cela qu'aucun
    des deux garde-fous existants ne la voit.

    Un férié se connaît d'avance : `est_ferie_fixe` le lit dans un calendrier.
    Une séance fantôme se déduit des données : `_recaler_seance_fantome`
    reconnaît la signature d'une source qui rediffuse la veille — au moins 95 %
    de clôtures identiques.

    Une séance ANNULÉE ne ressemble à ni l'une ni l'autre. Le 17/09/2026, la
    Bourse de Casablanca a ouvert, coté de 09h30 à 11h18, puis arrêté la séance
    pour incident technique et annulé toutes les transactions de la journée.
    BMCE servait 55 titres datés du jour, avec des volumes réels et des heures
    d'échange échelonnées : rien, dans les chiffres, ne trahissait quoi que ce
    soit. Les cours étaient authentiques ; c'est leur EXISTENCE JURIDIQUE qui a
    été retirée.

    ⚠️ AUCUNE DE NOS SOURCES NE PUBLIE LE STATUT D'UNE SÉANCE. Elles servent des
    cours. La seule défense possible est une déclaration écrite à la main dans
    `SEANCES_ANNULEES`, et ce contrôle qui la fait respecter.

    Les lignes écartées retombent sur la chaîne de repli (R3), qui les ramènera
    aux chandelles — c'est-à-dire à la dernière séance réellement valide. Rien
    n'est inventé : on refuse de servir ce que l'opérateur a retiré.
    """
    annulees = sorted(d for d in {str(v.get("asof") or "")[:10]
                                  for v in live_prices.values()} if seance_annulee(d))
    if not annulees:
        return idb_asof

    ecartes = [s for s, v in live_prices.items()
               if seance_annulee(str(v.get("asof") or "")[:10])]
    for sym in ecartes:
        live_prices.pop(sym, None)
    logger.warning(
        f"Séance(s) ANNULÉE(S) par l'opérateur : {', '.join(annulees)} — "
        f"{len(ecartes)} ligne(s) écartée(s), la chaîne de repli reprend la main. "
        f"Motif : {SEANCES_ANNULEES[annulees[-1]]['motif'][:90]}…")

    if seance_annulee(idb_asof):
        # ⚠️ LA NOUVELLE RÉFÉRENCE SE PREND AUX CHANDELLES, PAS AUX LIGNES QUI
        # RESTENT. Ma première version prenait le maximum des lignes
        # survivantes : comme presque toutes les sources dataient du jour
        # annulé, il n'en restait que trois, et la séance de référence est
        # tombée au 05/08 — six semaines en arrière. Les chandelles, elles,
        # tiennent la dernière séance réellement valide.
        nouvelle = ""
        try:
            sys.path.insert(0, str(Path(__file__).parent / "pipeline"))
            from seance import derniere_seance_connue
            nouvelle = derniere_seance_connue(avant=str(idb_asof)[:10]) or ""
        except Exception:
            nouvelle = ""
        if not nouvelle:
            borne = str(idb_asof or "")[:10]
            restantes = [str(v.get("asof") or "")[:10] for v in live_prices.values()]
            restantes = [d for d in restantes
                          if d and d < borne and not seance_annulee(d)]
            nouvelle = max(restantes) if restantes else ""
        logger.warning(f"  séance de référence ramenée du {idb_asof} au "
                       f"{nouvelle or 'inconnue'} (dernière séance valide "
                       f"enregistrée dans les chandelles)")
        return nouvelle
    return idb_asof


def _ecarter_masi_annule(masi):
    """L'indice d'une séance annulée n'est pas un indice. Modifie `masi` sur place.

    ⚠️ LE MASI SUIT UN AUTRE CHEMIN QUE LES TITRES, et mon premier correctif
    l'a manqué. Le 17/09, les 55 lignes de cotation ont bien été écartées — et
    l'en-tête a continué d'afficher 17 953,096 points « au 17/09, non périmé ».
    Pire : `masi_history.json` en a gardé une entrée, dans un fichier qui
    n'écrit qu'en AJOUT et ne réécrit jamais une date connue. Elle y serait
    restée pour toujours.

    On reprend l'indice publié la veille — daté, cohérent avec les cours que la
    chaîne de repli va servir — et on le marque périmé. Sans valeur de repli,
    on préfère ne rien afficher plutôt qu'un indice sans objet.
    """
    if not masi or not seance_annulee(str(masi.get("asof") or "")[:10]):
        return masi
    annulee = str(masi.get("asof"))[:10]
    precedent = {}
    try:
        if OUTPUT.exists():
            precedent = (json.loads(OUTPUT.read_text(encoding="utf-8"))
                         .get("masi") or {})
    except (json.JSONDecodeError, OSError):
        precedent = {}
    date_precedent = str(precedent.get("asof") or "")[:10]
    if (precedent and date_precedent and date_precedent < annulee
            and not seance_annulee(date_precedent)):
        logger.warning(
            f"MASI : la source le date du {annulee}, séance ANNULÉE — repris à "
            f"{precedent.get('value')} au {precedent.get('asof')} (indice publié "
            f"précédemment), marqué périmé")
        # ⚠️ LE DICTIONNAIRE INTERNE N'A PAS LES MÊMES CLÉS QUE LA SORTIE.
        # En interne c'est `chg` ; `change_pct` n'est que le nom publié. Ma
        # première version écrivait dans `change_pct` — une clé inexistante —
        # et la variation de la séance annulée continuait d'être servie.
        masi["value"] = precedent.get("value")
        masi["asof"] = precedent.get("asof")
        masi["chg"] = None
        masi["stale"] = True
        return masi

    # ⚠️ ET SI LE FICHIER PRÉCÉDENT PORTE LUI AUSSI LA SÉANCE ANNULÉE — ce qui
    # arrive dès le deuxième run de la journée — l'historique de l'indice prend
    # le relais. Il ne contient que des séances closes, une par jour.
    try:
        _h = Path(__file__).parent / "pipeline" / "masi_history.json"
        seances = (json.loads(_h.read_text(encoding="utf-8")).get("seances") or {}
                   if _h.exists() else {})
    except (json.JSONDecodeError, OSError):
        seances = {}
    valides = sorted(d for d in seances if d < annulee and not seance_annulee(d))
    if valides:
        d = valides[-1]
        logger.warning(f"MASI : séance {annulee} annulée, fichier précédent "
                       f"inexploitable — repris à {seances[d]} au {d} "
                       f"(historique de l'indice), marqué périmé")
        masi["value"], masi["asof"] = seances[d], d
        # ⚠️ La variation, elle, ne se récupère pas : l'historique ne stocke que
        # des clôtures. La calculer contre la séance précédente serait exact,
        # mais ce n'est pas ce que l'indice a fait AUJOURD'HUI — et aujourd'hui
        # n'a pas eu lieu. On ne montre rien plutôt qu'un chiffre sans objet.
        masi["chg"] = None
    else:
        logger.error(f"MASI : séance {annulee} annulée et aucun indice antérieur "
                     f"exploitable — valeur retirée plutôt que servie sans objet")
        masi["value"] = None
        masi["chg"] = None
        masi["asof"] = ""
    masi["stale"] = True
    return masi


def _cliquet_seance(live_prices, idb_asof, plancher=None):
    """Une séance déjà gravée ne peut pas reculer. Renvoie la séance retenue.

    Relevé le 28/08 à 15h59. CDG a servi, pendant une fenêtre transitoire
    juste après la clôture, la séance PRÉCÉDENTE : son `Cours` valait le
    `CoursDeReferance` du 27 et `DateDernierCours` portait le 27. IDBourse
    étant elle aussi au 27 ce jour-là, plus aucune source ne contredisait
    cette date — la séance de référence est retombée au 27/08 et data.json
    est passé de 73 titres au 28 à zéro. Addoha affichait 36,95 (clôture du
    27) au lieu de 36,05. Sept minutes plus tôt, le même run avait tout juste.

    ⚠️ L'arbitrage par la date (R3) ne protège pas de ce cas : il compare les
    sources ENTRE ELLES, et elles avaient toutes reculé ensemble. Il manquait
    la comparaison avec ce que nous savions déjà.

    Les chandelles font foi : elles portaient le 28 et l'étape 6c avait refusé
    d'y écrire un prix daté du 27, ce qui les a laissées justes. On écarte donc
    les lignes antérieures à la dernière séance enregistrée et on laisse la
    chaîne de repli faire son travail — elles retomberont sur `candles`, qui
    tiennent la vraie clôture. Rien n'est inventé : on refuse seulement de
    remplacer du connu par du plus ancien (R1).

    `plancher` n'est explicite que pour les tests ; en production il est déduit
    des chandelles.
    """
    if plancher is None:
        try:
            sys.path.insert(0, str(Path(__file__).parent / "pipeline"))
            from seance import derniere_seance_connue
            plancher = derniere_seance_connue()
        except Exception:
            plancher = None
    if not plancher or not idb_asof or idb_asof >= plancher:
        return idb_asof
    recules = [s for s, v in live_prices.items()
               if str(v.get("asof") or "")[:10] < plancher]
    logger.warning(
        f"Cliquet de séance : les sources datent leurs cours du {idb_asof}, "
        f"mais la séance du {plancher} est déjà enregistrée. "
        f"{len(recules)} ligne(s) écartée(s) — repli sur les chandelles.")
    for s in recules:
        live_prices.pop(s, None)
    return plancher


def _publie_precedent():
    """Le data.json publié par le run précédent, ou {} s'il est illisible."""
    try:
        return json.loads(OUTPUT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# Champs repris de la ligne déjà publiée quand la source sert un relevé
# plus ancien de la même séance — la ligne ENTIÈRE, pour ne pas publier un
# hybride de deux relevés (relecteur-pipeline, 10/10/2026). `None` quand la
# ligne publiée ne porte pas le champ : un reste du relevé ancien serait faux.
_CHAMPS_LIGNE_PUBLIEE = ("price", "chg", "vol", "echange_dh", "reference",
                         "seuil_bas", "seuil_haut")


def _cliquet_volume(live_prices, precedent=None):
    """Dans une même séance, le volume cumulé d'un titre ne recule pas.

    ⚠️ 09/10/2026 : le volume global a ALTERNÉ d'un run à l'autre entre
    122,65 et 129,04 M DH après la clôture. Le bulletin CDG donne 129,04 :
    66 lignes, 485 709 titres. Les runs à 122,65 recevaient de CDG un
    relevé figé avant les derniers échanges (15h40–15h41) — Managem à
    4 387 titres au lieu de 8 633, Cosumar 16 151 au lieu de 19 151 — et le
    publiaient par-dessus le bon. Le 08/10, la même cause avait fait publier
    Sothema à 310 (299 titres) au lieu de 291 (5 202 titres).

    Une ligne de la MÊME séance et de la MÊME source qui annonce MOINS de
    titres échangés que la ligne déjà publiée est plus ancienne qu'elle : on
    reprend la ligne publiée entière. Les extrêmes du jour (non publiés) sont
    vidés : la chandelle n'est alors pas réécrite (`session_candles` exige
    O, H, L, C), elle garde celle du relevé complet. La ligne porte
    `cliquet_volume`, reporté dans `_meta`.

    Sources différentes : pas de comparaison — BMCE peut compter autrement.

    ⚠️ Limite connue : une annulation de transaction ferait légitimement
    baisser un volume ; le cliquet garderait le plus haut pour la séance.
    Jamais observée ; le relevé ancien l'a été deux jours de suite.
    """
    if precedent is None:
        precedent = _publie_precedent()
    publies = {t.get("symbol"): t for t in (precedent.get("tickers") or [])}
    gardes = []
    for sym, v in live_prices.items():
        p = publies.get(sym)
        if not p:
            continue
        meta = p.get("_meta") or {}
        seance = str(v.get("asof") or "")[:10]
        if not seance or str(meta.get("prix_asof") or "") != seance:
            continue
        if not v.get("src") or meta.get("source_prix") != v.get("src"):
            continue
        if (p.get("vol") or 0) > (v.get("vol") or 0):
            for k in _CHAMPS_LIGNE_PUBLIEE:
                v[k] = p.get(k)
            v["high"] = v["low"] = None
            v["cliquet_volume"] = True
            gardes.append(sym)
    if gardes:
        logger.warning(
            f"Cliquet de volume : {len(gardes)} ligne(s) de la source plus "
            f"anciennes que celles déjà publiées pour la même séance — "
            f"lignes publiées conservées : {', '.join(sorted(gardes))}")
    return gardes


# Deux grandeurs portent le même nom chez CDG. EN SÉANCE : bornes de réservation,
# ±3 % autour du dernier cours, soit une bande d'environ 6 %. APRÈS LA CLÔTURE :
# limites de la séance, ±10 % (±6 % au fixing, ±20 % à l'introduction) de la
# référence, soit 12 % de bande au moins. Mesuré sur 565 data.json, du 21/10 au
# 28/12/2026 : après la clôture, 12, 20 ou 40 % — rien d'autre sur 9 362 relevés.
BANDE_MIN_LIMITES = 0.10


def _limites_de_seance(ligne, publie_le, seance) -> bool:
    """La ligne PUBLIÉE porte-t-elle les limites de cette séance ? Pure.

    Vrai si le fichier a été écrit après la clôture (15h30) de `seance` et que la
    bande a la largeur d'une limite de séance, pas d'une réservation."""
    from bvc_config import decalage_maroc
    b, h, ref = (ligne.get(k) for k in ("seuil_bas", "seuil_haut", "reference"))
    if not (b and h and ref) or (h - b) / ref < BANDE_MIN_LIMITES:
        return False
    try:
        jour = datetime.strptime(seance, "%Y-%m-%d")
        ecrit = datetime.fromisoformat(str(publie_le))
    except ValueError:
        return False
    fuseau = timezone(timedelta(hours=decalage_maroc(jour.date())))
    if ecrit.tzinfo is None:
        ecrit = ecrit.replace(tzinfo=fuseau)
    return ecrit >= jour.replace(hour=15, minute=30, tzinfo=fuseau)


def _conserver_limites(live_prices, precedent=None):
    """Les limites de cotation connues d'une séance ne s'effacent pas.

    ⚠️ 28/12/2026 : au passage de 17h48, 68 titres cotés sur 68 avaient leurs
    limites ; à 18h56, 8 sur 68. La même source les sert ou les laisse vides
    d'un passage à l'autre une fois la séance close (160 passages sur 289 depuis
    le 21/10, 12 séances sur 47 terminées sans elles) et le briefing de clôture
    ne pouvait plus dire qu'un titre avait fini à sa limite.

    On reprend la ligne déjà publiée si, et seulement si, elle décrit la MÊME
    séance, la MÊME source, la MÊME référence, et qu'elle porte bien des limites
    de séance (`_limites_de_seance`) : jamais celles de la veille, jamais une
    borne de réservation relevée en séance. Sinon le champ reste vide, et
    `_meta.seuils_motif` dit pourquoi. Rien n'est calculé.
    """
    if precedent is None:
        precedent = _publie_precedent()
    publies = {t.get("symbol"): t for t in (precedent.get("tickers") or [])}
    gardes = []
    for sym, v in live_prices.items():
        if v.get("seuil_bas") is not None and v.get("seuil_haut") is not None:
            continue
        p = publies.get(sym) or {}
        meta = p.get("_meta") or {}
        seance = str(v.get("asof") or "")[:10]
        if (not seance or meta.get("prix_asof") != seance
                or not v.get("src") or meta.get("source_prix") != v["src"]
                or not v.get("reference")
                or round(v["reference"], 2) != p.get("reference")
                or not _limites_de_seance(p, precedent.get("updated"), seance)):
            continue
        v["seuil_bas"], v["seuil_haut"] = p["seuil_bas"], p["seuil_haut"]
        # L'heure du relevé d'origine, même après plusieurs reprises de suite.
        v["seuils_du"] = meta.get("seuils_conserves_du") or precedent.get("updated")
        gardes.append(sym)
    if gardes:
        logger.info(f"Limites de cotation non servies : {len(gardes)} titre(s) gardent "
                    f"celles déjà relevées après la clôture de la même séance")
    return gardes


def _recaler_seance_fantome(live_prices):
    """Ramène IDB_ASOF à la séance réelle quand la source date un jour fermé.

    Le 14/08/2026 — férié au Maroc — IDBourse a rediffusé les cours du 13/08 en
    les estampillant du 14. `updated_at` étant notre seule autorité sur la date
    de séance, tout le pipeline a suivi : 77 tickers étiquetés d'une séance qui
    n'a pas eu lieu, et 71 bougies dupliquant le 13/08.

    La règle R9 (chg=0 ET vol=0) ne détecte pas ce cas : la source rediffuse
    aussi la variation de la veille, si bien que 67 titres sur 77 portaient un
    chg non nul. Le signal n'existe qu'à l'échelle du marché — une séance réelle
    ne reproduit jamais toutes les clôtures au centime près. Mesuré sur les deux
    cas : 71/71 identiques le 14/08 (férié), 6/44 le 13/08 (séance cotée).

    Ne dégrade pas les prix : ils restent la dernière clôture, exacte. Seule
    l'étiquette de date est corrigée, pour ne pas annoncer comme fraîche une
    séance fictive. Aucun calendrier de jours fériés n'est nécessaire.
    """
    global IDB_ASOF
    if not IDB_ASOF or not live_prices:
        return None
    candles_dir = Path(__file__).parent / "pipeline" / "candles"
    if not candles_dir.exists():
        return None
    ident = total = 0
    veille = ""
    for sym, row in live_prices.items():
        if str(row.get("asof") or "")[:10] != IDB_ASOF:
            continue  # ligne non rafraîchie : elle ne dit rien sur la séance
        prix = row.get("price") or 0
        cfp = candles_dir / f"{sym}.json"
        if prix <= 0 or not cfp.exists():
            continue
        try:
            serie = json.loads(cfp.read_text(encoding="utf-8"))
        except Exception as _err:  # noqa: BLE001
            logger.warning(f"_recaler_seance_fantome : ignoré, {_err!r}")
            continue
        if not serie or serie[-1].get("d") >= IDB_ASOF:
            continue  # séance déjà enregistrée : hors du test
        total += 1
        veille = max(veille, serie[-1].get("d") or "")
        if round(float(prix), 2) == round(float(serie[-1].get("c") or 0), 2):
            ident += 1
    # Un férié connu abaisse le seuil sans se substituer à la mesure : le
    # calendrier relève la présomption, la donnée tranche. Si la Bourse cotait
    # malgré tout un jour férié, les clôtures différeraient et rien ne serait
    # purgé.
    ferie = est_ferie_prevu(IDB_ASOF)
    seuil = 0.70 if ferie else 0.95
    if ferie:
        logger.warning(f"{IDB_ASOF} est un jour férié prévu — "
                       f"seuil de détection abaissé à {seuil:.0%}")
    if total >= 20 and ident / total >= seuil and veille:
        logger.warning(
            f"Séance fantôme : la source date ses cours du {IDB_ASOF}, mais "
            f"{ident}/{total} clôtures sont identiques au {veille}. Marché "
            f"fermé{' — férié confirmé' if ferie else ' (férié ?)'} — "
            f"séance ramenée au {veille}.")
        # Recaler aussi la date portée par chaque ligne : c'est elle qui
        # alimente `_meta.prix_asof`. La laisser au 14/08 afficherait sur le
        # terminal une séance fictive comme dernière cotation connue.
        for row in live_prices.values():
            if str(row.get("asof") or "")[:10] == IDB_ASOF:
                row["asof"] = veille
        annoncee = IDB_ASOF
        IDB_ASOF = veille
        return annoncee   # la date que la source annonçait à tort
    return None


def arbitrer_cotations(live_prices, cdg=None, bmce=None, lignes_cdg=None,
                       derniere_bougie=None):
    """Séance fantôme, puis fusion des sources, puis séances annulées.

    Renvoie la date de séance fictive annoncée par la source, ou None. Met à
    jour `IDB_ASOF` et `live_prices` sur place.

    ⚠️ L'ORDRE EST LA RÈGLE (06/11/2026, Marche Verte). La date fictive d'une
    rediffusion est corrigée AVANT l'arbitrage par la date : sinon IDBourse,
    datée du jour férié, l'emportait sur CDG, datée de la vraie séance, et ses
    montants échangés remplaçaient ceux de CDG — quatre passages du soir
    refusés. Le second appel couvre une rediffusion venue d'une autre source.

    Extraite de `run()` pour être testée sans réseau : `cdg`, `bmce`,
    `lignes_cdg` et `derniere_bougie` sont transmis tels quels à
    `fusionner_cotations`.
    """
    global IDB_ASOF
    seance_fictive = _recaler_seance_fantome(live_prices)
    IDB_ASOF = fusionner_cotations(live_prices, IDB_ASOF, cdg=cdg, bmce=bmce,
                                   lignes_cdg=lignes_cdg,
                                   derniere_bougie=derniere_bougie)
    IDB_ASOF = _ecarter_seances_annulees(live_prices, IDB_ASOF)
    return _recaler_seance_fantome(live_prices) or seance_fictive


CDG_API = "https://www.cdgcapitalbourse.ma/api/"

# ⚠️ 17/11/2026 — Les lignes CDG cotées que notre registre ne connaît pas
# (JET ENERGY, NRJ, introduite le 16/11). Remplie par `fetch_all_cdg`, lue par
# `annoter_hors_registre` : la synthèse de séance les compte, nos fiches non.
CDG_HORS_REGISTRE: list = []


def fetch_all_cdg():
    """Cotations de la séance depuis CDG Capital Bourse, différées de 15 min.

    Deuxième maillon réel de la chaîne de repli. Le premier repli déclaré,
    Médias24, ne fonctionne plus : son API répond HTTP 403 derrière un
    contrôle Cloudflare (« Just a moment… »), vérifié le 27/08/2026. La
    chaîne n'avait donc qu'un seul maillon vivant — le jour où IDBourse
    prend du retard, comme ce 27/08 où elle servait encore le 26, plus rien
    ne rattrapait la séance.

    Cette source est meilleure qu'IDBourse sur un point : elle livre un
    chandelier complet (ouverture, plus-haut, plus-bas, clôture, quantité)
    plus le cours de référence, là où IDBourse ne donne que le dernier cours.

    ⚠️ Les codes renvoyés sont les tickers OFFICIELS BVC — le `SNA` de CDG
    est Stokvis, pas Sonasid. La traduction par IDB_TICKER_INV est obligatoire,
    comme pour IDBourse et pour le bulletin PDF.

    Renvoie {notre_symbole: {price, chg, open, high, low, vol, asof}}.
    """
    corps = {"ACTIONS": [{
        "ACTION": {"NAME": "MARKET-RESUME", "TYPE": "SELECT", "VALUE": "MARKET-RESUME"},
        "PARAMS": [{"NAME": "Lang_", "TYPE": "S", "VALUE": "fr"},
                   {"NAME": "Espace_", "TYPE": "I", "VALUE": "1"},
                   {"NAME": "IdPartener_", "TYPE": "I", "VALUE": "1"},
                   {"NAME": "TypeStocks_", "TYPE": "S", "VALUE": "1"},
                   # ⚠️ TypeCotation_ vaut 0, et non 1. Corrigé le 02/09/2026.
                   #
                   # La vue « 1 » ne renvoie que 65 instruments sur 81 — elle
                   # omet précisément les valeurs les moins liquides, celles qui
                   # cotent une poignée de titres en fin de séance. Le bulletin
                   # officiel du 02/09 a révélé trois écarts sur REB, AFM et
                   # MAB : leurs transactions étaient dans l'API depuis 14h30,
                   # mais dans l'autre vue.
                   #
                   # Contrat vérifié identique avant le changement : mêmes
                   # 26 champs, aucun instrument perdu, toutes les lignes cotées
                   # datées. Couverture CDG de nos titres : 65 → 78.
                   {"NAME": "TypeCotation_", "TYPE": "S", "VALUE": "0"}]}]}
    try:
        r = requests.post(CDG_API, json=corps, timeout=30, headers={
            **HEADERS,
            "Content-Type": "application/json",
            "Referer": "https://www.cdgcapitalbourse.ma/Bourse/market",
            "Origin":  "https://www.cdgcapitalbourse.ma"})
        if r.status_code != 200:
            logger.warning(f"CDG Capital Bourse : HTTP {r.status_code}")
            return {}
        bloc = r.json()[0]["MARKET-RESUME"]
        if not bloc.get("Valid"):
            logger.warning(f"CDG : réponse invalide — {str(bloc.get('Data'))[:80]}")
            return {}
        lignes = bloc["Data"]
        if lignes and isinstance(lignes[0], list):
            lignes = lignes[0]
    except Exception as e:
        logger.warning(f"CDG Capital Bourse injoignable : {e}")
        return {}

    def _f(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    out = {}
    CDG_HORS_REGISTRE.clear()
    for d in lignes:
        sym = IDB_TICKER_INV.get(str(d.get("Symbol") or "").upper())
        prix = _f(d.get("Cours"))
        if not sym and prix and prix > 0 and (_f(d.get("Volumes")) or 0) > 0:
            brut = str(d.get("DateDernierCours") or "")
            if re.match(r"\d{2}/\d{2}/\d{4}", brut):
                j, m, a = brut[:10].split("/")
                CDG_HORS_REGISTRE.append({
                    "code": str(d.get("Symbol") or ""), "libelle": d.get("Libelle"),
                    "asof": f"{a}-{m}-{j}", "echange_dh": _f(d.get("Volumes")),
                    "qte": int(_f(d.get("QteEchangee")) or 0), "cours": round(prix, 2)})
        if not sym or not prix or prix <= 0:
            continue
        # « 27/08/2026 » → « 2026-08-27 ». Une ligne sans date est écartée :
        # sans elle on ne peut pas juger la fraîcheur, et c'est précisément
        # ce qui manquait le 14/08 pour repérer la séance fantôme.
        brut = str(d.get("DateDernierCours") or "")
        asof = ""
        if "/" in brut:
            j, m, a = brut[:10].split("/")
            asof = f"{a}-{m}-{j}"
        if not asof:
            continue
        out[sym] = {
            "price": round(prix, 2),
            "chg":   round(_f(d.get("Variation")) or 0, 2),
            # La base de la variation : la clôture de la séance précédente.
            "reference": _f(d.get("CoursDeReferance")),
            "open":  _f(d.get("Ouverture")),
            "high":  _f(d.get("PlusHaut")),
            "low":   _f(d.get("PlusBas")),
            "vol":   int(_f(d.get("QteEchangee")) or 0),
            # ⚠️ LE MONTANT RÉELLEMENT ÉCHANGÉ — collecté le 25/09/2026.
            #
            # Le fournisseur le sert sous `Volumes` depuis toujours et nous ne
            # lisions que la QUANTITÉ. Partout où un montant était nécessaire,
            # le projet l'approchait par `volume × clôture` — une
            # approximation, parce que chaque transaction se fait à SON prix
            # et non à la clôture.
            #
            # Écart mesuré sur la séance du 24/09, contre deux briefings
            # extérieurs qui publient le vrai montant :
            #     TGCC   26,15 M DH réels   contre 25,96 approchés   (−0,7 %)
            #     MSA    16,86 M DH réels   contre 16,77 approchés   (−0,5 %)
            # Toujours dans le même sens, parce que la clôture du 24/09 était
            # le plus bas de la séance sur ces deux titres.
            #
            # ⚠️ Il ne remplace PAS `echange_median_dh` : cette médiane porte
            # sur vingt séances et nous n'avons le montant réel que pour la
            # séance courante. L'historique reste approché, et le dire vaut
            # mieux que de mélanger deux définitions dans une même série.
            "echange_dh": _f(d.get("Volumes")),
            # ⚠️ LES SEUILS DU FOURNISSEUR NE SONT PAS LA LIMITE DE ±10 %.
            #
            # Relevé sur 81 instruments le 25/09 : 33 affichent exactement
            # ±3,00 %, un seul ±10 %, les 47 autres sont ASYMÉTRIQUES. Ce sont
            # les bornes de RÉSERVATION intraday, et elles GLISSENT avec le
            # cours — d'où l'asymétrie sur un titre qui a déjà bougé.
            #
            #     ADI   387,00 → [375,40 ; 398,60]   −3,00 % / +3,00 %
            #     BOA   194,90 → [184,50 ; 195,90]   −5,34 % / +0,51 %  (glissé)
            #
            # Les deux mécanismes coexistent : la réservation borne un ÉCHANGE
            # en séance, le plafond de ±10 % borne la VARIATION du jour (R10).
            # Confondre les deux ferait publier une borne trois fois trop
            # étroite comme si c'était la règle journalière.
            "seuil_bas":  _f(d.get("SeuilBas")),
            "seuil_haut": _f(d.get("SeuilHaut")),
            "asof":  asof,
        }
    global _cdg_lignes
    _cdg_lignes = lignes          # libellés officiels, réutilisés par BMCE
    if out:
        dates = collections.Counter(v["asof"] for v in out.values())
        logger.info(f"CDG Capital Bourse : {len(out)} titres · séances {dict(dates)}")
    return out


# Liste « TK » du portail BMCE Capital Bourse. Le paramètre q identifie la liste
# — la Bourse de Casablanca — et non une session : vérifié le 28/08, la même
# adresse fonctionne le lendemain depuis un autre poste, sans cookie préalable.
BMCE_URL = ("https://www.bmcecapitalbourse.com/bkbbourse/lists/TK"
            "?q=AE31180F8E3BE20E762758E81EDC1204")

_ALIAS_LIBELLE = {}   # rempli au premier appel, cf. _construire_alias()
_cdg_lignes = []      # lignes brutes du dernier appel CDG (libellés officiels)

# Libellés propres à BMCE qu'aucune des trois passes d'appariement ne résout :
# abréviations maison ou raisons sociales tronquées. Les déclarer ici plutôt
# que d'abaisser le seuil de la correspondance floue — un seuil plus bas
# appariait Maghrebail avec une autre société, et une identité fausse est
# pire qu'une identité manquante (règle R2).
BMCE_LIBELLES = {
    "RESIDDARSAADA":  "RDS",   # Résidences Dar Saada
    "SODEP":          "MSA",   # Sodep-Marsa Maroc
    "STEBOISSONS":    "SBS",   # Société des Boissons du Maroc
    "T2SGROHOLDING":  "T2S",   # TGCC Services / T2S
}


def _bmce_nombre(s):
    """« 2 434 771,59 » → 2434771.59 ; « +0,41% » → 0.41 ; « - » → None."""
    s = (str(s).replace("\u202f", "").replace("\xa0", "").replace(" ", "")
         .replace("%", "").replace("+", "").replace(",", "."))
    try:
        return float(s)
    except ValueError:
        return None


def fetch_all_bmce(libelles):
    """Cotations de la séance depuis BMCE Capital Bourse.

    Troisième source de la chaîne, et la première à ne pas partager d'origine
    avec les deux autres : CDG et Wafabourse citent le même éditeur
    (`nt-soft.ma`) et emploient la même convention de champs, faute de frappe
    comprise. BMCE appartient au groupe Bank of Africa et sert une application
    Java sans rapport technique — c'est donc le seul contrôle réellement
    extérieur dont nous disposions en automatique.

    Elle cote plus large que CDG — 77 titres contre 69 le 27/08 — et donne
    l'heure exacte du dernier échange, que personne d'autre ne publie.

    Le tableau est rendu côté serveur : pas d'API à interroger, huit colonnes
    à lire. Ordre des cellules :
        nom · heure (HH:MM:SS) · ouverture · cours · variation %
        · quantité · volume MAD · plus-haut · plus-bas

    ⚠️ BMCE désigne les valeurs par leur RAISON SOCIALE, pas par un ticker.
    `libelles` doit fournir {libellé normalisé: notre symbole}, construit sur
    les libellés officiels de CDG. La correspondance est volontairement stricte
    — égalité exacte, sinon préfixe d'au moins 9 caractères : à 6 caractères,
    Maghrebail s'appariait avec une autre société et affichait 58 % d'écart.

    ⚠️ La page ne porte pas de date, seulement des heures. La séance est donc
    celle du jour du relevé, ce qui n'a de sens que si le marché a coté — c'est
    au détecteur de séance fantôme d'en juger, comme pour les autres sources.
    """
    try:
        r = requests.get(BMCE_URL, headers=HEADERS, timeout=30)
        if r.status_code != 200 or len(r.text) < 20000:
            logger.warning(f"BMCE Capital Bourse : HTTP {r.status_code}, "
                           f"{len(r.text)} octets — ignorée")
            return {}
        page = r.text
    except Exception as e:
        logger.warning(f"BMCE Capital Bourse injoignable : {e}")
        return {}
    return _bmce_parser(page, libelles)


def _bmce_parser(page, libelles, maintenant=None):
    """Extraction pure, sans réseau — pour pouvoir la tester hors ligne.

    `maintenant` : l'instant du relevé, à l'heure du Maroc (l'heure courante si
    absent). Il sert à dater la séance ET à écarter les lignes impossibles.

    ⚠️ UNE HEURE DE DERNIER ÉCHANGE POSTÉRIEURE AU RELEVÉ N'EST PAS DU JOUR.
    11/12/2026 : à 09h04, avant l'ouverture de 09h30, la page servait la séance
    du 10 avec ses heures de la veille (15h2x). La page ne porte pas de date ;
    on la datait du jour du relevé, donc du 11. CDG et IDBourse disaient le 10,
    et BMCE a porté la séance de référence au 11 : 27 bougies « du 11 » écrites
    avant l'ouverture, faites des extrêmes et des quantités de la veille. Le
    détecteur de copie ne les a pas vues — le cours BMCE (dernier échange) n'est
    pas notre clôture (cours de clôture). Quatre passages ont ensuite été
    refusés par la garde, LPH ne pouvant plus « compléter » sa fausse bougie.

    Le test se déduit de la page elle-même, sans calendrier : un échange daté
    d'une heure qui n'est pas encore arrivée appartient à une séance
    antérieure. Avant l'ouverture, cela écarte toute la page ; en séance, les
    titres qui n'ont pas encore échangé (heure de la veille).
    """
    import html as _html
    global _ALIAS_LIBELLE
    if not _ALIAS_LIBELLE:
        _ALIAS_LIBELLE = _construire_alias()
    heure_re = re.compile(r"^\d{2}:\d{2}:\d{2}$")

    def _cellules(tr):
        return [re.sub(r"\s+", " ",
                       _html.unescape(re.sub(r"<[^>]+>", "", c))).strip()
                for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S | re.I)]

    maintenant = maintenant or datetime.now(_tz_maroc())
    seance = maintenant.strftime("%Y-%m-%d")
    heure_releve = maintenant.strftime("%H:%M:%S")
    out, sans_corresp, posterieures = {}, [], []
    for c in (_cellules(l) for l in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S | re.I)):
        if len(c) < 9 or not heure_re.match(c[1] or ""):
            continue
        nom = _normaliser_libelle(c[0])
        # Quatre passes, de la plus sûre à la plus permissive.
        # 1. Égalité exacte avec un libellé officiel CDG.
        sym = libelles.get(nom)
        # 2. ⚠️ LA COLONNE « NOM » DE BMCE PORTE PARFOIS UN CODE OFFICIEL BVC,
        #    ET CE CODE NE DÉSIGNE PAS TOUJOURS CHEZ NOUS CE QU'IL DÉSIGNE
        #    LÀ-BAS. Mesuré le 15/09/2026 sur les 58 lignes cotées : neuf
        #    libellés sont des codes — BCP, BoA, CDM, CIH, CTM, HPS, S2M, SMI
        #    et SNA. Les huit premiers coïncident avec notre symbole ; le
        #    neuvième, non : `SNA` est STOKVIS à la Bourse de Casablanca et
        #    SONASID chez nous.
        #
        #    La passe d'alias ci-dessous apparie la chaîne « SNA » à notre
        #    ticker SNA, parce que `_construire_alias()` inscrit chaque ticker
        #    comme son propre alias. Sonasid recevait donc le cours de Stokvis :
        #    64,65 DH au lieu de 1 900 le 15/09 à 11h13, soit une chute
        #    affichée de 96,6 %. C'est l'inversion documentée le 10/08 (R3),
        #    revenue par une autre porte — celle du NOM, et non de l'URL.
        #
        #    La règle est déjà écrite pour IDBourse, pour CDG et pour le
        #    bulletin PDF : un code officiel BVC se TRADUIT par IDB_TICKER_INV,
        #    il ne se lit jamais tel quel. On l'applique ici AVANT toute
        #    recherche par nom — une traduction exacte prime une ressemblance.
        if not sym:
            sym = _CODES_OFFICIELS_BVC.get(nom)
        # 3. La table d'alias du projet, qui connaît déjà les noms d'usage :
        #    BMCE écrit « Addoha », « IAM », quand le libellé officiel dit
        #    « DOUJA PROM ADDOHA ». Sans cette passe, 22 titres sur 77
        #    restaient sans correspondance, dont Maroc Telecom.
        if not sym:
            sym = BMCE_LIBELLES.get(nom) or _ALIAS_LIBELLE.get(nom)
        # 4. Préfixe d'au moins 9 caractères, en dernier recours. Le seuil est
        #    haut à dessein : à 6 caractères, Maghrebail s'appariait avec une
        #    autre société et affichait 58 % d'écart.
        if not sym:
            for lib, s in libelles.items():
                if len(nom) >= 9 and len(lib) >= 9 and (
                        lib.startswith(nom[:9]) or nom.startswith(lib[:9])):
                    sym = s
                    break
        cours = _bmce_nombre(c[3])
        if not sym:
            sans_corresp.append(c[0])
            continue
        if not cours or cours <= 0:
            continue
        if c[1] > heure_releve:
            posterieures.append(f"{sym} {c[1]}")
            continue
        out[sym] = {
            "price": round(cours, 2),
            "chg":   round(_bmce_nombre(c[4]) or 0, 2),
            "open":  _bmce_nombre(c[2]),
            "high":  _bmce_nombre(c[7]),
            "low":   _bmce_nombre(c[8]),
            "vol":   int(_bmce_nombre(c[5]) or 0),
            "asof":  seance,
            "heure": c[1],
        }
    if sans_corresp:
        logger.info(f"BMCE : {len(sans_corresp)} libellés sans correspondance "
                    f"— {', '.join(sans_corresp[:5])}")
    if posterieures:
        logger.warning(f"BMCE : {len(posterieures)} ligne(s) écartée(s), heure du "
                       f"dernier échange postérieure au relevé de {heure_releve} "
                       f"— séance antérieure, pas celle du {seance} : "
                       f"{', '.join(posterieures[:8])}")
    if out:
        logger.info(f"BMCE Capital Bourse : {len(out)} titres cotés (séance {seance})")
    return out


def _construire_alias():
    """{nom normalisé: ticker}, depuis la table d'alias déjà maintenue.

    `pipeline/ticker_aliases.py` sert au rattachement des actualités ; elle
    connaît les noms d'usage de la place, ce qui est exactement ce dont on a
    besoin pour lire un tableau écrit par des humains. La réutiliser évite une
    table de plus à tenir à jour — l'anti-pattern « duplication de config ».
    """
    table = {}
    try:
        sys.path.insert(0, str(Path(__file__).parent / "pipeline"))
        from ticker_aliases import TICKER_ALIASES
    except ImportError:
        return table
    for tk, alias in TICKER_ALIASES.items():
        table[_normaliser_libelle(tk)] = tk
        for a in alias:
            table.setdefault(_normaliser_libelle(a), tk)
    return table


def _normaliser_libelle(s):
    """Majuscules sans accents ni ponctuation, pour apparier des raisons sociales."""
    s = unicodedata.normalize("NFD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z0-9]", "", s.upper())


def _ligne_indice_cdg(code: str):
    """La charge utile `INDICE-SYNTHESE` d'un indice, ou None.

    ⚠️ LE CODE N'EST PAS LE NOM — découvert le 25/09/2026 en interrogeant le
    fournisseur, jamais en le devinant.

        `MASI`   → Libelle « MASI »      ✅
        `MASI20` → chaînes VIDES, Valid=true, aucune erreur     ⚠️
        `MSI20`  → Libelle « MASI 20 »   ✅

    Un code inconnu **n'échoue pas** : il renvoie une réponse valide dont tous
    les champs sont des chaînes vides. Une devinette plausible produit donc un
    indice silencieusement creux, pas une exception. C'est exactement le piège
    déjà rencontré sur `IDB_TICKER_MAP`, où le `SNA` du bulletin est Stokvis.

    ⚠️ Le champ `ISIN` de la réponse MASI 20 vaut « MASI20 » alors que le
    paramètre qui l'atteint est « MSI20 ». Deux graphies dans la même charge
    utile : raison de plus pour ne rien supposer.

    L'identité retournée est confirmée par l'ARITHMÉTIQUE et non par le code :
    le `CoursVeille` de MSI20 vaut 1 294,1574, exactement la clôture du MASI 20
    au 24/09 publiée ailleurs.
    """
    corps = {"ACTIONS": [{
        "ACTION": {"NAME": "INDICE-SYNTHESE", "TYPE": "SELECT",
                   "VALUE": "INDICE-SYNTHESE"},
        "PARAMS": [{"NAME": "Lang_", "TYPE": "S", "VALUE": "fr"},
                   {"NAME": "Espace_", "TYPE": "I", "VALUE": "1"},
                   {"NAME": "Indice_", "TYPE": "S", "VALUE": code}]}]}
    r = requests.post(CDG_API, json=corps, timeout=30, headers={
        **HEADERS,
        "Content-Type": "application/json",
        "Referer": "https://www.cdgcapitalbourse.ma/Bourse/market",
        "Origin":  "https://www.cdgcapitalbourse.ma"})
    if r.status_code != 200:
        logger.warning(f"indice {code} CDG : HTTP {r.status_code}")
        return None
    bloc = r.json()[0]["INDICE-SYNTHESE"]
    if not bloc.get("Valid"):
        logger.warning(f"indice {code} CDG : réponse invalide")
        return None
    ligne = (bloc.get("Data") or [None])[0]
    # ⚠️ `Cours` vide — et non absent — est la signature d'un code inconnu.
    if not ligne or not ligne.get("Cours"):
        logger.warning(f"indice {code} CDG : charge utile creuse — "
                       f"le code est-il celui du fournisseur ?")
        return None
    return ligne


def _dater_synthese_par_son_contenu(ligne, asof, seances=None, aujourd_hui=None):
    """La date d'une ligne `INDICE-SYNTHESE`, vérifiée sur son CONTENU. Pure
    si `seances` et `aujourd_hui` sont fournis.

    ⚠️ 16/12/2026 — UNE LIGNE DU JOUR DATÉE DE LA VEILLE. En pleine séance du
    16/12, CDG servait `DateCotation` « 15/12/2026 08:03:01 » avec les
    chiffres du 16 : `CoursVeille` valait 16 224,9939, la clôture du 15/12 que
    nous avions gravée, au dix-millième. L'état du marché s'enregistrait donc
    sous le 15/12 — refusé, à raison, puisque la séance échue ne se réécrit
    pas — et le 16/12 n'existait pas : `_etat_marche()` publiait le volume du
    15 (246,3 M DH) à côté d'un indice du 16, et la garde de publication a
    refusé quatre passages (09h55 → 12h55), le briefing totalisant 32,7 M DH.

    La preuve est arithmétique, pas une préférence : si la veille annoncée
    par la ligne EST la clôture enregistrée du jour qu'elle porte, la ligne
    décrit une séance postérieure. On la date alors du jour du relevé, s'il
    est postérieur et que la ligne compte des transactions ; sinon on ne sait
    pas, et on rend None plutôt qu'une date fausse.
    """
    try:
        veille = float(ligne.get("CoursVeille") or 0)
    except (TypeError, ValueError):
        return asof
    if not asof or not veille:
        return asof
    if seances is None:
        try:
            from pipeline.masi_history import _charger as _seances_masi
            seances = _seances_masi()
        except Exception:
            return asof
    cloture = seances.get(str(asof)[:10])
    if cloture is None or abs(float(cloture) - veille) > 1e-4:
        return asof
    jour = aujourd_hui or datetime.now(_tz_maroc()).strftime("%Y-%m-%d")
    try:
        transactions = int(float(ligne.get("NbrTransaction") or 0))
    except (TypeError, ValueError):
        transactions = 0
    # Seule la PREMIÈRE séance possible après `asof` peut être celle de la
    # ligne : un passage de nuit (le 17 à 04h, ligne toujours datée du 15)
    # ne doit pas la dater du 17. Un férié mobile entre les deux laisse la
    # date inconnue, ce qui est le côté sûr.
    suivante = datetime.strptime(str(asof)[:10], "%Y-%m-%d").date() + timedelta(days=1)
    while suivante.weekday() >= 5 or est_ferie_fixe(suivante.isoformat()):
        suivante += timedelta(days=1)
    if jour == suivante.isoformat() and transactions > 0:
        logger.warning(f"indice CDG : DateCotation au {asof}, mais son cours de veille "
                       f"({veille}) est la clôture du {asof} — ligne datée du {jour}")
        return jour
    logger.warning(f"indice CDG : DateCotation au {asof} contredite par son cours de "
                   f"veille ({veille}) — date inconnue, ligne non datée")
    return None


def _jour_sans_seance(date_iso):
    """Vrai si la Bourse ne cote pas ce jour-là : samedi, dimanche ou férié
    à date fixe. Un férié mobile n'est pas connu ici : faux par défaut."""
    try:
        jour = datetime.strptime(str(date_iso)[:10], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return False
    return jour.weekday() >= 5 or bool(est_ferie_fixe(jour.isoformat()))


def fetch_masi_cdg():
    """Indice MASI depuis CDG Capital Bourse. Renvoie None si indisponible.

    Ajouté le 28/08 parce que le contrôle de séance a signalé le seul défaut
    qui restait ce jour-là : 73 titres cotés au 28, mais un indice daté du 27.
    On avait migré les PRIX vers CDG sans migrer l'INDICE, qui restait servi
    par IDBourse — la source dont le retard d'un jour avait justement motivé
    la bascule.

    La preuve est dans la charge utile elle-même : le `CoursVeille` de CDG
    valait 19046.9191, exactement ce qu'IDBourse nous donnait comme valeur
    « du jour ». La veille de l'un était l'aujourd'hui de l'autre.

    ⚠️ `DateCotation` porte une heure (08:03) qui n'est pas celle de la
    clôture. On n'en retient que la DATE — la seule chose dont la chaîne a
    besoin pour arbitrer — sans rien conclure de l'heure.
    """
    try:
        ligne = _ligne_indice_cdg("MASI")
        if not ligne:
            return None
        # « 28/08/2026 08:03:00 » → « 2026-08-28 »
        brut = str(ligne.get("DateCotation") or "")
        asof = None
        if re.match(r"\d{2}/\d{2}/\d{4}", brut):
            j, mo, a = brut[:10].split("/")
            asof = f"{a}-{mo}-{j}"
        asof = _dater_synthese_par_son_contenu(ligne, asof)
        # ⚠️ 20/12/2026 — UNE LIGNE DATÉE D'UN SAMEDI. Au passage manuel du
        # dimanche 20/12, CDG servait `DateCotation` au 19/12, un samedi :
        # cours 16 186,88 (+0,21 %), mais largeur et montant échangé copiés
        # au centime de la séance du 18. La date a gagné l'arbitrage contre
        # IDBourse (18/12), la ligne s'est inscrite dans les deux historiques
        # et le faux MASI a été publié ; le contrôle de séance n'a échoué
        # qu'après. Même famille que le 06/11 : une date fictive ne doit
        # jamais participer à un arbitrage. Un jour où la Bourse ne cote
        # pas, la ligne est écartée avant toute écriture.
        if asof and _jour_sans_seance(asof):
            logger.warning(f"MASI CDG daté du {asof}, jour sans séance — ligne écartée")
            return None
        # ⚠️ TRENTE CHAMPS SERVIS, TROIS LUS — corrigé le 24/09/2026.
        #
        # Le CLAUDE.md le signalait depuis le 28/08 : « l'endpoint livre en
        # prime la largeur de marché — hausses, baisses, inchangés, nombre de
        # valeurs — NON EXPLOITÉE pour l'instant ». Elle partait à la poubelle
        # à chaque run, quatre fois par jour ouvré.
        #
        # ⚠️ Et le YTD y est aussi. Le WeightEngine le déclare « non calculable
        # aujourd'hui », ce qui neutralise deux régimes de pondération depuis
        # l'origine du projet. `VariationAnneeP` le donne.
        #
        # La collecte n'entre dans AUCUN calcul : elle constitue l'historique
        # sans lequel aucune mesure ne sera possible (R8).
        try:
            from pipeline.marche_history import enregistrer as _marche
            if ECRITURE_AUTORISEE and _marche(ligne, asof):
                logger.info("état du marché enregistré pour la séance "
                            f"{asof} — {ligne.get('NbrHausse')} hausses / "
                            f"{ligne.get('NbrBaisse')} baisses")
        except Exception as _e:
            # Une collecte annexe ne doit jamais empêcher la publication.
            logger.warning(f"état du marché non enregistré ({_e})")

        return {"value": float(ligne["Cours"]),
                "chg": float(ligne.get("VariationP") or 0),
                "asof": asof}
    except Exception as e:
        logger.warning(f"MASI CDG indisponible : {e}")
        return None


def fetch_masi():
    """Indice MASI (variation % pour contexte marché).

    Deux sources, arbitrées par la DATE et jamais par la préférence — même
    règle que pour les cours (R3). CDG est interrogée d'abord parce qu'elle
    est aujourd'hui la source de référence, mais si elle prend du retard un
    jour, IDBourse reprend la main d'elle-même.
    """
    cdg = fetch_masi_cdg() or _indice_officiel("MASI")

    # 45 s et non les 10 s par défaut : mesuré le 12/08, cet endpoint répond en
    # 33 secondes. Il échouait donc à chaque run et l'indice restait à zéro dans
    # l'en-tête du terminal — sans que rien ne le signale, `fetch_masi` renvoyant
    # silencieusement {value: 0} en cas d'échec.
    m = idb_get("/api/proxy/masi-data", timeout=45)
    if m and m.get("value"):
        # La charge utile porte sa propre date, qu'on ne lisait pas. Relevé le
        # 14/08 : l'endpoint servait encore la valeur du 10/08 et l'en-tête
        # l'affichait comme l'indice du jour. Quatre jours d'un chiffre faux.
        #
        # ⚠️ Le drapeau `stale` de la source ne dit PAS « donnée périmée » : il
        # dit « pas en direct », et il vaut true dès la clôture. S'y fier
        # allumait l'alerte en permanence hors séance — donc en permanence pour
        # un produit J+1 publié avant l'ouverture. Une alerte toujours allumée
        # n'alerte plus. Seule la date fait foi, et elle suffit : au 14/08 la
        # charge utile était datée du 10, la comparaison l'aurait attrapée.
        asof = str(m.get("date") or "")[:10]
        # Repère de séance. IDB_ASOF vient de la cotation des titres ; quand
        # IDBourse est muette — panne, ou jour férié où son API renvoie 500 —
        # il est vide, et plus rien ne contredit une charge utile qui se date
        # elle-même du jour. Relevé le 21/08, férié : l'indice valait la
        # clôture du 19 et s'affichait « à jour au 21 ». On retombe alors sur
        # la dernière séance présente dans les chandelles.
        try:
            sys.path.insert(0, str(Path(__file__).parent / "pipeline"))
            from seance import derniere_seance_connue
            reference = IDB_ASOF or derniere_seance_connue()
        except Exception:
            reference = IDB_ASOF
        # Un week-end ou un férié à date fixe tranche à lui seul : la Bourse n'a pas coté,
        # donc l'indice ne peut pas être celui du jour.
        impossible = _jour_sans_seance(asof)
        perime = (bool(reference) and bool(asof) and asof < reference) or impossible
        # Quand la source se date d'un jour sans cotation, sa date est fausse
        # et l'afficher telle quelle ferait mentir le badge (« ⚠ 21/08 » pour
        # une valeur du 19). On retient alors la dernière séance réelle : c'est
        # la date la plus tardive à laquelle cette valeur a pu être produite.
        if impossible and reference:
            logger.warning(f"MASI : la source le date du {asof}, jour férié — "
                           f"ramené à la séance du {reference}")
            asof = reference
        elif perime:
            logger.warning(f"MASI périmé — valeur de la séance {asof or 'inconnue'}")
        idb = {"value": float(m["value"]),
               "chg": float(m.get("variation", 0) or 0),
               "asof": asof or None, "stale": perime}
        return _arbitrer_masi(cdg, idb, reference)

    logger.warning("MASI IDBourse indisponible")
    if cdg:
        return _arbitrer_masi(cdg, None, IDB_ASOF)
    logger.warning("MASI indisponible des deux sources — l'en-tête affichera 0")
    return {"value": 0, "chg": 0, "asof": None, "stale": True}


def _arbitrer_masi(cdg, idb, reference):
    """Retient l'indice de la séance la plus récente. La date arbitre (R3).

    À égalité de date, CDG l'emporte : c'est une société de bourse agréée,
    IDBourse une plateforme d'information qui lit elle-même une copie.
    """
    if cdg and (not idb or not idb.get("asof")
                or (cdg.get("asof") or "") >= idb["asof"]):
        asof = cdg.get("asof")
        # Périmé si la séance de l'indice est antérieure à celle des cours,
        # ou si la source le date d'un jour où la Bourse n'a pas coté.
        perime = bool(_jour_sans_seance(asof)) or (
            bool(reference) and bool(asof) and asof < reference)
        if idb and idb.get("asof") and (cdg.get("asof") or "") > idb["asof"]:
            logger.info(f"MASI : CDG au {asof} devance IDBourse au "
                        f"{idb['asof']} — CDG retenue")
        return {"value": cdg["value"], "chg": cdg["chg"],
                "asof": asof, "stale": perime}
    return idb

def fetch_history(ticker, days=90):
    """Historique OHLCV Médias24 → DataFrame."""
    isin = ISIN_MAP.get(ticker)
    if not isin:
        return pd.DataFrame()
    to   = datetime.now()
    frm  = to - timedelta(days=days + 30)  # marge pour weekends/jours fériés
    data = med_get({
        "method": "getPriceHistory",
        "ISIN":   isin,
        "from":   frm.strftime("%Y-%m-%d"),
        "to":     to.strftime("%Y-%m-%d"),
    })
    recs = data.get("result") if data else None
    if not isinstance(recs, list) or len(recs) < 5:
        return pd.DataFrame()

    rows = []
    for r in recs:
        try:
            raw = r.get("date", "")
            if "/" in raw:
                d, m, y = raw.split("/")
                dt = datetime(int(y), int(m), int(d))
            else:
                dt = datetime.fromisoformat(raw[:10])
            rows.append({
                "date":  dt,
                "close": float(r.get("value") or 0),
                "high":  float(r.get("max")   or r.get("value") or 0),
                "low":   float(r.get("min")   or r.get("value") or 0),
                "vol":   float(r.get("volume") or 0),
            })
        except Exception as _err:  # noqa: BLE001
            logger.warning(f"fetch_history : ignoré, {_err!r}")
            continue

    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows).sort_values("date").reset_index(drop=True)
    df = df[df["close"] > 0]
    df["open"] = df["close"].shift(1).fillna(df["close"])
    return df.tail(days)

# ─────────────────────────────────────────────────────────────────────────────
# INDICATEURS TECHNIQUES
# ─────────────────────────────────────────────────────────────────────────────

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
    """Moyenne mobile simple."""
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

def calc_macd(closes: pd.Series, fast=12, slow=26, signal=9) -> tuple:
    """MACD(12,26,9) — retourne (macd, signal, histogram) ou (None,None,None)."""
    if len(closes) < slow + signal:
        return None, None, None
    ema_fast   = closes.ewm(span=fast, adjust=False).mean()
    ema_slow   = closes.ewm(span=slow, adjust=False).mean()
    macd_line  = ema_fast - ema_slow
    sig_line   = macd_line.ewm(span=signal, adjust=False).mean()
    histogram  = macd_line - sig_line
    return (
        round(float(macd_line.iloc[-1]), 4),
        round(float(sig_line.iloc[-1]),  4),
        round(float(histogram.iloc[-1]), 4),
    )

def calc_bollinger(closes: pd.Series, period=20, n_std=2.0) -> tuple:
    """Bollinger Bands(20,2) — retourne (upper, middle, lower) ou (None,None,None)."""
    if len(closes) < period:
        return None, None, None
    tail    = closes.tail(period)
    middle  = tail.mean()
    std     = tail.std(ddof=0)
    return (
        round(float(middle + n_std * std), 2),
        round(float(middle), 2),
        round(float(middle - n_std * std), 2),
    )

def calc_stoch(closes: pd.Series, highs: pd.Series, lows: pd.Series,
               k_period=14, d_period=3) -> tuple:
    """Stochastique(14,3) — retourne (%K, %D) ou (None, None)."""
    if len(closes) < k_period:
        return None, None
    k_values = []
    for i in range(d_period):
        idx   = len(closes) - 1 - i
        if idx < k_period - 1:
            break
        c     = float(closes.iloc[idx])
        hh    = float(highs.iloc[idx - k_period + 1: idx + 1].max())
        ll    = float(lows.iloc[idx  - k_period + 1: idx + 1].min())
        denom = hh - ll
        k_values.append(100 * (c - ll) / denom if denom > 0 else 50.0)
    if not k_values:
        return None, None
    k_now = round(k_values[0], 2)
    d_now = round(float(np.mean(k_values)), 2)
    return k_now, d_now

def calc_obv(closes: pd.Series, volumes: pd.Series) -> int:
    """On-Balance Volume — pression acheteur cumulée."""
    if len(closes) < 2:
        return 0
    obv = 0
    prev = float(closes.iloc[0])
    for i in range(1, len(closes)):
        c   = float(closes.iloc[i])
        vol = float(volumes.iloc[i]) if i < len(volumes) else 0
        if c > prev:
            obv += vol
        elif c < prev:
            obv -= vol
        prev = c
    return int(obv)


def calc_adx(highs: pd.Series, lows: pd.Series, closes: pd.Series,
             period: int = 14) -> tuple:
    """ADX de Wilder (14) — retourne (adx, +DI, -DI) ou (None, None, None)."""
    n = len(closes)
    if n < period * 2 + 1:
        return None, None, None
    try:
        h = highs.values.astype(float)
        l = lows.values.astype(float)
        c = closes.values.astype(float)
        tr   = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])))
        pdm  = np.where((h[1:] - h[:-1]) > (l[:-1] - l[1:]), np.maximum(h[1:] - h[:-1], 0), 0)
        mdm  = np.where((l[:-1] - l[1:]) > (h[1:] - h[:-1]), np.maximum(l[:-1] - l[1:], 0), 0)
        # Wilder smoothing
        def wilder(arr, p):
            s = np.zeros(len(arr))
            s[p - 1] = arr[:p].sum()
            for i in range(p, len(arr)):
                s[i] = s[i - 1] - s[i - 1] / p + arr[i]
            return s
        atr  = wilder(tr,  period)
        pdi_ = wilder(pdm, period)
        mdi_ = wilder(mdm, period)
        with np.errstate(divide="ignore", invalid="ignore"):
            pdi = np.where(atr > 0, 100 * pdi_ / atr, 0)
            mdi = np.where(atr > 0, 100 * mdi_ / atr, 0)
            dx  = np.where((pdi + mdi) > 0, 100 * np.abs(pdi - mdi) / (pdi + mdi), 0)
        # ⚠️ `wilder()` renvoie une SOMME lissée, pas une moyenne. Pour +DI et
        # -DI cela n'a aucune conséquence : le rapport `100 * pdi_ / atr`
        # annule l'échelle. Pour l'ADX, la somme était publiée telle quelle —
        # donc environ QUATORZE FOIS la vraie valeur.
        #
        # Mesuré le 03/09/2026 sur les 73 titres pourvus d'un ADX : 72 hors
        # des bornes [0, 100], DAR à 937,8 · NEJ 693,7 · IAM 560,6.
        # Signalé par un audit extérieur ; l'indicateur était faux depuis
        # l'origine et personne ne l'avait vu — aucun test ne bornait sa valeur.
        #
        # Diviser par la période rétablit la forme de Wilder :
        #   somme/p à l'amorce   = moyenne des p premiers DX
        #   puis (s - s/p + x)/p = moyenne_préc × (p-1)/p + DX/p
        #
        # ⚠️ Le classement n'était PAS faussé : `calc_score_tech` ne reçoit pas
        # l'ADX, il ne sert qu'à l'affichage. Mais toute lecture de force de
        # tendance était invalide.
        # ⚠️ 01/01/2027 (TECH-01) : le premier DX valable est celui d'indice
        # `period - 1`, où `wilder()` a sa première somme. Partir de `period` le
        # sautait : sur une série courte, l'écart atteignait 0,4 point (NRJ).
        adx = wilder(dx[period - 1:], period) / period
        if len(adx) == 0 or adx[-1] == 0:
            return None, None, None
        return (round(float(adx[-1]), 1),
                round(float(pdi[-1]), 1),
                round(float(mdi[-1]), 1))
    except Exception:
        return None, None, None


# ─────────────────────────────────────────────────────────────────────────────
# ⚠️ MOTEUR DE SCORE v5.3 — RETIRÉ LE 06/11/2026 (lot 2 du retrait, décision
# d'Abd Moutalib du 06/11 : « l'ancien scoring doit disparaître »).
#
# Le terminal affichait déjà le seul Score BVC (#325) et tous les lecteurs de
# la note v5.3 étaient passés au Score BVC (lot 1, #326). Sont retirés d'ici :
# `calc_score_tech` (pilier technique), `get_weights` (pondération
# Fond 72,22 / Tech 27,78, modulée par titre), `compute_v53` (note et paliers
# ACHETER … ÉVITER FORT), `_signal_publie` (suspension, données insuffisantes,
# non comparable, couverture partielle, plafond de liquidité du verdict) et
# `_setup_technique`. Les champs publiés `v53`, `sig`, `score_fond`,
# `score_tech`, `poids`, `bonus`, `setup`, `verdict_plafonne` et
# `score_version` partent avec eux.
#
# Restent publiés, inchangés : la note fondamentale (`note_fond`), la note par
# famille (`note_fond_metier`), `technique_neutralise`, `_meta` (confiance,
# `non_comparable`, suspension…), le Score BVC, les alertes, le risque.
#
# La trace : l'historique git, `pipeline/score_history.json` (colonnes v53,
# score_fond, score_tech, poids, sig jusqu'au 06/11/2026) et, pour la formule
# du pilier technique, `pipeline/mesure_score_tech.py`, qui en garde une copie
# figée pour rejouer sa mesure.
# ─────────────────────────────────────────────────────────────────────────────

def _indicateurs_depuis_candles(df_candles):
    """Recalcule les indicateurs depuis les chandelles stockées.

    `historical_data.json` est un cache dérivé, pas une source d'autorité.
    S'il manque une entrée alors que `pipeline/candles/TICKER.json` existe,
    le moteur doit pouvoir continuer sans retomber sur un ancien `data.json`.
    """
    if df_candles is None or not len(df_candles):
        return {}
    try:
        x = df_candles.copy()
        for col in ("c", "h", "l"):
            if col not in x:
                return {}
            x[col] = pd.to_numeric(x[col], errors="coerce")
        x = x.dropna(subset=["c", "h", "l"])
        if x.empty:
            return {}

        closes = x["c"]
        highs = x["h"]
        lows = x["l"]

        out = {
            # RSI sur les SÉANCES ÉCHANGÉES seulement (pipeline/seance.py).
            "rsi": calc_rsi(clotures_echangees(
                closes, x["v"] if "v" in x else None, highs, lows,
                x["o"] if "o" in x else None)),
            "ma20": calc_ma(closes, 20),
            "ma50": calc_ma(closes, 50),
            "ma200": calc_ma(closes, 200),
            "macd": None,
            "macd_signal": None,
            "macd_hist": None,
            "bb_upper": None,
            "bb_mid": None,
            "bb_lower": None,
            "stoch_k": None,
            "stoch_d": None,
            "h90": None,
            "l90": None,
            "h52w": None,
            "l52w": None,
            "last_close": round(float(closes.iloc[-1]), 2),
            "last_date": str(x["d"].iloc[-1])[:10] if "d" in x else None,
            "n_candles": int(len(x)),
        }

        if len(closes) >= 35:
            out["macd"], out["macd_signal"], out["macd_hist"] = calc_macd(closes)
        if len(closes) >= 20:
            out["bb_upper"], out["bb_mid"], out["bb_lower"] = calc_bollinger(closes)
        if len(closes) >= 14:
            out["stoch_k"], out["stoch_d"] = calc_stoch(closes, highs, lows)

        if "d" in x:
            dates = pd.to_datetime(x["d"], errors="coerce")
            ref = pd.Timestamp(date_analyse())
            m90 = dates >= ref - pd.Timedelta(days=90)
            m52 = dates >= ref - pd.Timedelta(weeks=52)
            if m90.any():
                out["h90"] = round(float(highs[m90].max()), 2)
                out["l90"] = round(float(lows[m90].min()), 2)
            if m52.any():
                out["h52w"] = round(float(highs[m52].max()), 2)
                out["l52w"] = round(float(lows[m52].min()), 2)

        if out["h90"] is None:
            out["h90"] = round(float(highs.max()), 2)
            out["l90"] = round(float(lows.min()), 2)
        if out["h52w"] is None:
            out["h52w"] = round(float(highs.max()), 2)
            out["l52w"] = round(float(lows.min()), 2)
        return out
    except Exception as e:
        logger.warning(f"indicateurs depuis candles impossibles : {e}")
        return {}


def _volume_median(df_candles, n=20):
    """Volume médian des `n` dernières séances, EN TITRES. None si indéterminable.

    La médiane, et non la moyenne : une seule séance animée sur un titre mort
    suffirait à faire remonter une moyenne, alors que la médiane reste à zéro.

    ⚠️ Cette grandeur ne se compare PAS d'un titre à l'autre — voir
    `_echange_median_dh()`, qui est ce sur quoi le plafond de liquidité
    s'appuie désormais.
    """
    if df_candles is None:
        return None
    try:
        v = df_candles["v"].tail(n).dropna()
        return float(v.median()) if len(v) else None
    except Exception:
        return None


def _echange_median_dh(df_candles, n=20):
    """Montant médian échangé par séance, en dirhams. None si indéterminable.

    ⚠️ POURQUOI EN DIRHAMS, ET PAS EN TITRES — corrigé le 24/09/2026.

    Le plafond de liquidité comptait des TITRES. Or un titre n'est pas une
    unité comparable :

        10 titres de CMT à 3 567 DH  =  35 670 DH
        10 titres d'ADH  à    37 DH  =     370 DH

    Le même seuil traitait les deux identiquement. Mesuré sur la livraison du
    24/09, le plafond ne frappait que 7 titres alors que **27 échangeaient
    moins de 100 000 DH par séance** — et il en laissait passer deux à 5/5 :

        SRM   6 224 DH par séance — et c'est un MASI 1
        MIC  31 872 DH par séance

    Une étude externe de la liquidité de la cote, conduite indépendamment,
    compte 32 titres sous 100 kMAD d'ADTV. Le même ordre de grandeur, par une
    autre voie.

    ⚠️ Le produit se fait séance par séance AVANT la médiane, et non médiane du
    volume × dernier cours : un titre dont le cours a doublé sur la fenêtre
    verrait sinon son activité passée réévaluée au prix d'aujourd'hui.

    ⚠️ C'est une approximation — le vrai montant échangé utilise le cours moyen
    pondéré de chaque séance, que nous n'avons pas. La clôture en est le
    meilleur substitut disponible, et l'écart reste sans effet à l'échelle
    d'un seuil de liquidité.
    """
    if df_candles is None:
        return None
    try:
        bloc = df_candles.tail(n)
        v = bloc["v"].astype(float)
        c = bloc["c"].astype(float)
        montants = (v * c).dropna()
        return float(montants.median()) if len(montants) else None
    except Exception:
        return None


def _est_rediffusion(chg, vol, df_candles, seance=None):
    """Le cours annoncé est-il une rediffusion plutôt qu'une cotation ?

    Deux signatures, établies contre le bulletin officiel du 01/09/2026 :

    1. **R9 littérale** — `chg=0` ET `vol=0`. La source sert son cours de
       référence comme s'il s'agissait du cours du jour. Minière Touissit
       affichait ainsi un prix daté du 01/09, non périmé, alors que le bulletin
       officiel portait « cours 0,00 » : elle n'avait pas coté.

    2. **Volume rejoué** — `chg=0`, et un volume identique à celui de la séance
       précédente pour une clôture elle aussi identique. Réalisations Mécaniques
       affichait 465,0 DH pour 56 titres le 31/08, puis exactement 465,0 pour
       exactement 56 titres le 01/09 — quand le bulletin dit qu'elle n'a pas
       coté. Un volume réel ne se répète pas au titre près.

    ⚠️ Ne PAS confondre avec un titre qui cote à prix inchangé : le 28/08, six
    valeurs affichaient `chg=0` avec des volumes de 1 à 37 titres, tous
    différents de la veille. Elles avaient bien coté. C'est la RÉPÉTITION qui
    trahit, pas la stabilité.

    ⚠️ Le détecteur de séance fantôme ne voit pas ces cas : il raisonne à
    l'échelle du marché, et le marché, lui, a coté ce jour-là.

    ⚠️⚠️ `seance` est INDISPENSABLE, et son oubli a produit un faux positif dès
    la première mise en service. Le cache de chandelles contient DÉJÀ la bougie
    du jour, écrite par un run antérieur — comparer à `iloc[-1]` revient donc à
    comparer la ligne du jour à elle-même, ce qui est toujours vrai. AtlantaSanad
    et CFG Bank ont ainsi été marqués périmés alors que le bulletin officiel
    leur donnait 962 et 3 745 titres échangés. On cherche la dernière séance
    STRICTEMENT ANTÉRIEURE, jamais la dernière tout court.
    """
    if chg is None or (chg or 0) != 0:
        return False
    if not vol:
        return True                       # R9 littérale
    if df_candles is None or len(df_candles) < 2 or not seance:
        return False
    try:
        anterieures = df_candles[df_candles["d"].astype(str) < str(seance)]
        if not len(anterieures):
            return False
        veille = anterieures.iloc[-1]
        return bool(float(veille.get("v") or 0) == float(vol)
                    and float(veille.get("c") or 0) > 0)
    except Exception:
        return False


FAITS_DATA: dict = {}
_TAUX_MAD_TND: dict = {}   # règle g, 20/10/2026 — rempli au démarrage de run()
JOURS_RATTRAPAGE_BCT = 10  # jours calendaires redemandés à la BCT (19/12/2026)


def _completer_taux_bct(live_prices: dict) -> list:
    """Relève à la BCT les taux MAD → TND manquants pour la date de cours des
    titres dont les comptes sont en TND (`FAITS_DATA[t]["devise"]`). Range
    chaque taux dans `datasets/change_mad_tnd.json` et `_TAUX_MAD_TND`. Une
    panne réseau est signalée, jamais bloquante. Renvoie les dates rangées."""
    dates = sorted({str((live_prices.get(t) or {}).get("asof") or "")[:10]
                    for t, e in FAITS_DATA.items()
                    if isinstance(e, dict) and e.get("devise") == "TND"} - {""})
    # ⚠️ 19/12/2026 — LA BCT PUBLIE EN RETARD. Relevé le 19/12 à 22h : dernière
    # journée publiée le 16/12 (17/12 absent, 2 jours ouvrés de retard). Le
    # passage du soir ne demandait QUE la journée du cours, pas encore publiée,
    # et ne revenait jamais sur les jours passés : rien rangé du 18/11 au 19/12.
    # Désormais chaque passage redemande aussi les jours ouvrés manquants des
    # JOURS_RATTRAPAGE_BCT derniers jours. Chaque taux reste rangé sous SA
    # journée publiée (relever() refuse toute autre date).
    if dates:
        from datetime import date as _date, timedelta as _td
        try:
            fin = _date.fromisoformat(dates[-1])
            for k in range(1, JOURS_RATTRAPAGE_BCT + 1):
                j = fin - _td(days=k)
                if j.weekday() < 5:
                    dates.append(j.isoformat())
        except ValueError:
            pass
        dates = sorted(set(dates))
    manquantes = [d for d in dates if d not in _TAUX_MAD_TND]
    if not manquantes:
        return []
    ranges = []
    try:
        from pipeline.change_bct import TAUX, relever
        doc = json.loads(TAUX.read_text(encoding="utf-8")) if TAUX.exists() else {"taux": {}}
        for d in manquantes:
            r = relever(d)
            if r:
                doc.setdefault("taux", {})[d] = r
                _TAUX_MAD_TND[d] = r
                ranges.append(d)
            else:
                logger.info(f"  taux BCT du {d} : journée non encore publiée, pas de conversion")
        if ranges:
            TAUX.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            logger.info(f"  taux BCT relevé(s) : {', '.join(ranges)}")
    except Exception as _e:                                # noqa: BLE001
        logger.warning(f"  taux BCT non relevés ({_e}) — capitalisation en TND non convertie")
    return ranges


def _cap_en_devise(cap_mdh, prix_asof, devise, taux):
    from pipeline.change_bct import cap_en_devise
    return cap_en_devise(cap_mdh, prix_asof, devise, taux)


def _cp_s1_pour_pb(ticker: str):
    """Fonds propres part du groupe au 30/06/2026 relevés sur pièce, ou None.

    ({"valeur": MMAD, "date": "2026-06-30", "source": citation}) quand l'entrée
    S1 du titre porte `capitaux_propres_pg_30_06_2026` ET sa citation
    (`source_capitaux_propres`). Le drapeau `pb_sur_cp_s1` n'est plus requis
    depuis le 22/10/2026 (voir `_fonds_propres_pb`)."""
    try:
        jeu = json.loads((Path(__file__).parent / "datasets"
                          / "resultats_s1_2026.json").read_text(encoding="utf-8"))
        t = (jeu.get("titres") or {}).get(ticker) or {}
        v = t.get("capitaux_propres_pg_30_06_2026")
        if v is None or not t.get("source_capitaux_propres"):
            return None
        return {"valeur": float(v), "date": "2026-06-30", "source": t["source_capitaux_propres"]}
    except (OSError, ValueError, TypeError):
        return None


_CP_DOSSIERS: dict | None = None


def _charger_cp_dossiers(dossier: Path | None = None) -> dict:
    """{ticker: fonds propres part du groupe du DERNIER bilan relevé} depuis
    `datasets/etats_financiers/<T>.json` (24/12/2026).

    ⚠️ Commande d'Abd Moutalib du 24/12 : 32 fiches affichaient un P/B au
    31/12/2025 alors que le bilan du 30/06/2026 était déjà relevé, page à page,
    dans nos dossiers (Risma 2,75 au lieu de 1,98 après son augmentation de
    capital). Seuls les dossiers tenus en dirhams entrent ici : Ennakl publie
    en dinars, ses ratios vivent dans `ratios_devise`."""
    from pipeline.fonds_propres_ratio import fonds_propres_pour_ratio
    out = {}
    for f in sorted((dossier or Path(__file__).parent / "datasets" / "etats_financiers").glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if d.get("unite", "MDH") != "MDH" or d.get("devise", "MAD") != "MAD":
            continue
        for p in (d.get("periodes") or {}).values():
            c = fonds_propres_pour_ratio(p.get("donnees") or {})
            v = c.get("valeur_mdh")
            if not isinstance(v, (int, float)) or isinstance(v, bool) or not p.get("cloture"):
                continue
            pieces = [c] if c.get("document") else list((c.get("composantes") or {}).values())
            pieces = [x for x in pieces if x.get("document") and x.get("page")]
            if not pieces:
                continue
            if f.stem not in out or p["cloture"] > out[f.stem]["date"]:
                refs = dict.fromkeys(f"{x['document']}, p. {x['page']}" for x in pieces)
                out[f.stem] = {"valeur": float(v), "date": p["cloture"], "source": " ; ".join(refs)}
    return out


def _cp_dossier(ticker: str):
    global _CP_DOSSIERS
    if _CP_DOSSIERS is None:
        _CP_DOSSIERS = _charger_cp_dossiers()
    return _CP_DOSSIERS.get(ticker)


def _pb_declare_ns(ticker: str, bilan_au: str) -> bool:
    """Le relevé semestriel déclare le P/B « n.s. » (Sanlam : comptes d'avant
    la fusion) tant que le dernier bilan ne dépasse pas la période du relevé."""
    try:
        jeu = json.loads((Path(__file__).parent / "datasets" / "resultats_s1_2026.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    blocs = [(jeu.get(k) or {}).get(ticker) for k in ("titres", "_avant_fusion", "_ecartes")]
    ns = any(isinstance(b, dict) and (b.get("ratios_ns") or {}).get("pb") for b in blocs)
    return ns and bilan_au <= str(jeu.get("fin_periode") or "2026-06-30")


def _motif_pb_absent(ticker: str):
    """Pourquoi aucun P/B n'est publié alors qu'un bilan est relevé, ou None.

    ⚠️ Des actions émises CONTRE ARGENT après la date du bilan comptent dans la
    capitalisation, pas leur produit dans les fonds propres : le ratio serait
    gonflé (Jet Energy : 15,1 au lieu d'environ 3). Le calcul corrigé du produit
    de l'émission (décision D5) attend l'accord d'Abd Moutalib ; d'ici là, rien
    n'est affiché et la raison l'est. Auto Hall, déjà publié, garde son P/B avec
    une réserve (`RESERVES_PB`)."""
    fp = _cp_dossier(ticker)
    if not fp:
        return None
    au = "/".join(reversed(fp["date"].split("-")))
    if fp["valeur"] <= 0:
        v = f"{fp['valeur']:.1f}".replace(".", ",").replace("-", "−")
        return f"fonds propres négatifs ({v} MDH au {au}) : un P/B n'aurait pas de sens"
    if ticker in RESERVES_PB:
        return None
    intro = INTRODUCTIONS.get(ticker)
    if intro and intro["date"] > fp["date"]:
        return (f"introduite en bourse le {'/'.join(reversed(intro['date'].split('-')))}, après le dernier bilan "
                f"relevé ({au}) : ses fonds propres ne comprennent pas l'effet de l'introduction")
    for m in (HISTORIQUE_ACTIONS.get(ticker) or {}).get("mouvements") or []:
        if m.get("nature") == "numeraire" and m["date"] > fp["date"]:
            n = f"{m['apres'] - m['avant']:,}".replace(",", " ")
            return (f"{n} actions émises contre argent le {'/'.join(reversed(m['date'].split('-')))}, après le "
                    f"dernier bilan relevé ({au}) : ce produit n'est pas encore dans les fonds propres publiés")
    return None


# Réserves publiées avec le P/B d'un titre (22/10/2026, lot B3). Une réserve
# dit ce que le ratio ne voit pas ; elle ne le corrige pas.
RESERVES_PB = {
    "T2S": ("l'argent levé à l'introduction en bourse de juillet n'est dans aucun des fonds "
            "propres déposés (ni au 31/12/2025, ni au 30/06/2026) : le P/B rapporte la "
            "capitalisation de toutes les actions cotées à des fonds propres qui ne comprennent "
            "pas cette levée"),
    "HAL": ("3 846 050 actions ont été émises à 65 DH le 02/09/2026 (environ 250 MDH) : elles comptent "
            "dans la capitalisation, mais leur produit n'est pas dans les fonds propres du 30/06/2026 ; "
            "le P/B affiché est donc surestimé"),
}


def _fonds_propres_pb(ticker: str):
    """Les fonds propres part du groupe les PLUS RÉCENTS relevés sur pièce.

    ⚠️ 22/10/2026, accord R8 d'Abd Moutalib (audit verificateur-finance, lot
    B4). Le P/B lisait les fonds propres du 31/12/2025 alors que 31 autres
    titres avaient déposé, et nous avions relevé page à page, ceux du
    30/06/2026 (IAM compris, relevé le 22/10) ; seul TQA (drapeau `pb_sur_cp_s1`, 06/10) était déjà au 30/06. Règle
    unique : la date la plus récente l'emporte. TMA 5,94 → 8,03 (dividende
    versé au 1er semestre), CTM −25,6 %, CIM +13,2 %, SNP +11,1 %…

    {"valeur": MMAD, "date": "AAAA-MM-JJ", "source": str} ou None."""
    cands = []
    e = FAITS_DATA.get(ticker)
    if isinstance(e, dict):
        cp = (e.get("faits") or {}).get("capitaux_propres_part_groupe")
        if isinstance(cp, dict) and cp.get("valeur") is not None:
            cands.append({"valeur": float(cp["valeur"]),
                          "date": f"{e.get('exercice', 2025)}-12-31",
                          "source": f"{e.get('document') or 'comptes déposés'} — {e.get('url')}, "
                                    f"p. {cp.get('page')}"})
    s1 = _cp_s1_pour_pb(ticker)
    if s1:
        cands.append(s1)
    # 24/12/2026 : le dossier d'états financiers complète les deux registres.
    # À date égale, le premier candidat l'emporte (`max` garde le premier) : le
    # relevé S1 reste prioritaire (DAR : consolidé au relevé, social au dossier).
    dossier = _cp_dossier(ticker)
    if dossier:
        cands.append(dossier)
    if not cands or _motif_pb_absent(ticker):
        return None
    dernier = max(cands, key=lambda c: c["date"])
    if _pb_declare_ns(ticker, dernier["date"]):
        return None
    return dernier


def _actions_pb(ticker: str):
    """Le nombre d'actions du P/B : LE MÊME que celui de la capitalisation.

    ⚠️ 22/10/2026, accord R8 (lot B3). La capitalisation lisait le nombre
    officiel de la Bourse (`_actions_bourse`) et le P/B celui de nos pièces
    (`_actions_sourcees`) : un même titre portait deux nombres d'actions. Sur
    79 titres où les deux existent, seul T2S diffère (22 584 118 contre
    21 785 174, l'« Augmentation de Capital Dirigeant ») ; le nombre officiel
    prime désormais pour les deux. Le BPA, lui, reste sur le nombre moyen
    pondéré de la période (IAS 33) : c'est une autre grandeur."""
    return _actions_bourse(ticker) or _actions_sourcees(ticker)


# Titres dont la déduction des actions autodétenues au P/B a reçu l'accord R8
# NOMINATIF d'Abd Moutalib. La déduction ne s'applique QU'À EUX : un fait cité
# pour un autre titre est lu mais ne change pas son P/B tant que l'accord
# manque (28/10/2026, relecture de la PR #310 : le fait de LHM vient de l'état
# C1 des comptes SOCIAUX, ses fonds propres sont CONSOLIDÉS — non recoupé).
ACCORD_AUTODETENUES_PB = {
    "ATW": "accord R8 d'Abd Moutalib du 27/10/2026",
}


def _actions_autodetenues_pb(ticker: str):
    """Les actions autodétenues relevées au rapport, à déduire au P/B, ou None.

    ⚠️ 27/10/2026, accord R8 d'Abd Moutalib (ATW). IAS 32 : les actions
    propres — y compris celles qu'une filiale consolidée détient (Wafa
    Assurance dans Attijariwafa : 13 602 015) — sont DÉDUITES des capitaux
    propres. Le P/B rapporte donc ces capitaux propres aux actions EN
    CIRCULATION, pas à toutes les actions émises : sinon le numérateur compte
    des titres dont le dénominateur a déjà retiré la valeur.

    Lit `faits.actions_autodetenues` (convention du 10/10/2026,
    `tests/test_actions_autodetenues.py`) et ne retient qu'un fait CITÉ :
    valeur entière, page, citation « … », forme de la preuve (`lecture`), et
    jamais un nombre moyen pondéré. Absence = « non trouvé » → None, jamais
    zéro. Un zéro n'existe que s'il est énoncé au rapport (BOA).

    Le nombre est celui de la clôture de l'exercice : un split postérieur
    (registre SPLITS, R11) le multiplie comme il multiplie les actions.

    {"nombre", "au", "page", "source", "nature", "accord"} ou None.
    """
    e = FAITS_DATA.get(ticker)
    if not isinstance(e, dict):
        return None
    f = (e.get("faits") or {}).get("actions_autodetenues")
    if not isinstance(f, dict):
        return None
    v, page, note = f.get("valeur"), f.get("page"), f.get("note") or ""
    if (not isinstance(v, int) or isinstance(v, bool) or v < 0
            or not isinstance(page, int) or "«" not in note or "»" not in note
            or not f.get("lecture")
            or "moyen pondéré" in (f.get("base") or "").lower()):
        return None
    au = f"{e.get('exercice', 2025)}-12-31"
    n = float(v)
    for sp in SPLITS.get(ticker, []):
        if sp["date"] > au:
            n *= sp["ratio"]
    return {"nombre": n, "au": au, "page": page,
            "source": f"{e.get('document') or 'comptes déposés'} — {e.get('url')}, p. {page}",
            "nature": f.get("nature"), "accord": ACCORD_AUTODETENUES_PB.get(ticker)}


def _pb_detail(ticker: str, price: float):
    """{"pb", "fonds_propres_au", "fonds_propres", "actions", "actions_en_circulation",
    "autodetenues", "reserve"} ou None.

    `actions` reste le nombre de la capitalisation (`_actions_pb`) ; le ratio
    se calcule sur `actions_en_circulation` = actions − autodétenues citées
    (`_actions_autodetenues_pb`, 27/10/2026), égal à `actions` sans fait cité.
    """
    if not price or price <= 0:
        return None
    fp = _fonds_propres_pb(ticker)
    n_emises = _actions_pb(ticker)
    if not fp or not n_emises or fp["valeur"] <= 0:
        return None
    auto = _actions_autodetenues_pb(ticker)
    if auto and not auto["accord"]:
        auto = None          # fait cité mais sans accord nominatif : P/B inchangé
    if auto and not auto["nombre"] < n_emises:
        logger.warning(f"{ticker} : {auto['nombre']:.0f} actions autodétenues pour "
                       f"{n_emises:.0f} émises — déduction écartée au P/B")
        auto = None
    n = n_emises - auto["nombre"] if auto else n_emises
    try:
        return {"pb": round(price * n / (fp["valeur"] * 1e6), 2),   # fonds propres en MMAD
                "fonds_propres_au": fp["date"], "fonds_propres": fp["valeur"],
                "fonds_propres_source": fp["source"], "actions": n_emises,
                "actions_en_circulation": n, "autodetenues": auto,
                "reserve": RESERVES_PB.get(ticker)}
    except (TypeError, ValueError):
        return None


def _trace_autodetenues_pb(ticker: str):
    """La trace publiée dans `_meta.pb_actions_autodetenues`, ou None.

    Seulement si la déduction a réellement servi à un P/B publié."""
    a = (_pb_detail(ticker, 1.0) or {}).get("autodetenues")
    if not a:
        return None
    return {"nombre": int(round(a["nombre"])), "au": a["au"], "page": a["page"],
            "source": a["source"], "nature": a["nature"], "accord": a["accord"]}


def _pb_sourcé(ticker: str, price: float):
    """Price-to-book calculé depuis des faits SOURCÉS, ou None.

        PB = cours × nombre d'actions ÷ capitaux propres part du groupe

    (Depuis le 27/10/2026 : actions EN CIRCULATION — moins les actions
    autodétenues citées au rapport, `_actions_autodetenues_pb`.)

    ⚠️ Pourquoi ce calcul remplace une constante, et pourquoi il rend None
    plutôt qu'une valeur de repli.

    Le champ `pb` publié venait de FOND_DATA, une table codée en dur, et
    portait `pb_fige: true` sur 80 titres sur 80. L'audit externe du 09/09 a
    montré que l'étiquette ne suffit pas : sur Alliances, la fiche annonçait
    0,80 — une société valorisée sous ses fonds propres — quand le calcul sur
    les comptes 2025 donne 2,32. **Le sens de l'information s'inversait.**
    « Une constante signalée comme figée reste une constante ; l'étiquette ne
    corrige pas le chiffre. »

    D'où le choix : calculer là où les deux termes sont sourcés et datés,
    n'afficher RIEN ailleurs. Publier un nombre faux avec un avertissement est
    pire que ne rien publier — le lecteur retient le nombre.

    Les capitaux propres retenus sont ceux de la PART DU GROUPE, cohérents
    avec un nombre d'actions de la société mère. Les prendre consolidés, donc
    minoritaires inclus, sous-estimerait le ratio.

    Depuis le 22/10/2026 : fonds propres les plus récents relevés sur pièce
    (`_fonds_propres_pb`), nombre d'actions de la capitalisation (`_actions_pb`).
    """
    d = _pb_detail(ticker, price)
    return d["pb"] if d else None


def _charger_actions_operateur() -> dict:
    """{ticker: nombre d'actions} déduit par l'opérateur. Fonction de lecture.

    ⚠️ 02/10/2026. Le nombre d'actions tiré de la capitalisation de
    casablanca-bourse.com (valeur unique sur 40 séances,
    `datasets/historiques_importes/<T>.json`) est le plus récent, vient de
    l'opérateur lui-même et est déjà à jour des splits. Sans lui, LHM passait
    avec une capitalisation servie surévaluée de 9,4 % (25,6 M d'actions
    implicites contre 23 431 240 chez l'opérateur).
    """
    out = {}
    for p in (Path(__file__).parent / "datasets" / "historiques_importes").glob("*.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        ded = (d.get("_identite_verifiee") or {}).get("nombre_d_actions_deduit") or []
        if ded and isinstance(ded[-1], (int, float)) and ded[-1] > 0:
            out[d.get("ticker") or p.stem] = float(ded[-1])
    return out


ACTIONS_OPERATEUR = _charger_actions_operateur()


def _charger_actions_operateur_au() -> dict:
    """{ticker: AAAA-MM-JJ} — dernière séance de la série d'où le nombre de
    l'opérateur est déduit (`periode_source[1]`). Une opération sur titres
    postérieure (registre SPLITS) n'y est pas encore : voir `_actions_sourcees`.
    Absent du fichier → pas d'entrée, et aucun ajustement (comportement d'avant)."""
    out = {}
    for p in (Path(__file__).parent / "datasets" / "historiques_importes").glob("*.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        per = d.get("periode_source")
        if isinstance(per, list) and len(per) == 2 and isinstance(per[1], str):
            out[d.get("ticker") or p.stem] = per[1][:10]
    return out


ACTIONS_OPERATEUR_AU = _charger_actions_operateur_au()


# ⚠️ 20/10/2026 — DÉCISION D'ABD MOUTALIB : LA CAPITALISATION SE CALCULE.
# Cours du jour × nombre officiel d'actions relevé sur la liste des émetteurs
# de la Bourse de Casablanca (`datasets/bourse_emetteurs.json`, relevé par
# `tools/releve_emetteurs_bourse.js`). La capitalisation servie par IDBourse ne
# sert plus que de COMPARAISON (`_meta.cap_servie`, `_meta.cap_ecart_servie_pct`).
# Deux raisons : la fiabilité (un nombre d'actions officiel, daté, au lieu d'une
# valeur qui retarde d'une séance), et sortir de la dépendance contractuelle
# envers IDBourse (chantier 5).
#
# Chaîne du nombre d'actions pour la capitalisation (R3 — un maillon AJOUTÉ en
# tête, aucun retiré) :
#   1. liste officielle de la Bourse, datée     → « calculee_bourse_officielle »
#   2. nombre sourcé de nos faits (opérateur, rapport) → « calculee_recoupee »,
#      « calculee_apres_refus », « calculee_faute_de_source », « servie »
#   3. capitalisation servie ÷ cours (dernier recours) → « servie »
# Un nombre officiel absent pour un titre fait passer au maillon suivant,
# jamais à zéro.
#
# ⚠️ Ce nombre sert à la CAPITALISATION et, depuis le 22/10/2026 (accord R8,
# lot B3, `_actions_pb`), au P/B : un titre n'a plus qu'un nombre d'actions
# courant. Le dénominateur du BPA (IAS 33, nombre moyen pondéré) n'y touche
# pas : cas T2S, 22 584 118 à la Bourse contre 21 785 174 sur nos pièces — l'écart est
# l'« Augmentation de Capital Dirigeant » (798 944 actions, DR p.37 et p.258),
# non datée sur pièce. Une admission à la cote inscrite dans la liste de
# l'opérateur constate que ces actions sont COTÉES : elles entrent dans la
# capitalisation (valeur de marché du titre), pas dans un BPA de période.
RELEVE_BOURSE = Path(__file__).parent / "datasets" / "bourse_emetteurs.json"
# Au-delà, le relevé est encore utilisé mais signalé (`_meta.cap_releve_perime`).
# Le contrôle du soir (verifier_seance.yml) le compare chaque jour au site : un
# relevé ancien n'est donc pas faux par défaut, il est seulement moins vérifié.
RELEVE_BOURSE_MAX_JOURS = 45


def _charger_actions_bourse(chemin: Path = RELEVE_BOURSE):
    """({ticker: nombre d'actions}, date du relevé AAAA-MM-JJ). ({}, None) sinon.

    L'appariement est celui de `tools/comparer_emetteurs.py`, restreint à
    l'ISIN et au CODE OFFICIEL (`IDB_TICKER_MAP` : notre SNA = Sonasid = SID ;
    le SNA de la Bourse est Stokvis, notre STK). Jamais par le nom.
    """
    try:
        releve = json.loads(Path(chemin).read_text(encoding="utf-8"))
        import importlib.util as _ilu
        _spec = _ilu.spec_from_file_location(
            "comparer_emetteurs", Path(__file__).parent / "tools" / "comparer_emetteurs.py")
        _ce = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_ce)
        ref = {"tickers": sorted(set(TICKERS_ALL) | set(COMPANY_NAMES)),
               "isin": dict(ISIN_MAP), "code_officiel": dict(IDB_TICKER_MAP)}
        date_releve = str(releve.get("releve_le") or "")[:10] or None
        return _ce.actions_officielles(releve, ref), date_releve
    except (OSError, ValueError, AttributeError, ImportError) as e:
        logger.warning(f"Liste officielle des émetteurs illisible ({e}) : "
                       "capitalisation sur le maillon suivant")
        return {}, None


ACTIONS_BOURSE, RELEVE_BOURSE_DATE = _charger_actions_bourse()


def _actions_bourse(ticker: str):
    """Nombre officiel d'actions de la Bourse, ajusté des splits POSTÉRIEURS au
    relevé (registre SPLITS, R11). None si le titre n'y figure pas."""
    n = ACTIONS_BOURSE.get(ticker)
    if not n:
        return None
    n = float(n)
    for sp in SPLITS.get(ticker, []):
        if RELEVE_BOURSE_DATE and sp["date"] > RELEVE_BOURSE_DATE:
            n *= sp["ratio"]
    return n


def _age_releve_bourse(ref_date=None):
    """Âge du relevé officiel en jours à `ref_date` (AAAA-MM-JJ, défaut : ce
    jour), None sans relevé daté."""
    if not RELEVE_BOURSE_DATE:
        return None
    try:
        d0 = datetime.strptime(RELEVE_BOURSE_DATE, "%Y-%m-%d").date()
        d1 = (datetime.strptime(str(ref_date)[:10], "%Y-%m-%d").date()
              if ref_date else datetime.now(timezone.utc).date())
    except ValueError:
        return None
    return (d1 - d0).days


def motifs_dividende(tickers: list, dividendes: dict, jour: str) -> int:
    """`_meta.div_motif` pour un rendement NON publié alors que le calendrier
    des dividendes de la Bourse porte un détachement dans les 15 derniers mois.
    Rend le nombre de titres annotés. Ne publie aucun rendement : le
    montant du calendrier n'est pas rapproché de celui voté par l'émetteur (R12)."""
    from datetime import date, timedelta
    try:
        borne = (date.fromisoformat(str(jour)[:10]) - timedelta(days=456)).isoformat()
    except ValueError:
        return 0
    n = 0
    for t in tickers:
        if t.get("div") is not None:
            continue
        lignes = [d for d in (dividendes.get(t.get("symbol")) or [])
                  if borne <= str(d.get("detachement") or "") <= str(jour)[:10]]
        if not lignes:
            continue
        d = max(lignes, key=lambda x: x["detachement"])
        j = d["detachement"]
        t.setdefault("_meta", {})["div_motif"] = (
            f"Dernier détachement au calendrier de la Bourse : {str(d.get('montant')).replace('.', ',')} DH "
            f"par action le {j[8:10]}/{j[5:7]}/{j[:4]}. Rendement non publié : ce montant n'a pas encore "
            "été rapproché de celui voté par l'émetteur.")
        n += 1
    return n


def _cap_detail(ticker: str, cap_source, cap_retenue, cap_servie_du_jour, ref_date=None,
                cours=None, reference=None) -> dict:
    """Champs `_meta` qui disent d'où vient le NOMBRE D'ACTIONS de la
    capitalisation, et l'écart avec la valeur servie (comparaison seulement).

    ⚠️ 19/11/2026 (audit externe Manus) : la capitalisation servie par la source
    est calculée sur la RÉFÉRENCE (clôture de la veille), la nôtre sur le cours
    du jour. Mesuré le 19/11 : servie = référence × actions à 0,0 % près (médiane
    sur 65 titres). Comparées telles quelles, l'écart publié recopiait la
    variation du jour (56 titres sur 80) et ne disait rien. Ramenée au cours du
    jour, un écart restant signale SOIT un nombre d'actions différent, SOIT une
    valeur servie PÉRIMÉE — le champ ne sait pas trancher. ⚠️ Au 19/11 (nôtre ÷
    servie − 1 : STR −21,5 %, ZLD +18,7 %, LHM −5,0 %), c'était la seconde : la
    valeur servie correspondait à un ANCIEN cours (LHM 41 005 = 1 750 × nos
    23 431 240 actions), et nos capitalisations concordent avec MASI Screener
    (STR 191, ZLD 154, LHM 38 966 au cours de référence). Sans référence (source non CDG ou périmée), la
    valeur servie ne peut pas être ramenée au même instant : l'écart n'est pas
    publié plutôt que de recopier la variation du jour."""
    if cap_source == "calculee_bourse_officielle":
        actions = "bourse_officielle"
    elif cap_source == "calculee_actions_introduction":
        actions = "introduction"
    elif cap_source in ("calculee_recoupee", "calculee_apres_refus", "calculee_faute_de_source"):
        actions = "operateur" if ticker in ACTIONS_OPERATEUR else "faits"
    elif cap_source in ("servie", "publiee_la_veille"):
        # Dernier recours : le nombre d'actions implicite est celui de la
        # capitalisation servie ÷ cours. Le titre dépend encore d'IDBourse.
        actions = "capitalisation_servie"
    else:
        actions = None
    servie = cap_servie_du_jour
    if servie and cours and reference and reference > 0:
        servie = servie * cours / reference                  # même instant que la nôtre
    elif servie and cours is not None:
        servie = None                                        # instants différents : pas d'écart
    out = {"cap_actions_source": actions,
           "cap_ecart_servie_pct": (round(100 * (cap_retenue / servie - 1), 2)
                                    if cap_retenue and servie else None)}
    if actions == "bourse_officielle":
        age = _age_releve_bourse(ref_date)
        out.update({"cap_releve_bourse": RELEVE_BOURSE_DATE,
                    "cap_releve_age_j": age,
                    "cap_releve_perime": bool(age is not None and age > RELEVE_BOURSE_MAX_JOURS)})
    return out


def _actions_introduction(ticker: str):
    """Le nombre d'actions d'après l'introduction en bourse, quand c'est LUI que
    `_actions_sourcees` retient (titre absent du relevé de l'opérateur et sans
    comptes relevés : NRJ). Exact à la date de l'opération, visé par l'AMMC, et
    ajusté des splits déclarés APRÈS elle (registre SPLITS, R11).

    ⚠️ Il cesse d'être juste à la prochaine opération sur le capital. Un split
    se déclare dans SPLITS ; une augmentation de capital n'a pas de registre :
    elle doit être portée au relevé de la Bourse (`ACTIONS_BOURSE`), qui prend
    alors le pas sur ce nombre — c'est la raison d'être du relevé."""
    if ticker in ACTIONS_OPERATEUR or isinstance(FAITS_DATA.get(ticker), dict):
        return None
    intro = INTRODUCTIONS.get(ticker) or {}
    if not intro.get("actions"):
        return None
    n = float(intro["actions"])
    for sp in SPLITS.get(ticker, []):
        if intro.get("date") and sp["date"] > intro["date"]:
            n *= sp["ratio"]
    return n


def _actions_sourcees(ticker: str):
    """Le nombre d'actions du rapport, ajusté des splits postérieurs. None sinon.

    ⚠️ Le rapport arrête ses comptes au 31/12 de l'exercice. Un split
    postérieur à cette date n'y figure pas : son nombre d'actions est celui
    d'AVANT, et il faut l'ajuster pour le comparer au cours d'aujourd'hui.
    Managem (10:1 le 27/07/2026) et Sothema (5:1 le 05/05/2026) sont tous deux
    dans ce cas pour l'exercice 2025.

    Le registre SPLITS fait foi, comme pour les chandelles — c'est le même fait
    extérieur, et il ne doit pas être redéclaré ici.
    """
    # ⚠️ L'OPÉRATEUR D'ABORD — 02/10/2026. Voir `ACTIONS_OPERATEUR`.
    if ticker in ACTIONS_OPERATEUR:
        # ⚠️ 13/11/2026 — le nombre de l'opérateur est « à jour des splits » À LA
        # DATE de sa série, pas après. BOA (attribution gratuite du 22/10/2026,
        # série arrêtée au 22/09) restait sur 220 281 881 actions quand le relevé
        # officiel ajusté en donnait 225 404 715 : `test_b3` l'a vu.
        n = ACTIONS_OPERATEUR[ticker]
        au = ACTIONS_OPERATEUR_AU.get(ticker)
        for sp in SPLITS.get(ticker, []):
            if au and sp["date"] > au:
                n *= sp["ratio"]
        return n
    e = FAITS_DATA.get(ticker)
    if not isinstance(e, dict):
        # ⚠️ 17/11/2026 — UN TITRE INTRODUIT APRÈS LE RELEVÉ DE LA BOURSE (NRJ,
        # 16/11) n'a ni nombre officiel au relevé du 20/10, ni comptes relevés :
        # sa capitalisation restait vide. Le nombre d'actions d'après
        # l'opération est au registre des introductions, avec sa pièce (note
        # d'opération visée par l'AMMC). Recoupé : 13 125 000 × 171,55 =
        # 2 252 MDH, la capitalisation qu'affiche MASI Screener.
        intro = INTRODUCTIONS.get(ticker) or {}
        return float(intro["actions"]) if intro.get("actions") else None
    faits = e.get("faits") or {}
    na = (faits.get("nombre_actions_existant")
          or faits.get("nombre_actions_au_rapport")
          or faits.get("nombre_actions_retenu_pour_le_bpa"))
    # ⚠️ 10/10/2026, accord d'Abd Moutalib : quand le dépôt n'imprime pas le
    # nombre d'actions (CAR, PPM), celui de l'opérateur est accepté — mais
    # seulement DÉCLARÉ comme tel dans l'entrée (origine + motif), jamais par
    # défaut. Garde-fou : tests/test_price_to_book.py.
    ref = faits.get("nombre_actions_referentiel") or {}
    if (not na and ref.get("origine") == "operateur"
            and ref.get("motif") == "non publié au dépôt"):
        na = ref
    if not na:
        return None
    try:
        n = float(na["valeur"])
    except (TypeError, ValueError, KeyError):
        return None
    cloture = f"{e.get('exercice', 2025)}-12-31"
    for sp in SPLITS.get(ticker, []):
        if sp["date"] > cloture:
            n *= sp["ratio"]
    return n


# Au-delà de cet écart, la capitalisation servie n'est plus celle de ce titre.
# Relevé le 16/09 sur les 21 titres dont le nombre d'actions est sourcé : le
# pire écart légitime vaut 3,2 % (Mutandis), et les autres tiennent sous 3 %.
# Dix pour cent laisse donc trois fois la marge des écarts réels, et écarte
# sans hésitation le facteur deux qui a bloqué la publication.
ECART_CAP_TOLERE = 0.10
# ⚠️ 2 % QUAND LE NOMBRE D'ACTIONS VIENT DE L'OPÉRATEUR — 02/10/2026.
# Remesuré sur 62 titres vérifiables : avec le nombre de l'opérateur, tous
# les écarts légitimes tiennent sous 0,3 % (arrondi en MDHS). Les 10 % y
# laissaient passer la capitalisation de LHM, surévaluée de 9,4 %. Les 10 %
# restent pour un nombre tiré d'un rapport annuel, qui peut dater d'avant une
# augmentation de capital (HAL : +7,7 % avant inscription de la sienne).
ECART_CAP_TOLERE_OPERATEUR = 0.02
# Un cours implicite (capitalisation servie ÷ actions) « explique » l'écart
# s'il retombe sur le cours du jour ou la clôture de la veille, à 0,3 % ou
# 0,5 % près — PLUS l'arrondi de la valeur servie en MDHS entiers (0,5/cap),
# ajouté au point d'usage. Pour la veille,
# mesuré le 07/10 : les 48 cas expliqués tombent tous dessous, les 4
# inexpliqués à plus de 2 %.
TOL_COURS_IMPLICITE_JOUR = 0.003
TOL_COURS_IMPLICITE_VEILLE = 0.005


# Les provenances où le cours est celui de la séance en cours. Partout
# ailleurs, il est recopié d'un passé plus ou moins lointain.
SOURCES_PRIX_VIVANTES = {"idbourse", "cdg", "bourse_officielle", "bmce", "medias24"}


def _arrondi_cap(mdh):
    """Capitalisation calculée, en MDHS : une décimale sous 100 MDHS, l'unité
    au-delà. Fonction pure.

    ⚠️ 22/10/2026 (audit) : arrondie à l'unité, l'erreur relative vaut
    jusqu'à 0,5 ÷ cap — 1,3 % pour DIS (27,65 MDHS publiée 28), jusqu'à 3 %
    pour REB (15,9). Au-delà de 100 MDHS, l'unité reste sous 0,5 %.
    """
    if mdh is None:
        return None
    return round(mdh, 1) if abs(mdh) < 100 else round(mdh)


def _capitalisation(ticker: str, price: float, cap_servie, src_prix=None,
                    cloture_veille=None, temoin_du_jour=False):
    """(capitalisation retenue, provenance) — en refusant l'invraisemblable.

    ⚠️ CE CONTRÔLE EXISTE À CAUSE D'UNE PUBLICATION ANNULÉE. Le 16/09 à 16h22
    Casablanca, la source a servi pour Minière Touissit une capitalisation de
    3 727 MDHS là où elle valait 7 313 un run plus tôt — exactement la moitié.
    CMT est suspendue depuis le 17/07, son cours est figé et son volume nul :
    rien, dans le titre, n'avait bougé.

    Les contrôles de publication l'ont vu, et ils ont eu raison de le voir.
    Mais comme ils sont bloquants, **la séance entière n'a pas été publiée** :
    quatre-vingts titres retenus pour la capitalisation fautive d'un seul.

    Le défaut n'était pas dans le contrôle, il était dans le moment. Une valeur
    aberrante doit être refusée À L'ENTRÉE, là où l'on peut neutraliser UN
    titre, et non à la porte de sortie, où l'on ne peut plus qu'annuler TOUT.

    L'arbitre est celui que le CLAUDE.md fixe déjà (LOI N°3, règle 2) :
    « valider via prix × nb_titres ; la cap dans data.json doit être cohérente
    avec ce calcul ». Les deux termes sont sourcés — le cours par la chaîne de
    repli, le nombre d'actions par un rapport déposé, avec sa page.

    ⚠️ Sans nombre d'actions sourcé, on ne tranche pas : on garde ce qui est
    servi et on le dit. Refuser faute de pouvoir vérifier reviendrait à
    supprimer la capitalisation des cinquante-neuf titres dont le rapport n'est
    pas encore relevé.
    """
    # ⚠️ UN PRIX PÉRIMÉ N'ARBITRE RIEN, et ce garde-fou vient d'une faute que
    # j'ai commise le 16/09 même. Le contrôle avait refusé la capitalisation de
    # Minière Touissit — 3 727 MDHS contre 7 313 calculés — et l'avait
    # remplacée. Or c'est LE CONTRÔLE qui avait tort : le bulletin de
    # l'opérateur montre que CMT avait REPRIS SA COTATION ce jour-là à 2 438,
    # après une nouvelle référence fixée à 2 217. La capitalisation servie,
    # 3 727 MDHS, valait exactement 2 216,83 × 1 681 233 actions : elle était
    # juste. C'est notre cours, figé au 16/07 à 4 350 parce que le registre
    # croyait encore le titre suspendu, qui ne l'était plus.
    #
    # Un contrôle qui s'appuie sur une valeur périmée est pire que pas de
    # contrôle : il remplace du juste par du faux, et il le fait avec autorité.
    if src_prix is not None and src_prix not in SOURCES_PRIX_VIVANTES:
        # ⚠️ 20/10/2026 — titre qui n'a pas coté ce jour (cours des chandelles,
        # dernière séance réelle). Mesuré sur le data.json du 20/10 à 21h27 :
        # 16 titres sur 16, dernier cours × nombre officiel = valeur servie à
        # 0,00 %. Le produit est donc publié… SAUF si la valeur servie le
        # contredit : c'est le cas CMT ci-dessus (reprise sur une référence
        # remise à neuf, notre cours figé), où la valeur servie est la seule
        # à savoir. Un cours ancien n'arbitre rien — ni dans un sens ni dans
        # l'autre : il ne réfute pas la valeur servie, il se range derrière.
        #
        # ⚠️ 03/11/2026 — MAIS LA VALEUR SERVIE N'A LE DERNIER MOT QUE SI LA
        # REPRISE SUR RÉFÉRENCE REMISE À NEUF EST INSCRITE AU REGISTRE (R11).
        # Le matin du 03/11, LHM n'avait pas encore coté : cours des
        # chandelles 1 560 (bulletin CDG du 02/11 concordant). IDBourse servait
        # une capitalisation de 41 005 = 1 750 × le nombre officiel, c'est-à-dire
        # SON cours périmé. Le moteur l'a préférée et le contrôle bloquant l'a
        # refusée. Un garde-fou ne devine pas un fait juridique : il le lit.
        n_off = _actions_bourse(ticker)
        etiquette = "calculee_bourse_officielle"
        # 18/11/2026 : un titre introduit après le relevé (NRJ) se calcule sur
        # le nombre de l'introduction quand rien du jour ne le contredit.
        if not n_off and not temoin_du_jour and _actions_introduction(ticker):
            n_off, etiquette = _actions_introduction(ticker), "calculee_actions_introduction"
        if n_off and price and price > 0:
            calculee = _arrondi_cap(price * n_off / 1e6)
            if not cap_servie or (calculee and abs(cap_servie / calculee - 1)
                                  <= TOL_COURS_IMPLICITE_JOUR + 0.5 / cap_servie):
                return calculee, etiquette
            if calculee and not _reprise_sur_reference_inscrite(ticker):
                return calculee, etiquette
        return cap_servie, ("servie" if cap_servie else "absente")

    # ⚠️ 20/10/2026 — MAILLON 1 : LE NOMBRE OFFICIEL DE LA BOURSE (voir
    # `ACTIONS_BOURSE`). La valeur servie n'arbitre plus rien : elle est
    # gardée en comparaison, et un écart qu'aucun cours (jour ou veille)
    # n'explique est seulement journalisé — c'est le signe d'une opération sur
    # titres que le relevé ne connaît pas encore, et le contrôle du soir la
    # verra sur le site de la Bourse.
    n_off = _actions_bourse(ticker)
    if n_off and price and price > 0:
        calculee = _arrondi_cap(price * n_off / 1e6)
        if cap_servie and temoin_du_jour and calculee:
            implicite = cap_servie * 1e6 / n_off
            arrondi = 0.5 / cap_servie
            if not (abs(implicite / price - 1) <= TOL_COURS_IMPLICITE_JOUR + arrondi
                    or (cloture_veille and abs(implicite / cloture_veille - 1)
                        <= TOL_COURS_IMPLICITE_VEILLE + arrondi)):
                logger.warning(
                    f"{ticker} : capitalisation servie {cap_servie} MDHS, calculée "
                    f"{calculee} sur " + f"{n_off:,.0f}".replace(",", " ") + " actions officielles "
                    f"(relevé du {RELEVE_BOURSE_DATE}) — écart {calculee / cap_servie - 1:+.1%} "
                    "inexpliqué par le cours")
        return calculee, "calculee_bourse_officielle"

    n = _actions_sourcees(ticker)
    if not n or not price or price <= 0:
        return cap_servie, ("servie" if cap_servie else "absente")

    calculee = _arrondi_cap(price * n / 1e6)         # data.json exprime en MDHS
    if not cap_servie:
        return calculee, "calculee_faute_de_source"
    # ⚠️ 18/11/2026 — UNE CAPITALISATION REPRISE DE LA VEILLE NE CONTREDIT PAS LE
    # NOMBRE D'ACTIONS D'UNE INTRODUCTION. Sans valeur servie du jour,
    # `cap_servie` est celle du data.json précédent ; gardée « sous le seuil »,
    # elle se reconduisait elle-même : NRJ restait à 2 366 MDHS quand 190 DH ×
    # 13 125 000 actions en font 2 494 — le chiffre de la Bourse (recoupé le 18/11
    # avec MASI Screener). La règle HAL (garder la valeur servie quand le nombre
    # sourcé peut être périmé) ne s'applique pas à un nombre daté de l'opération.
    if not temoin_du_jour and _actions_introduction(ticker):
        return calculee, "calculee_actions_introduction"

    # ⚠️ 07/10/2026 — DEUX CHIFFRES DU MÊME INSTANT, À CONDITION DE SAVOIR
    # POURQUOI ILS DIFFÈRENT. La capitalisation servie retarde d'une séance :
    # mesuré le 07/10, sur 61 titres à actions sourcées, 48 valaient
    # exactement le cours de la VEILLE × actions (à 0,5 %), 9 celui du jour,
    # et 4 rien du tout (LHM, STR, INV, IBM). On publiait un cours du jour à
    # côté d'une capitalisation d'hier (TQA : 1 680 DH et 37 506 MDHS, soit
    # 1 590 DH), et le contrôle de publication comparait deux instants : les
    # runs de 10h55 et 11h55 du 07/10 n'ont rien publié. Et 24 des 28 refus
    # quotidiens n'étaient que ce retard : une alarme toujours allumée.
    #
    # Le critère n'est donc plus un seuil mais une EXPLICATION. Si la valeur
    # servie est le cours du jour ou de la veille × actions sourcées, elle
    # confirme le nombre d'actions à 0,5 % près, et l'on publie le cours du
    # jour × actions — deux termes du même instant. Sinon l'écart est
    # inexpliqué, et c'est précisément le cas d'un nombre d'actions périmé
    # (HAL avant inscription de son augmentation de capital : +7,7 %) : la
    # valeur servie, celle du marché, reste la plus sûre sous le seuil.
    #
    # ⚠️ Le témoin doit être la source DU JOUR. Reprise du data.json de la
    # veille, la valeur servie vaut souvent déjà cours × actions : la
    # « recouper » serait se recouper soi-même (relecteur-pipeline, 07/10).
    # La valeur servie est un ENTIER de MDHS : son arrondi pèse 0,5 / cap en
    # relatif — 2,3 % pour IBM (22 MDHS). Sans cette part, une petite
    # capitalisation exacte ne pouvait jamais être « expliquée » (relecteur-
    # pipeline, 07/10). Le test qui refait ce recoupement compte la même.
    implicite = cap_servie * 1e6 / n
    arrondi = 0.5 / cap_servie
    explique = temoin_du_jour and (
        abs(implicite / price - 1) <= TOL_COURS_IMPLICITE_JOUR + arrondi
        or (cloture_veille and abs(implicite / cloture_veille - 1)
            <= TOL_COURS_IMPLICITE_VEILLE + arrondi))
    if explique:
        return calculee, "calculee_recoupee"

    ecart = abs(calculee / cap_servie - 1)
    if ecart <= (ECART_CAP_TOLERE_OPERATEUR if ticker in ACTIONS_OPERATEUR else ECART_CAP_TOLERE):
        if temoin_du_jour:
            logger.warning(
                f"{ticker} : capitalisation servie {cap_servie} MDHS gardée, écart "
                f"inexpliqué — cours implicite {implicite:.2f} pour {price} ce jour"
                + (f" et {cloture_veille} la veille" if cloture_veille else "")
                + " : nombre d'actions sourcé à vérifier")
        return cap_servie, "servie"

    logger.warning(
        f"{ticker} : capitalisation servie {cap_servie} MDHS refusée — "
        f"prix {price} × {n:,.0f} actions sourcées = {calculee} MDHS "
        f"(écart {ecart:.0%}, inexpliqué par le cours du jour ou de la veille)".replace(",", " "))
    return calculee, "calculee_apres_refus"


def _suspendu_maintenant(ticker: str):
    """La suspension se juge à la DATE DE L'ANALYSE, jamais à celle du cours.

    ⚠️ DÉFAUT CIRCULAIRE, trouvé par l'audit externe le 10/09/2026.

    Le code demandait `est_suspendu(ticker, prix_asof)` — « ce titre était-il
    suspendu le jour de son dernier cours ? ». Sur un titre suspendu, cette
    question ne peut structurellement recevoir qu'une réponse : NON. Le dernier
    cours est par définition ANTÉRIEUR à la suspension, puisque c'est elle qui
    l'a arrêté.

    Le piège est resté invisible tant que la source rediffusait un cours daté
    du jour : `prix_asof` valait alors la date courante et le test répondait
    juste, par accident. En purgeant les 28 chandelles fantômes de CMT, le prix
    est retombé sur la dernière séance réelle — le 16 juillet — et le test s'est
    mis à répondre « non suspendue » sur un titre suspendu depuis le 17.
    **Nettoyer les données de la suspension a masqué la suspension.**

    Le fichier candidat livré à l'auditeur portait donc « ACHETER ★★ » sur CMT,
    avec `suspendu: false` et une confiance de 4/5.

    La bonne question est « ce titre est-il suspendu AUJOURD'HUI ? », parce que
    c'est aujourd'hui que le bulletin est lu et qu'un ordre serait passé.

    ⚠️ DATE INJECTABLE, ajoutée le 10/09/2026 à la demande de l'auditeur.
    « Aujourd'hui » répond au besoin du terminal courant, mais rend
    irreproductible le rejeu d'une analyse passée : relancer le moteur sur les
    données du 20 juillet donnerait le statut d'aujourd'hui, pas celui du
    20 juillet. `BVC_DATE_ANALYSE=AAAA-MM-JJ` fixe la date de décision.

    Ce n'est PAS la date du cours — la confusion entre les deux est justement
    le défaut qu'on vient de corriger. C'est la date à laquelle l'analyse est
    réputée rendue, et donc celle où un ordre serait passé.
    """
    return est_suspendu(ticker, date_analyse())


def reference_suspendu(price, prix_asof, bougies: list) -> dict:
    """Référence de prix d'un titre SUSPENDU. Fonction pure.

    `bougies` : la série du titre, en dictionnaires `{d, c, v}`. Rend
    `{price, prix_asof, prix_diffuse, source}` — `source` vaut None quand la
    référence n'est pas changée.

    · Une dernière bougie PORTANT UN VOLUME existe : elle est la référence,
      avec sa date (règle du 10/09/2026, cas CMT).
    · ⚠️ AUCUNE n'en porte (14/10/2026, cas DLM) : la dernière cotation réelle
      précède nos séries — l'export de l'opérateur du 04/10/2023 au 02/10/2026
      ne compte aucun titre échangé. La source rediffuse 40 DH estampillés du
      jour, et la date était recopiée : DLM se comptait parmi les titres
      « cotés à la séance » (67 contre 66 valeurs traitées par la synthèse, le
      13/10). Le cours est gardé comme cours DIFFUSÉ ; sa date devient
      inconnue — `null`, comme le prévoit le bloc `_meta`.
    """
    reelles = [b for b in (bougies or []) if (b.get("v") or 0) > 0]
    if reelles:
        der = reelles[-1]
        c, d = der.get("c"), str(der.get("d") or "")[:10]
        if c and d and (price != c or prix_asof != d):
            return {"price": c, "prix_asof": d, "prix_diffuse": price,
                    "source": "derniere_cotation_avant_suspension"}
        return {"price": price, "prix_asof": prix_asof, "prix_diffuse": None, "source": None}
    if prix_asof:
        return {"price": price, "prix_asof": None, "prix_diffuse": price, "source": None}
    return {"price": price, "prix_asof": prix_asof, "prix_diffuse": None, "source": None}


def date_analyse() -> str:
    """La date à laquelle l'analyse est réputée rendue. Aujourd'hui par défaut.

    Surchargée par `BVC_DATE_ANALYSE` pour rejouer une analyse passée.

    ⚠️ DEUX MODES, sur remarque de l'audit externe du 10/09/2026. Une date
    invalide ne peut pas avoir la même conséquence dans les deux cas :

      · BULLETIN QUOTIDIEN — le retour à aujourd'hui est acceptable, avec un
        avertissement : un rejeu raté ne doit pas empêcher la publication du
        jour.
      · REJEU OU LIVRAISON D'AUDIT — une date explicitement demandée mais
        invalide doit ARRÊTER l'opération. Sinon le dossier annonce une date
        pendant que le moteur en utilise une autre : c'est exactement le genre
        d'écart entre le dit et le fait qui a fait refuser deux livraisons.

    `BVC_MODE_AUDIT=1` bascule en mode strict, et y exige une date déclarée.

    ⚠️ Ce n'est PAS la date du cours. La confusion entre les deux était le
    défaut circulaire qui laissait CMT porter « ACHETER » alors qu'elle est
    suspendue.
    """
    v = os.environ.get("BVC_DATE_ANALYSE", "").strip()
    strict = os.environ.get("BVC_MODE_AUDIT", "").strip() in ("1", "true", "oui")
    if v:
        try:
            datetime.strptime(v, "%Y-%m-%d")
            return v
        except ValueError:
            if strict:
                raise SystemExit(
                    f"BVC_DATE_ANALYSE={v!r} est mal formée et le mode audit est "
                    f"actif : l'opération s'arrête. Une livraison ne peut pas "
                    f"annoncer une date de décision que le moteur n'utilise pas. "
                    f"Format attendu : AAAA-MM-JJ.")
            logger.warning(f"BVC_DATE_ANALYSE={v!r} mal formée — ignorée, "
                           f"la date du jour est retenue")
    elif strict:
        raise SystemExit(
            "BVC_MODE_AUDIT=1 sans BVC_DATE_ANALYSE : en rejeu, la date de "
            "décision doit être déclarée, jamais déduite de l'horloge.")
    return datetime.now().strftime("%Y-%m-%d")


def _per(price, bpa):
    """Cours ÷ BPA, arrondi au dixième. None si l'un manque — jamais 0.

    ⚠️ UNE SOCIÉTÉ EN PERTE N'A PAS DE PER — 30/09/2026. Un BPA négatif donnait
    un PER négatif, qui se lirait comme « moins cher que zéro ». Relevé sur
    SNEP : perte de 185 MDH en 2025, et un BPA saisi de +117,5 qui affichait
    un PER de 2,6 — le titre le « moins cher » de la cote.
    """
    return round(price / bpa, 1) if (bpa and bpa > 0 and price and price > 0) else None


def volume_indice_coherent(masi: dict, tickers: list) -> dict | None:
    """Le volume global publié, recoupé avec la somme des fiches. Pure.

    ⚠️ 06/10/2026 : le bandeau global annonçait 346 377 516,02 DH quand la
    somme des 68 fiches de la séance — et le bulletin CDG — donnaient
    349 551 480,02. Les deux viennent de CDG, mais pas du même relevé :
    INDICE-SYNTHESE retardait sur MARKET-RESUME, puis s'est aligné. Ce n'était
    ni des blocs ni des annulations.

    Règle : on ne compare que les fiches DE LA SÉANCE de l'indice, et
    seulement si toutes celles qui ont échangé portent leur montant réel
    (`echange_dh`) — sans cela la somme serait incomplète. Si la somme
    dépasse le volume de l'indice de plus de 0,05 % (et de moins de 5 %),
    l'indice est en retard :
    on publie la somme, et l'on garde la valeur de l'indice à côté. Si la
    somme est INFÉRIEURE, on ne remplace rien (des fiches peuvent manquer) et
    l'écart est seulement signalé.
    """
    seance = str(masi.get("asof") or "")[:10]
    vol = masi.get("volume_mad")
    if not seance or vol is None:
        return None
    lignes = [t for t in tickers or []
              if str((t.get("_meta") or {}).get("prix_asof") or "") == seance
              and (t.get("vol") or 0) > 0]
    if not lignes or any(not t.get("echange_dh") for t in lignes):
        return {"volume_source": "indice_cdg", "volume_titres_couverture": "incomplete"}
    # ⚠️ 17/11/2026 : les titres cotés hors de notre registre (introduction en
    # bourse) sont dans la synthèse, pas dans nos fiches ; on les ajoute à la
    # somme, chiffrés et nommés (`hors_registre`), pour comparer ce qui se compare.
    hors = float(masi.get("volume_hors_registre_dh") or 0)
    somme = round(sum(float(t["echange_dh"]) for t in lignes) + hors, 2)
    ecart = somme - float(vol)
    if abs(ecart) <= max(10.0, abs(float(vol)) * 0.0005):
        return {"volume_source": "indice_cdg", "volume_titres_dh": somme}
    if ecart > 0 and ecart <= abs(float(vol)) * 0.05:
        return {"volume_mad": somme, "volume_mad_indice_cdg": vol,
                "volume_source": "somme_des_titres (indice CDG en retard)",
                "volume_titres_dh": somme}
    # Somme inférieure (fiches manquantes ?) ou supérieure de plus de 5 %
    # (fiche comptée deux fois ?) : on signale, on ne remplace pas.
    return {"volume_source": "indice_cdg (écart avec la somme des titres : non remplacé)",
            "volume_titres_dh": somme}


def titres_en_quarantaine(environ=None) -> dict:
    """Titres mis en quarantaine pour ce passage, lus dans `BVC_QUARANTAINE`
    (objet JSON {symbole: {motif, tests, seance}}) posé par
    `pipeline/quarantaine_titres.py`. Vide hors quarantaine ; une valeur
    illisible est refusée, jamais devinée."""
    brut = (os.environ if environ is None else environ).get("BVC_QUARANTAINE", "").strip()
    if not brut:
        return {}
    v = json.loads(brut)
    if not isinstance(v, dict) or not all(isinstance(k, str) and isinstance(x, dict)
                                          for k, x in v.items()):
        raise ValueError(f"BVC_QUARANTAINE illisible : {brut[:200]}")
    return v


def _meta_ticker(ticker, src_prix, prix_asof, df_candles,
                 isin_suspect=False, ratios_calcules=False,
                 chg=None, vol=None, prix_diffuse=None, cap_source=None,
                 cap_servie=None, cliquet_volume=False,
                 seances_depuis_reprise=None, cap_detail=None, motif_vol=None,
                 dividende_sur_piece=False, seuils_conserves_du=None,
                 seuils_motif=None) -> dict:
    """Provenance du prix et score de confiance 0–5.

    Le score suit la spécification du CLAUDE.md, un point par garantie :
      1. prix de la dernière séance cotée (ni périmé, ni statique)
      2. dernier exercice relevé dans un document officiel (25/12/2026)
      3. RSI calculable — au moins 15 séances échangées
      4. dernier semestre relevé dans un document officiel (25/12/2026)
      5. liquidité — ≥ 100 000 DH échangés par séance (depuis le 06/10/2026)

    ⚠️ 25/12/2026 — les points 2 et 4 lisaient notre note fondamentale interne
    et la source du BPA : 12 sociétés aux comptes relevés étaient plafonnées à
    1/5. Voir `pipeline/comptes_releves.py`. RUPTURE DE SÉRIE de la confiance,
    comme les 06/10 et 10/10.

    Un score ≤ 1 signifie que la note repose sur des données de repli : le
    frontend grise alors le signal plutôt que d'afficher un ACHETER trompeur.

    ⚠️ `ratios_calcules` dit si `pe` et `div` sont CALCULÉS sur un bénéfice réel
    (bpa.json) ou lus dans FOND_DATA, la table figée du moteur. Jusqu'au
    01/09/2026, `source_fond` annonçait « fondamentaux_json » dès qu'un SCORE
    fondamental existait — ce qui est une autre question. Vingt titres étaient
    ainsi présentés comme ayant des fondamentaux réels alors que leur PER venait
    d'une table codée en dur. Le bloc de provenance mentait, et c'est
    exactement ce qu'il existe pour empêcher.

    ⚠️ `pb_fige` est vrai pour TOUS les titres aujourd'hui : le price-to-book
    publié vient sans exception de FOND_DATA. Le dire explicitement plutôt que
    de le taire — c'est un chantier ouvert, pas un détail.

    ⚠️ `isin_suspect` plafonne la confiance à 1. Quand la moyenne mobile
    s'écarte du prix d'un facteur 3, on soupçonne un ISIN croisé — le cours
    d'une société mariée à l'historique d'une autre. Sans ce plafond, un tel
    titre gardait 5 sur 5 : ses chandelles sont nombreuses (celles de la
    mauvaise société), ses fondamentaux présents, son corpus fourni. Le
    terminal affichait donc un ACHETER en couleur pleine sur une donnée dont
    le moteur venait lui-même de journaliser l'incohérence.

    Relevé par `relecteur-pipeline` le 31/08 : la fonction de détection
    renvoyait bien le drapeau, mais l'appelant le jetait. Le garde-fou
    existait sans être branché.
    """
    # Une source sans date propre est périmée par construction : elle recopie
    # un run antérieur et se reconduirait indéfiniment sans jamais le signaler.
    stale = (src_prix in ("static", "financial", "data_json_precedent", "")
             or not prix_asof
             or bool(IDB_ASOF and prix_asof < IDB_ASOF)
             # ⚠️ R9 enfin appliquée à `stale`, le 01/09/2026. La règle était
             # documentée depuis l'origine mais n'alimentait que des messages de
             # journal : un titre qui n'avait pas coté ressortait quand même
             # avec la date du jour et `stale: false`. Le bulletin officiel l'a
             # prouvé sur deux valeurs du MASI 1.
             or _est_rediffusion(chg, vol, df_candles, prix_asof))

    n_bougies = n_echangees = 0
    if df_candles is not None:
        try:
            n_bougies = len(df_candles)
            # ⚠️ « RSI calculable » compte les SÉANCES ÉCHANGÉES (30/09/2026),
            # comme le RSI lui-même : DAR a 70 bougies mais 8 échanges.
            n_echangees = len(clotures_echangees(
                df_candles["c"],
                df_candles["v"] if "v" in df_candles else None,
                df_candles["h"] if "h" in df_candles else None,
                df_candles["l"] if "l" in df_candles else None,
                df_candles["o"] if "o" in df_candles else None))
        except (TypeError, KeyError):
            n_bougies = n_echangees = 0

    # ⚠️ LES DEUX POINTS DU CORPUS SONT REMPLACÉS — 06/10/2026.
    #
    # « plus de 10 mentions » et « win renseigné » lisaient un corpus WhatsApp
    # arrêté au 02/07/2026 et gelé dans la note depuis le 29/09 (R8) : deux
    # points figés, sans rapport avec la qualité des données du jour. 32
    # titres sur 80 plafonnaient à 2/5 (orange) sans pouvoir en sortir.
    # Ils sont devenus « comptes déposés » et « liquidité », mesurés chaque jour.
    # ⚠️ LE DÉTAIL EST PUBLIÉ (`_meta.garanties`, 14/10/2026) : derrière un
    # « 5/5 », le lecteur doit pouvoir voir quelles garanties sont remplies.
    # Même calcul qu'avant, nommé critère par critère.
    _releves = comptes_releves(ticker, date_analyse())
    _garanties = [
        ("Cours de la dernière séance cotée", not stale),
        ("Dernier exercice relevé dans un document officiel", _releves["annuel"]),
        ("Au moins 15 séances échangées (historique suffisant)", n_echangees >= 15),
        ("Dernier semestre relevé dans un document officiel", _releves["semestriel"]),
        ("Au moins 100 000 DH échangés par séance (médiane 20 séances)",
         (_echange_median_dh(df_candles) or 0) >= SEUIL_LIQUIDITE_DH),
    ]
    confiance = sum(1 for _, ok in _garanties if ok)
    if isin_suspect:
        confiance = min(confiance, 1)
    if sans_comptes(ticker):
        confiance = min(confiance, 1)
    # ⚠️ Plafond de liquidité, ajouté le 01/09/2026.
    #
    # Un signal sur un titre que personne ne peut acheter ni vendre n'est pas
    # actionnable — il suggère une décision que le marché n'autorise pas. Or la
    # confiance ne comptait que la fraîcheur, les fondamentaux, l'historique et
    # le corpus : une valeur échangeant dix-huit titres par AN obtenait la même
    # note qu'Attijariwafa.
    #
    # Constaté sur trois cas documentés par la presse : Dari Couspate (4 560
    # titres sur l'année 2025), Maghreb Oxygène (28 650, soit une centaine par
    # séance), Afriquia Gaz (zéro échange trois jours de suite). Les trois
    # affichaient 3/5 et portaient un signal.
    #
    # La médiane sur vingt séances, et non la moyenne : une seule séance animée
    # sur un titre mort suffirait à masquer le problème.
    vol_median = _volume_median(df_candles)
    echange_dh = _echange_median_dh(df_candles)

    # ⚠️ LE SEUIL EST EN DIRHAMS DEPUIS LE 24/09/2026, ET C'EST TOUT L'OBJET.
    #
    # Il comptait des TITRES : dix titres de CMT valent 35 670 DH, dix titres
    # d'Addoha en valent 370, et le même seuil les traitait pareil. Il ne
    # frappait que 7 titres quand 27 échangeaient moins de 100 000 DH par
    # séance — dont SRM, un MASI 1, à 6 224 DH et pourtant 5/5 de confiance.
    #
    # 100 000 DH n'est pas un chiffre rond choisi pour sa forme : c'est le
    # seuil qu'emploie une étude externe de la liquidité de la cote, et il
    # sépare les titres sur lesquels un ordre de taille normale passe de ceux
    # où il déplace le cours à lui seul.
    #
    # ⚠️ Le plafond à 2 est conservé, pas durci : un titre peu liquide n'a pas
    # une donnée fausse, il a un signal inactionnable. La nuance est celle
    # entre « je ne sais pas » et « vous ne pourrez pas ».
    if echange_dh is not None and echange_dh < SEUIL_LIQUIDITE_DH:
        confiance = min(confiance, 2)
    elif echange_dh is None and (vol_median is None or vol_median < 10):
        # Montant non calculable : le volume tranche ; aucun échange mesuré
        # (titre coté depuis quelques jours) vaut « peu liquide » (25/12/2026).
        confiance = min(confiance, 2)

    # ⚠️ Suspension de cotation — ajouté le 09/09/2026 après CMT.
    #
    # Le plafond de liquidité ci-dessus s'en approchait mais ne pouvait pas
    # conclure : il mesure un volume, or un titre suspendu et un titre
    # simplement délaissé produisent le même volume nul. La suspension est un
    # fait publié par le régulateur, elle ne se déduit pas de la série.
    #
    # `confidence: 0` parce que la première garantie — « prix de la dernière
    # séance cotée » — est justement ce qui manque : le cours diffusé est celui
    # d'avant la suspension, reconduit indéfiniment. Le titre bascule donc en
    # « Données insuffisantes » à l'écran, ce qui est exact : il n'y a plus de
    # donnée de marché, et il n'y en aura pas avant la reprise.
    suspension = _suspendu_maintenant(ticker)
    if suspension:
        confiance = 0

    return {
        "suspendu":       bool(suspension),
        # Société qui cote sans publier de comptes (registre SANS_COMPTES).
        "comptes_absents": sans_comptes(ticker),
        # Statut juridique écrit en clair (DIS « Liquidée », DLM « Liquidation
        # judiciaire ») — décision d'Abd Moutalib du 20/10/2026.
        "statut_juridique": (sans_comptes(ticker) or {}).get("statut_juridique"),
        # Changement de méthode comptable ÉTABLI SUR PIÈCE (registre
        # RUPTURES_METHODE, 27/10/2026) : date d'effet, nature, ce qui n'est
        # plus comparable, source. Avertissement seul : aucun effet sur la note.
        "rupture_methode": rupture_methode(ticker),
        # Offre publique ÉTABLIE SUR PIÈCE (registre OFFRES_PUBLIQUES,
        # 29/10/2026) : prix, période, initiateurs, visa AMMC et avis de la
        # Bourse, phase à la date de l'analyse. Information seule : ni la
        # note ni le signal ne la lisent.
        "offre_publique": offre_publique(ticker, date_analyse()),
        # Le cours que la source continue de diffuser, conservé pour que
        # l'écart avec la dernière cotation réelle reste vérifiable.
        "prix_diffuse_source": prix_diffuse,
        "suspendu_depuis": suspension["depuis"] if suspension else None,
        "suspendu_motif":  suspension["motif"] if suspension else None,
        "source_prix":  src_prix or "inconnu",
        # Décrit d'où viennent les RATIOS AFFICHÉS, pas l'existence d'un score.
        #
        # ⚠️ 22/10/2026 (audit) : « table_figee » était écrit pour SAF, ENK,
        # STK, IBM, DLM et DIS alors que RIEN n'y vient plus de la table —
        # depuis le 02/10, sans BPA lu dans les comptes, PER et rendement sont
        # absents, jamais lus dans FOND_DATA. Trois libellés exacts :
        #   · bpa_calcule         — PER et rendement calculés sur bpa.json ;
        #   · dividende_sur_piece — pas de BPA, seul le rendement est publié,
        #                           sur un dividende relevé sur pièce (SAF, STK) ;
        #   · aucun_ratio         — ni PER ni rendement publiés.
        "source_fond":  ("bpa_calcule" if ratios_calcules
                         else "dividende_sur_piece" if dividende_sur_piece
                         else "aucun_ratio"),
        # Pourquoi `vol` vaut 0 quand il ne s'agit pas d'une séance échangée
        # (R9, 22/10/2026) ; None quand le volume est celui de la séance.
        "motif_vol":    motif_vol,
        # `pb_fige` disparaît : il annonçait une constante là où le champ est
        # désormais soit calculé depuis un dépôt AMMC, soit absent.
        "pb_source":    ("faits_ammc" if _pb_sourcé(ticker, 1.0) is not None
                         else "non_disponible"),
        # Date des fonds propres du P/B (22/10/2026, lot B4) : les plus récents
        # relevés sur pièce, 30/06/2026 ou 31/12/2025. Et la réserve (B3).
        "pb_fonds_propres_au": (_pb_detail(ticker, 1.0) or {}).get("fonds_propres_au"),
        "pb_reserve":   (_pb_detail(ticker, 1.0) or {}).get("reserve"),
        # Pourquoi il n'y a pas de P/B alors qu'un bilan est relevé (24/12/2026).
        "pb_motif":     _motif_pb_absent(ticker),
        # Actions autodétenues déduites du dénominateur du P/B (27/10/2026,
        # IAS 32, accord R8 pour ATW) : {nombre, au, page, source, nature,
        # accord}. None = aucun fait cité (« non trouvé », jamais zéro). La
        # capitalisation et le BPA ne sont PAS touchés.
        "pb_actions_autodetenues": _trace_autodetenues_pb(ticker),
        # D'où vient la capitalisation publiée. Depuis le 20/10/2026, d'abord
        # « calculee_bourse_officielle » — cours du jour × nombre d'actions de
        # la liste officielle des émetteurs. Sinon : « servie » par la source
        # (actions non sourcées, cours périmé, ou écart inexpliqué sous le
        # seuil), « calculee_recoupee » — prix du jour × actions sourcées, la
        # valeur servie s'expliquant par le cours du jour ou de la veille —,
        # « calculee_apres_refus » quand elle contredisait prix × actions
        # au-delà du seuil sans explication, « calculee_faute_de_source » quand la
        # source n'en donnait aucune. Sans cette ligne, un refus serait
        # silencieux — et un chiffre remplacé sans le dire est exactement ce
        # qu'on reproche à la table figée.
        "cap_source":   cap_source,
        # ⚠️ 07/10/2026 : le TÉMOIN brut, tel que la source l'a servi. Quand
        # la capitalisation publiée est prix × actions, elle ne peut plus
        # recouper le nombre d'actions — c'est ce champ qui le peut encore.
        "cap_servie":   cap_servie,
        # ⚠️ 20/10/2026 : d'où vient le NOMBRE D'ACTIONS (bourse_officielle,
        # operateur, faits, ou capitalisation_servie en dernier recours), date
        # et âge du relevé officiel, écart en % avec la valeur servie.
        **(cap_detail or {}),
        # ⚠️ 10/10/2026 : vrai quand la source a servi un relevé plus ancien
        # de la même séance et que la ligne publiée a été conservée.
        "cliquet_volume": bool(cliquet_volume),
        # 28/12/2026 : limites de cotation reprises d'un relevé antérieur de la
        # même séance (son heure), ou raison de leur absence. Voir `_conserver_limites`.
        "seuils_conserves_du": seuils_conserves_du,
        "seuils_motif": seuils_motif,
        "vol_median20": vol_median,
        # ⚠️ La grandeur sur laquelle le plafond de liquidité s'appuie. Publiée
        # parce qu'un seuil qu'on ne peut pas vérifier ne se discute pas.
        "echange_median_dh": (None if echange_dh is None
                              else round(echange_dh)),
        "prix_asof":    prix_asof or None,
        # ⚠️ POURQUOI LE SIGNAL EST SUSPENDU — publié le 24/09/2026.
        #
        # Un titre qui vient de reprendre sa cotation sortait à « Données
        # insuffisantes », et c'est un CONTRESENS : ses données ne manquent
        # pas. CMT porte 687 bougies, des fondamentaux réels, 3 470 mentions
        # et un cours du jour. Ce sont ses indicateurs TECHNIQUES qui sont
        # sans objet — ils décrivent encore le régime de prix d'avant la
        # suspension.
        #
        # Le frontend tient déjà ce raisonnement pour les titres SUSPENDUS :
        # « les données ne manquent pas, le titre ne cote plus ». Il lui
        # manquait le fait pour le tenir ici aussi.
        #
        # ⚠️ Rien n'est réhabilité. La confiance reste plafonnée et le signal
        # suspendu : on corrige ce qui est DIT, pas ce qui est calculé. Le
        # calcul vient d'un incident réel du 16/09, où le moteur a publié
        # ACHETER ★★ à 5 sur 5 sur un cours qui paraissait survendu face à des
        # moyennes deux fois trop hautes.
        "reprise_recente": seances_depuis_reprise is not None,
        "seances_depuis_reprise": seances_depuis_reprise,
        # ⚠️ LA FRAÎCHEUR DU BLOC QUI PÈSE LE PLUS — ajouté le 24/09/2026.
        #
        # `prix_asof` datait le cours depuis le 10/08 ; rien ne datait les
        # FONDAMENTAUX, qui pèsent pourtant 47 à 52 % de la note. Le terminal
        # affichait donc un horodatage du jour sur un score dont la moitié vient
        # de chiffres de mai et juin — la plus récente de ces dates a 92 jours.
        #
        # Deux champs plutôt qu'un : la date répond à « de quand », l'âge répond
        # à « est-ce vieux », et c'est la seconde question qu'un lecteur se pose
        # sans savoir la calculer de tête.
        "fond_asof":      _FOND_ASOF.get(ticker),
        "fond_age_jours": _age_jours(_FOND_ASOF.get(ticker)),
        "stale":        stale,
        "confidence":   confiance,
        "garanties":    [{"critere": c, "ok": bool(o)} for c, o in _garanties],
        "n_candles":    n_bougies,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }


def _masi20_precedent(chemin=None):
    """Le MASI 20 du data.json publié, s'il est daté d'une vraie séance. Ou None."""
    try:
        p = Path(chemin) if chemin else Path(__file__).parent / "data.json"
        m = json.loads(p.read_text(encoding="utf-8")).get("masi20") or {}
    except (OSError, ValueError, AttributeError):
        return None
    asof = m.get("asof")
    return m if asof and not _jour_sans_seance(asof) else None


def _ytd_masi20(etat, seance):
    """`ytd_pct` du MASI 20, vide avec son motif si la base annuelle de la
    source n'est pas sa clôture de fin décembre (même contrôle que le MASI)."""
    from pipeline.marche_history import enregistrer_masi20, ytd_controle
    if not seance:
        return {"ytd_pct": None}
    if ECRITURE_AUTORISEE:
        enregistrer_masi20(etat.get("cours"), seance)
    return ytd_controle(etat, seance, "MASI20")


def fetch_masi20():
    """Le MASI 20 — les vingt valeurs les plus liquides parmi les quarante plus
    grandes capitalisations flottantes (fiche signalétique de la Bourse). Ou None.

    ⚠️ POURQUOI UN SECOND INDICE CHANGE LA LECTURE.
    Le MASI est pondéré par les capitalisations : quelques poids lourds
    suffisent à le porter. Le MASI 20 ne contient QUE ces poids lourds.
    Comparer les deux, c'est séparer ce que fait le haut de la cote de ce que
    fait le marché.

    Relevé au 25/09/2026, et l'écart est considérable :

        MASI      −5,19 % depuis le 1er janvier
        MASI 20  −12,89 % depuis le 1er janvier      ← 7,7 points d'écart

    Les vingt premières valeurs font nettement moins bien que la cote entière
    sur l'année. Aucune cause n'est avancée ici — c'est un constat.

    ⚠️ Le code du fournisseur est `MSI20`, pas `MASI20` : voir
    `_ligne_indice_cdg()`, où le piège est documenté.

    ⚠️ Son échec n'empêche rien. Le MASI 20 est un complément de lecture ;
    l'indice de référence reste le MASI, et le bulletin s'en passe.
    """
    try:
        ligne = _ligne_indice_cdg("MSI20")
        if not ligne:
            o = _indice_officiel("MSI20")
            if not o:
                return None
            y = o.get("ytd_exact")
            base = None if y is None else o["value"] / (1 + y / 100)
            return {"value": o["value"], "change_pct": o["chg"],
                    **_ytd_masi20({"cours": o["value"], "ytd_pct": o["ytd_pct"],
                                   "cloture_annee_precedente": base}, o["asof"]),
                    "asof": o["asof"], "libelle": "MASI 20"}
        from pipeline.marche_history import extraire
        e = extraire(ligne)
        brut = str(ligne.get("DateCotation") or "")
        asof = None
        if re.match(r"\d{2}/\d{2}/\d{4}", brut):
            j, mo, a = brut[:10].split("/")
            asof = f"{a}-{mo}-{j}"
        # ⚠️ 20/12/2026 — même défaut que le MASI (famille 38) : CDG datait
        # aussi le MASI 20 du samedi 19/12 (1 196,01, −0,14 %). Un jour sans
        # séance, la ligne est écartée et le dernier MASI 20 publié pour une
        # vraie séance est reconduit tel quel, avec sa date.
        if asof and _jour_sans_seance(asof):
            logger.warning(f"MASI 20 CDG daté du {asof}, jour sans séance — ligne écartée")
            return _masi20_precedent()
        return {
            "value": e.get("cours"),
            "change_pct": e.get("variation_pct"),
            # ⚠️ RECALCULÉ, jamais recopié — le champ de la source décrit la
            # veille. Le détail dans `marche_history._ytd()`.
            **_ytd_masi20(e, asof),
            "asof": asof,
            "libelle": ligne.get("Libelle"),
        }
    except Exception as e:                                # noqa: BLE001
        logger.warning(f"MASI 20 indisponible ({e})")
        return None


# ── Sources qui servent le montant échangé et les seuils de réservation ────
# ⚠️ Nommées, et non « toute source vivante » : IDBourse sert la
# capitalisation mais pas la contrepartie en dirhams, et les chandelles n'ont
# jamais eu ces champs. Élargir cette liste sans vérifier ce que la source
# envoie vraiment ferait publier des `None` là où on croit avoir un montant.
SOURCES_MONTANT = ("cdg", "bourse_officielle", "bmce")


def non_cote_a_la_seance(prix_asof, seance_reference) -> bool:
    """Le cours publié est-il ANTÉRIEUR à la séance de référence ? Fonction pure.

    Vrai quand le titre n'a pas coté à cette séance : le cours retenu (repli
    des chandelles, dernière cotation connue) date d'une séance plus ancienne.
    Faux quand l'une des deux dates manque — on ne conclut pas sans date.
    """
    return bool(seance_reference and prix_asof
                and str(prix_asof)[:10] < str(seance_reference)[:10])


def volume_de_seance(vol, prix_asof, seance_reference):
    """Le volume publié est celui de la séance de référence. Fonction pure.

    ⚠️ 14/10/2026 — chasse aux échecs silencieux. En séance, 13 titres non
    encore échangés publiaient leur cours de la veille (marqué périmé, date
    affichée) avec le VOLUME de la veille dans la colonne du jour : WAF 103
    titres le 14/10 à 14h56, alors qu'il n'avait rien échangé ce jour-là. Le
    volume arrive par plusieurs replis (ligne de cotation, historique, fichier
    précédent) ; la garde se pose donc une fois, à la fin : un cours antérieur
    à la séance de référence signifie qu'aucun titre n'a été échangé à cette
    séance, et c'est 0 qui est vrai.

    ⚠️ 22/10/2026 — ce zéro-là est une MESURE (aucun échange), contrairement à
    la variation et à l'ouverture du même titre, qui n'existent pas et sont
    publiées `null`. Il est accompagné de `_meta.motif_vol` (`motif_volume`).
    """
    if non_cote_a_la_seance(prix_asof, seance_reference):
        return 0
    return vol


def motif_volume(prix_asof, seance_reference):
    """Pourquoi le volume publié vaut 0 — ou None s'il est mesuré. Pure.

    « pas d'échange à la séance du JJ/MM » : la séance nommée est celle de
    RÉFÉRENCE, à laquelle le titre n'a pas coté (et non celle de son cours).
    """
    if not non_cote_a_la_seance(prix_asof, seance_reference):
        return None
    s = str(seance_reference)[:10]
    return f"pas d'échange à la séance du {s[8:10]}/{s[5:7]}"


def motif_limites(seuil_bas, seuil_haut, src_prix, prix_asof, lp_asof, seance_reference):
    """Pourquoi les limites de cotation publiées sont vides, ou None. Pure."""
    if seuil_bas is not None and seuil_haut is not None:
        return None
    if src_prix in SOURCES_MONTANT and prix_asof and prix_asof == lp_asof:
        return "limites non servies par la source à ce passage"
    return (motif_volume(prix_asof, seance_reference)
            or "cours d'une source qui ne donne pas les limites de la séance")


def _echange_rapprochable(ligne, src_prix, prix_asof, lp_asof):
    """(montant, seuil_bas, seuil_haut) — ou trois `None`. Fonction pure.

    ⚠️ LA CONDITION EST LE CŒUR DU SUJET, PAS UN DÉTAIL.
    Le montant ne vaut que pour LA ligne dont le prix a été retenu. La chaîne
    de repli (R3) peut publier une chandelle, un historique ou la table figée
    pendant que `live_prices` garde encore une ligne CDG d'une autre séance :
    y accoler son montant reviendrait à afficher les échanges d'un jour à
    côté du cours d'un autre.

    Le rapprochement se fait donc sur DEUX choses, jamais sur la seule
    présence du champ :

        1. la SOURCE du prix publié est bien celle qui sert le montant ;
        2. la SÉANCE du prix publié est celle de la ligne.

    ⚠️ Rend `None` et non `0` quand la condition n'est pas remplie. Un montant
    nul est une séance SANS ÉCHANGE — une information réelle et tout à fait
    différente de « non rapprochable ».
    """
    if src_prix not in SOURCES_MONTANT:
        return (None, None, None)
    if not prix_asof or prix_asof != lp_asof:
        return (None, None, None)
    l = ligne or {}
    return (l.get("echange_dh"), l.get("seuil_bas"), l.get("seuil_haut"))


def _etat_marche(seance=None):
    """L'état du marché de la séance de l'indice, ou None.

    ⚠️ Lecture seule et sans effet : si le fichier manque ou que la séance
    enregistrée n'est pas celle du jour, on ne publie rien plutôt qu'un état
    périmé. Un chiffre de largeur daté de la veille, affiché à côté d'un indice
    du jour, se lirait comme celui du jour.

    ⚠️ 30/12/2026 : la promesse ci-dessus n'était pas tenue, rien ne comparait
    les dates. Source de tête en panne, « 38 hausses contre 22 baisses » et
    958,7 M DH du 29/12 se publiaient à côté du MASI du 30/12.
    """
    try:
        from pipeline.marche_history import dernier
        e = dernier()
        return e if e and e["date"] == str(seance or "")[:10] else None
    except Exception:
        return None


# Les seuils du détecteur d'alertes — repris À L'IDENTIQUE du détecteur
# d'origine (archive/bvc_analyzer_v51.py, RedFlagDetector). Ils ne sont pas
# recalibrés ici : un seuil retouché sans mesure serait un nouveau modèle.
SEUIL_DETTE_ELEVEE, SEUIL_DETTE_CRITIQUE = 3.0, 5.0     # × EBITDA
SEUIL_MARGE_FAIBLE = 3.0                                 # % du chiffre d'affaires
SEUIL_CASH_CONVERSION = 40.0                             # %
SEUIL_RSI_SURCHAUFFE = 80.0


def detecter_alertes(fiche: dict | None, rsi=None, sym: str = "") -> dict:
    """Les alertes d'un titre, CHACUNE EXPLIQUÉE. Fonction pure.

    ⚠️ POURQUOI ELLE EXISTE — 30/09/2026. Le terminal affichait un nombre de
    « red flags » tiré d'une table écrite à la main, sans aucune raison
    enregistrée, et ce nombre pénalisait la note. Comparé au détecteur
    d'origine appliqué à nos fondamentaux, il ne concordait pas (SRM : 4
    dans la table, une seule alerte justifiable). On ne montre désormais que
    ce qu'on peut expliquer : raison, chiffre mesuré, seuil, source, date.

    ⚠️ INFORMATION, PAS PÉNALITÉ : ces alertes n'entrent pas dans la note.

    ⚠️ « NON ÉVALUABLE » N'EST PAS « AUCUNE ALERTE ». Sans fondamentaux, on
    ne sait pas — un zéro se lirait « aucun risque ».

    ⚠️ MÊME VALEUR QUE LA NOTE — 01/10/2026. Dette nette / EBITDA et
    conversion de trésorerie passent par `ratio_effectif()`, la porte unique
    que lit aussi `compute_fond_score()`. Avant, la note lisait les comptes
    publiés et l'alerte la saisie : « dette critique 5,5× » pour ADI dont la
    note lisait 2,26× (audit externe du 01/10), et LES 7,59× contre 0,01×.
    Chaque alerte dit d'où vient son chiffre (`source`, `date`).

    ⚠️ PLUS AUCUNE SAISIE — 06/10/2026, audit `verificateur-finance` avant le
    test utilisateur fermé. `ratio_effectif()` retombe sur la valeur saisie
    à la main (Zonebourse / Boursenews) quand le ratio n'est pas calculé, et
    la marge nette était TOUJOURS la saisie. ADH affichait ainsi « Dette
    nette élevée 4,8× l'EBITDA » alors que son dépôt AMMC rend l'EBITDA non
    calculable. Désormais : SEULS les ratios de `ratios_publies` (calculés
    sur comptes AMMC, via la même porte que la note). Un ratio absent n'est
    pas évalué — il est listé dans `non_evalues`, jamais deviné.
    La marge est celle du S1 2026 calculée sur comptes (`marge_nette_s1_2026`).
    ⚠️ La NOTE n'est pas touchée : `compute_fond_score()` lit encore la
    saisie à défaut (R8) — ce module ne concerne que l'affichage.
    """
    from pipeline.smart_money.fond_score import ratio_effectif, _publie
    f = fiche or {}

    def _pub(k):
        e = ratio_effectif(f, sym, k)
        return e if e and e.get("origine") == "comptes publiés" else None

    eff = {k: _pub(k) for k in ("dette_nette_ebitda", "cash_conversion")}
    marge_v = _publie(f, sym, "marge_nette_s1_2026")
    marge_x = (f.get("ratios_publies") or {}).get("marge_nette_s1_2026") if marge_v is not None else None
    # 24/12/2026 : ROIC retiré (lot 2) — aucune société ne le publie, et il se
    # comparait à un coût du capital de 10 % identique pour toutes. Sans dette
    # nette / EBITDA ni conversion en trésorerie, on dit « non évaluable »,
    # jamais « aucune alerte » ; une marge faible reste signalée seule.
    marge_faible = marge_v is not None and 0 < marge_v < SEUIL_MARGE_FAIBLE
    if eff["dette_nette_ebitda"] is None and eff["cash_conversion"] is None and not marge_faible:
        return {"evaluable": False, "liste": [], "source": None, "date": None,
                "non_evalues": []}
    source = "ratios calculés sur les comptes publiés (dépôts AMMC)"
    date = (f.get("ratios_publies") or {}).get("calcule_le")

    def _e(k):
        return eff[k]["valeur"] if eff[k] else None

    def _prov(k):
        return {"source": "calculé sur les comptes publiés", "date": eff[k].get("date")}

    non_evalues = [lib for k, lib in (("dette_nette_ebitda", "dette nette / EBITDA"),
                                      ("cash_conversion", "conversion en trésorerie"))
                   if eff[k] is None]
    if marge_v is None:
        non_evalues.append("marge nette")

    liste = []
    dette = _e("dette_nette_ebitda")
    marge, cash = marge_v, _e("cash_conversion")
    if dette is not None and dette > SEUIL_DETTE_CRITIQUE:
        liste.append({"niveau": "critique", "theme": "Structure financière",
                      "raison": "Dette nette très élevée", "valeur": f"{dette:g}× l'EBITDA",
                      "seuil": f"alerte au-delà de {SEUIL_DETTE_CRITIQUE:g}×",
                      **_prov("dette_nette_ebitda")})
    elif dette is not None and dette > SEUIL_DETTE_ELEVEE:
        liste.append({"niveau": "élevé", "theme": "Structure financière",
                      "raison": "Dette nette élevée", "valeur": f"{dette:g}× l'EBITDA",
                      "seuil": f"alerte au-delà de {SEUIL_DETTE_ELEVEE:g}×",
                      **_prov("dette_nette_ebitda")})
    if marge is not None and 0 < marge < SEUIL_MARGE_FAIBLE:
        liste.append({"niveau": "moyen", "theme": "Rentabilité",
                      "raison": "Marge nette faible", "valeur": f"{marge:g} % (S1 2026)",
                      "seuil": f"alerte sous {SEUIL_MARGE_FAIBLE:g} %",
                      "source": "calculé sur les comptes publiés",
                      "date": (marge_x or {}).get("date")})
    if cash is not None and cash < SEUIL_CASH_CONVERSION:
        liste.append({"niveau": "moyen", "theme": "Trésorerie",
                      "raison": "Le bénéfice se convertit mal en trésorerie",
                      "valeur": f"{cash:g} %", "seuil": f"alerte sous {SEUIL_CASH_CONVERSION:g} %",
                      **_prov("cash_conversion")})
    if isinstance(rsi, (int, float)) and rsi > SEUIL_RSI_SURCHAUFFE:
        liste.append({"niveau": "moyen", "theme": "Technique",
                      "raison": "Surchauffe du cours", "valeur": f"RSI {rsi:g}",
                      "seuil": f"alerte au-delà de {SEUIL_RSI_SURCHAUFFE:g}",
                      "source": "calculé sur nos chandelles"})
    return {"evaluable": True, "liste": liste, "source": source, "date": date,
            "non_evalues": non_evalues}


def _bpa_affiche(b: dict | None) -> tuple[float | None, str | None]:
    """(BPA du PER affiché, sa période) : le dernier exercice publié, sinon les douze mois."""
    b = b or {}
    if b.get("bpa") is not None:
        return b["bpa"], "exercice 2025"
    if b.get("bpa_12m") is not None:
        return b["bpa_12m"], "12 mois au " + b["fin_12m"]
    return None, None


def masi_veille(asof, valeur, seances=None) -> dict:
    """La clôture de la séance précédente et la variation en POINTS.

    ⚠️ POURQUOI PAS DEPUIS LE POURCENTAGE — 30/09/2026. `change_pct` est
    publié arrondi au centième : 0,60 % donne 105,89 points, quand la séance
    du 29/09 en a fait 106,01 (bulletin CDG). La veille se lit dans
    `masi_history.json`, recoupé 185/185 avec nos chandelles ; la variation
    en points en découle exactement.

    ⚠️ Rien n'est publié plutôt qu'un chiffre douteux : sans séance
    antérieure connue, ou si l'écart dépasse la borne dérivée de R10 (±10 %,
    une moyenne de titres plafonnés ne peut pas l'excéder).
    """
    if not asof or not isinstance(valeur, (int, float)):
        return {}
    if seances is None:
        try:
            seances = json.loads((Path(__file__).parent / "pipeline" / "masi_history.json")
                                 .read_text(encoding="utf-8")).get("seances") or {}
        except (OSError, ValueError):
            return {}
    avant = [d for d in seances if d < str(asof)[:10] and seances.get(d)]
    if not avant:
        return {}
    d = max(avant)
    v = float(seances[d])
    if v <= 0 or abs(valeur / v - 1) > 0.10:
        return {}
    return {"veille": round(v, 4), "veille_asof": d,
            "variation_points": round(valeur - v, 2)}


def _objectifs(ticker, price, fd) -> dict:
    """Objectifs bear/base/bull, écartés s'ils ne sont plus à l'échelle du cours.

    Ils viennent de FOND_DATA, une table codée en dur qui n'a pas suivi les
    opérations sur titres : HPS y vise 3 100 DH après un split 1:10 qui a
    ramené le cours à 634, Managem 13 000 après le sien. Un objectif quatre
    fois éloigné du cours n'est pas une prévision, c'est un vestige.

    Seuil : un facteur 2 dans un sens ou dans l'autre. Un objectif qui double
    le cours ou le divise par deux n'est plus une prévision.

    ⚠️ Ce filtre n'attrape que l'absurde. La table est périmée bien au-delà —
    les deux tiers des objectifs sont sous le cours du jour. Entre « cible
    obsolète » et « titre jugé surévalué », rien ne permet de trancher depuis
    une valeur figée : il faut recalculer les objectifs, pas les filtrer.

    Règle LOI N°3 : origine incertaine → nullifier, ne pas inventer. On ne
    les rééchelonne pas — le ratio de split ne suffirait pas à valider une
    cible dont on ignore la date et la méthode.

    ⚠️ RETIRÉS EN TOTALITÉ — 01/10/2026. L'audit externe de la fiche ADI l'a
    montré sur un cas : 374 / 479 / 599 DH, et 599 est l'objectif publié par
    BMCE Capital Bourse le 03/06/2026 avec une recommandation d'achat —
    recopié sans date, sans auteur, sans méthode, et affiché comme un
    scénario du 1er octobre. Le constat « il faut recalculer, pas filtrer »
    était écrit ici depuis le 30/09 ; le filtre est remplacé par le retrait.
    Les champs restent publiés (contrat de data.json), à null, avec le
    motif dans `objectifs_motif`. Effet sur la note : nul — l'upside n'y est
    plus lu depuis le 30/09 (`compute_v53`, `del red_flags, upside`).
    Les valeurs restent dans FOND_DATA, intactes, pour mémoire.
    """
    return {"bear": None, "base": None, "bull": None, "upside": None,
            "objectifs_motif": "retirés le 01/10/2026 : table saisie à la main, "
                               "sans date, sans auteur ni méthode — une cible "
                               "n'est affichée que recalculée et sourcée"}


def bougie_a_ecrire(seance: str, aujourd_hui: str,
                    derniere_bougie: str | None) -> str:
    """Que faut-il faire de la séance `seance` pour ce titre ?

    Renvoie « rafraichir », « ajouter » ou « ignorer ». Fonction pure : elle ne
    lit rien, n'écrit rien, et se prouve sur trois chaînes de caractères.

    ⚠️ POURQUOI ELLE EXISTE — LA SÉANCE DU 18/09/2026 N'A JAMAIS EU DE BOUGIE
    ─────────────────────────────────────────────────────────────────────────
    L'étape 6c refusait d'écrire dès que la séance cotée n'était pas la date du
    jour. La raison était juste : un run lancé le week-end reçoit la clôture de
    vendredi et l'écrivait comme une séance du samedi. Mais cette règle n'a pas
    d'issue de secours, et le 18/09 l'a montré :

        18/09  les runs de séance échouent tous aux contrôles bloquants ;
               les deux runs tardifs sont écartés par la porte horaire.
               → aucune bougie du 18/09 n'est jamais commitée
        19/09  la séance cotée est le 18, « pas aujourd'hui » → refus
               → le trou devient DÉFINITIF

    Une journée sans run réussi perdait sa bougie pour toujours. Le prix, lui,
    était publié dans data.json : le terminal affichait un cours du 18 que
    AUCUN graphique, RSI ou moyenne mobile ne connaissait.

    ⚠️ CE QU'ELLE N'AUTORISE PAS, ET C'EST L'ESSENTIEL
    ──────────────────────────────────────────────────
    Le rattrapage **ajoute ce qui manque, il ne réécrit jamais le passé**. Dès
    que la série porte déjà cette séance — ou une plus récente — on ignore. La
    bougie d'une séance échue n'est donc écrite qu'UNE fois, et un run tardif
    ne peut pas revenir bousculer une clôture déjà arrêtée.

    Le rafraîchissement — les extrêmes qui s'étendent, la clôture qui suit le
    dernier cours — reste réservé à la séance du JOUR, qui elle évolue encore.

    Une séance postérieure à aujourd'hui est toujours ignorée : elle n'existe
    pas, et aucune source ne doit pouvoir en fabriquer une.
    """
    if not seance or seance > aujourd_hui:
        return "ignorer"
    if seance == aujourd_hui:
        # La séance du jour se rafraîchit à chaque run (cf. le 10/08 : 57
        # bougies figées sur un cours de milieu de séance).
        return "rafraichir" if derniere_bougie == seance else "ajouter"
    # ── séance échue : rattrapage, et rien d'autre ──────────────────────
    if derniere_bougie and derniere_bougie >= seance:
        return "ignorer"
    return "ajouter"


def _tz_maroc() -> timezone:
    """Le fuseau marocain COURANT, d'après le registre `DECALAGES_MAROC`.

    ⚠️ CE FICHIER ÉCRIVAIT `timezone(timedelta(hours=1))` À CINQ ENDROITS.
    Le Maroc est passé à UTC+0 le dimanche 20/09/2026 à minuit : pendant trois
    séances, le champ `updated` de data.json a donc AVANCÉ d'une heure — un run
    de 15h08 locales s'annonçait « 16h08+01:00 ».

    Ce n'est pas cosmétique : le contrôle d'horodatage compare cette étiquette
    à l'heure de clôture. Mal étiqueté, un run fait APRÈS la clôture peut être
    rejeté comme antérieur.

    ⚠️ Ni une constante ni `ZoneInfo` : la première ignore les décrets, la
    seconde dépend d'une base dont on ne maîtrise pas la fraîcheur — celle du
    conteneur datait d'avril 2025 et ignorait le changement.
    """
    n = datetime.now(timezone.utc)
    return timezone(timedelta(hours=decalage_maroc(n.date())))


def _ecrire_candles_sous_garde(sym: str, existing: list, cfp: Path) -> bool:
    """Écrit une série seulement si les corrections réceptionnées l'acceptent.

    Cette fonction protège l'écriture intraday de update_data.py, troisième
    chemin capable d'écrire dans pipeline/candles/. En cas de refus, le fichier
    déjà publié reste strictement inchangé.
    """
    corrigees, rapport = appliquer_corrections_avant_ecriture(sym, existing)
    refus = rapport.get("refus") or []
    if refus:
        logger.error(
            f"  ✗ {sym}: {len(refus)} correction(s) réceptionnée(s) refusée(s) "
            "— fichier CONSERVÉ, rien n'est écrit")
        for r in refus[:3]:
            logger.error(
                f"     refus {r.get('seance', '?')} : {r.get('motif', 'sans motif')}")
        return False

    n = int(rapport.get("corrections") or 0)
    if n:
        logger.warning(
            f"  {sym}: {n} correction(s) réceptionnée(s) réimposée(s) "
            "avant écriture de la bougie du jour")

    cfp.write_text(
        json.dumps(corrigees, separators=(",", ":")), encoding="utf-8")
    return True


# ─────────────────────────────────────────────────────────────────────────────
# PIPELINE PRINCIPAL
# ─────────────────────────────────────────────────────────────────────────────

def _entrees_depots_ammc() -> list:
    """La liste des dépôts AMMC du run, sans écrire pendant un essai à blanc.

    ⚠️ 07/10/2026 : un essai à blanc a réécrit pipeline/depots_ammc.json —
    `mettre_a_jour()` fusionne PUIS écrit son cache, et le run l'appelait
    quel que soit le mode. Même défaut que marche_history.json le 05/10 :
    une collecte annexe qui ignore ECRITURE_AUTORISEE. À blanc, on calcule
    la même liste et on n'écrit rien.
    """
    from pipeline import depots_ammc as _ammc
    try:
        if ECRITURE_AUTORISEE:
            return _ammc.mettre_a_jour()
        return _ammc.fusionner(_ammc.charger(), _ammc.collecter())
    except Exception as _ee:                              # noqa: BLE001
        logger.warning(f"dépôts AMMC : liste injoignable ({_ee}) — cache seul")
        return _ammc.charger()


SEANCES_MIN_SERIE = 20


def _ranger_serie(sym: str, serie: list, longues: dict, courtes: dict) -> None:
    """Range une série de chandelles : `longues` (calculs) ou `courtes` (< 20 bougies).

    29/12/2026 — la série du jour (`_series_cotations`) entrait dans le cache sans ce
    contrôle. Tout passage qui ajoutait une bougie publiait Watec (4 séances) comme
    lisible, confiance 4 ; le passage suivant, sans bougie nouvelle, la disait trop
    courte, confiance 2. Même va-et-vient pour LBG (10 séances). Les fichiers et la
    série du jour passent maintenant par ici, et par ici seulement.
    """
    longues.pop(sym, None)
    courtes.pop(sym, None)
    if len(serie) >= SEANCES_MIN_SERIE:
        longues[sym] = pd.DataFrame(serie)
    else:
        courtes[sym] = serie


def _serie_entiere(sym: str, longues: dict, courtes: dict) -> list:
    """Toutes les bougies d'un titre, même moins de 20, séance du jour comprise.

    ⚠️ La série courte vient d'abord de `courtes`, jamais du fichier : pendant un
    passage, le fichier n'a pas encore la bougie du jour. Le lire publiait un score
    descriptif « cours en désaccord avec la dernière clôture », que la garde refuse.
    """
    if longues.get(sym) is not None:
        return longues[sym].to_dict("records")
    return list(courtes.get(sym) or [])


def non_comparable(tech_nf) -> dict | None:
    """Règle A (27/10/2026, accord R8) : le bloc `_meta.non_comparable`, ou None.

    Condition : pilier technique neutralisé faute d'échanges (`tech_nf`, motif
    de `technique_non_fiable`) ET montant médian des 20 dernières séances
    échangées sous `bvc_config.SEUIL_NON_COMPARABLE_DH`. Sans séance échangée,
    la médiane est absente et comptée 0 — convention de la mesure préalable.
    Pure : ne lit ni la suspension ni la note ; la précédence est dans
    `non_comparable_publie`.
    """
    from bvc_config import SEUIL_NON_COMPARABLE_DH
    if not tech_nf:
        return None
    med = tech_nf.get("montant_median_dh")
    if (med if med is not None else 0) >= SEUIL_NON_COMPARABLE_DH:
        return None
    # 29/12/2026 : Watec, 4 séances échangées, portait « aucune séance échangée ».
    court = str(tech_nf.get("motif") or "").startswith("historique trop court")
    return {"motif": ("titre peu liquide" if med is not None
                      else "historique trop court" if court else "aucune séance échangée"),
            "montant_median_dh": med, "seuil": SEUIL_NON_COMPARABLE_DH}


def non_comparable_publie(ticker, nc, depuis_reprise) -> dict | None:
    """Le bloc `_meta.non_comparable` PUBLIÉ, ou None — décidé par la condition
    de liquidité elle-même, sans passer par un signal.

    ⚠️ 06/11/2026 (retrait de la note v5.3, lot 2). Jusque-là, le champ n'était
    posé que si `sig` valait « Non comparable (liquidité) » : il héritait des
    priorités du signal. Le signal disparaît, le champ reste (la vue PER du
    terminal le lit). Ces priorités sont donc écrites ICI, telles qu'elles
    étaient dans `_signal_publie` : un titre suspendu, en reprise de cotation
    récente ou sans comptes n'est pas « non comparable » : il porte déjà une
    mention plus forte. ⚠️ 25/12/2026 : l'absence de note interne n'écarte plus
    un titre — la vue PER doit dire « peu échangé » pour Lesieur comme pour les
    autres.
    """
    if not nc or _suspendu_maintenant(ticker):
        return None
    if depuis_reprise is not None or sans_comptes(ticker):
        return None
    return nc


def _poser_non_comparable(e: dict, nc_publie) -> None:
    """`_meta.non_comparable` présent SI ET SEULEMENT SI `non_comparable_publie`
    le rend : le terminal lit ce champ, jamais un libellé."""
    m = e.setdefault("_meta", {})
    if nc_publie:
        m["non_comparable"] = nc_publie
    else:
        m.pop("non_comparable", None)


def appliquer_note_sectorielle(tickers_out: list, passe1: dict, *, fondamentaux: dict,
                               bpa: dict, faits: dict, s1: dict, publier: bool | None = None,
                               nb_notes_precedent: int | None = None, oci: dict | None = None,
                               dividendes: dict | None = None) -> dict:
    """Calcule la note fondamentale de chaque fiche PAR FAMILLE et la publie
    (`note_fond_metier`, lue entre autres par l'avertissement MASI 1 de
    `pipeline/verifier_seance.py`).

    ⚠️ DEUX PASSES, ET C'EST VOULU. Les valorisations sont RELATIVES (médiane des
    pairs) : il faut les cours des 80 titres avant de noter le premier, or chaque
    cours se résout dans la boucle, ticker par ticker. Ce passage voit tous les
    cours et tous les P/B publiés.

    ⚠️ 06/11/2026 — RETRAIT DE LA NOTE v5.3 (lot 2). Ce passage remplaçait
    aussi, en mode publié, `score_fond`, `v53`, `sig`, `verdict_plafonne` et
    `setup`, et posait la règle B (foncière sans note par métier → signal
    « Couverture partielle »). Ces champs ne sont plus publiés : ces branches
    sont retirées. Restent, si `publier` est vrai
    (`bvc_config.NOTE_METIER_PUBLIEE`, faux aujourd'hui) :
      · le plancher de publication — bloque QUE sur une panne des sources ;
        une chute du nombre de notes est une ALERTE ;
      · `_meta.non_comparable`, reposé à l'identique.
    En mode comparaison (faux), rien de publié ne dépend de cette note.
    """
    from bvc_config import NOTE_METIER_PUBLIEE
    from pipeline.smart_money.fond_score_sectoriel import (
        alertes_notes, detail_publie, noter_univers, problemes_sources)
    publier = NOTE_METIER_PUBLIEE if publier is None else publier
    res = noter_univers(
        [e["symbol"] for e in tickers_out],
        {e["symbol"]: e.get("price") for e in tickers_out},
        {e["symbol"]: e.get("pb") for e in tickers_out},
        fondamentaux, bpa, s1, faits,
        sans_comptes={e["symbol"] for e in tickers_out if sans_comptes(e["symbol"])},
        suspendus={e["symbol"] for e in tickers_out if (e.get("_meta") or {}).get("suspendu")}, oci=oci,
        dividendes=dividendes)
    if publier:
        # Ne bloque QUE sur des fichiers sources absents ou vides. Une chute du
        # nombre de notes est une ALERTE : une correction de méthode peut la causer.
        pannes = problemes_sources({"fondamentaux": fondamentaux, "bpa": bpa, "faits": faits, "s1": s1})
        if pannes:
            raise SystemExit("note par famille : sources en panne, rien n'est publié : " + " ; ".join(pannes))
        for _a in alertes_notes(sum(1 for r in res.values() if r["note"] is not None), nb_notes_precedent):
            logger.warning(_a)
    # Atomique : tous les détails sont construits AVANT d'écrire quoi que ce soit.
    details = {e["symbol"]: detail_publie(res[e["symbol"]]) for e in tickers_out}
    for e in tickers_out:
        sym = e["symbol"]
        r, p1 = res[sym], passe1[sym]
        note = r["note"]
        e["note_fond_metier"] = details[sym]
        if publier:
            _poser_non_comparable(e, non_comparable_publie(
                sym, p1.get("non_comparable"), p1["depuis_reprise"]))
        logger.info(f"  ✓ {sym}: {e['price']} DH | RSI {e.get('rsi')} | note fondamentale "
                    f"{(e.get('note_fond') or {}).get('note')} | note par famille "
                    f"({r['famille']}) : {note}")
    return res


def note_metier_du_run(tickers_out: list, passe1: dict, *, fondamentaux: dict, bpa: dict, faits: dict,
                       ex_all: dict | None = None, racine: Path | None = None) -> None:
    """Calcule la note par famille du run, ISOLÉE en mode comparaison.

    ⚠️ 12/10/2026 (Abd Moutalib) : en mode comparaison, TOUT le calcul — lecture
    du S1, compte des notes du run précédent, notation, détail publié — est
    enveloppé. Une erreur devient un avertissement journalisé, `note_fond_metier`
    est marquée indisponible et la grille ACTUELLE se publie normalement : un
    ajout de comparaison ne doit jamais interrompre le run. En mode publié, une
    erreur reste bloquante (la note publiée en dépend).

    ⚠️ 06/11/2026 : la règle B (foncière sans note par métier → « Couverture
    partielle ») est retirée avec le signal ; une panne de ce calcul ne change
    plus que `note_fond_metier` (tests/test_run_complet_comparaison_isolee.py)."""
    from bvc_config import NOTE_METIER_PUBLIEE

    def calcul():
        s1 = json.loads(((racine or Path(__file__).parent) / "datasets"
                         / "resultats_s1_2026.json").read_text(encoding="utf-8")).get("titres", {})
        # Réserves OCI des assureurs (ROE hors gains latents) : un fichier absent ne coupe pas la
        # comparaison, les assurances restent AVEC OCI, étiquetées « OCI non relevé ».
        f_oci = (racine or Path(__file__).parent) / "datasets" / "reserves_oci_assurances.json"
        oci = json.loads(f_oci.read_text(encoding="utf-8")).get("titres", {}) if f_oci.exists() else {}
        # Calendrier des dividendes (résidu de fonds propres après dividende) : absent, D est inconnu.
        f_div = (racine or Path(__file__).parent) / "datasets" / "dividendes_bvc.json"
        dividendes = json.loads(f_div.read_text(encoding="utf-8")).get("dividendes") if f_div.exists() else None
        nb_prec = sum(1 for t in (ex_all or {}).values()
                      if ((t or {}).get("note_fond_metier") or {}).get("note") is not None)
        appliquer_note_sectorielle(tickers_out, passe1, fondamentaux=fondamentaux, bpa=bpa, faits=faits,
                                   s1=s1, nb_notes_precedent=nb_prec or None, oci=oci, dividendes=dividendes)

    if NOTE_METIER_PUBLIEE:
        calcul()
        return
    try:
        calcul()
    except Exception as exc:                                   # noqa: BLE001 — isolation voulue
        logger.warning(f"note par famille (comparaison) indisponible : {type(exc).__name__}: {exc} "
                       "— la grille actuelle est publiée normalement")
        for t in tickers_out:
            t["note_fond_metier"] = {"indisponible": True, "motif": f"{type(exc).__name__}: {exc}"}


def run(dry_run=False, push=False, token=""):
    # IDB_ASOF est réécrit ici quand CDG Capital Bourse fournit une séance
    # plus fraîche qu'IDBourse.
    global IDB_ASOF, ECRITURE_AUTORISEE, _RELAIS_OFFICIEL
    ECRITURE_AUTORISEE = not dry_run
    _RELAIS_OFFICIEL = {}       # armé pour ce passage, voir `_relais_officiel`
    ts_start = time.time()
    logger.info("═" * 60)
    logger.info("BVC ANALYZER — update_data.py v6.3")
    logger.info("═" * 60)

    # 0. Chargement BPA (PE dynamique)
    bpa_path = Path(__file__).parent / "bpa.json"
    BPA_DATA = json.loads(bpa_path.read_text(encoding="utf-8")) if bpa_path.exists() else {}
    logger.info(f"BPA chargé : {len(BPA_DATA)} tickers")

    # ── Faits financiers sourcés ─────────────────────────────────────────
    #
    # ⚠️ Branché le 10/09/2026. L'audit externe du 09/09 relevait que
    # `faits_financiers.json` — onze émetteurs relus page par page dans les
    # dépôts AMMC — n'était « pas lu directement par update_data.py » : les
    # corrections passaient par des reprises manuelles. Un référentiel qu'aucun
    # programme ne consulte n'est pas un référentiel, c'est une archive.
    global FAITS_DATA
    faits_path = Path(__file__).parent / "pipeline" / "faits_financiers.json"
    try:
        FAITS_DATA = json.loads(faits_path.read_text(encoding="utf-8")) if faits_path.exists() else {}
    except Exception as _e:
        logger.warning(f"faits_financiers.json illisible ({_e})")
        FAITS_DATA = {}
    # Liste officielle des émetteurs (capitalisation, 20/10/2026) : utilisée
    # même ancienne, mais signalée au-delà de RELEVE_BOURSE_MAX_JOURS.
    _age_rel = _age_releve_bourse()
    logger.info(f"Liste officielle des émetteurs : {len(ACTIONS_BOURSE)} titres, "
                f"relevé du {RELEVE_BOURSE_DATE} ({_age_rel} j)")
    if _age_rel is not None and _age_rel > RELEVE_BOURSE_MAX_JOURS:
        logger.warning(f"Liste officielle des émetteurs PÉRIMÉE ({_age_rel} j > "
                       f"{RELEVE_BOURSE_MAX_JOURS}) : utilisée, signalée dans _meta")
    # Règle g (20/10/2026, IAS 21) : taux MAD → TND relevés à la BCT, par journée.
    global _TAUX_MAD_TND
    try:
        from pipeline.change_bct import lire_taux
        _TAUX_MAD_TND = lire_taux()
    except Exception as _e:
        logger.warning(f"datasets/change_mad_tnd.json illisible ({_e})")
        _TAUX_MAD_TND = {}
    # Grandeurs contestées (dette nette contredite par les faits) : la porte
    # unique `ratio_effectif` les refuse désormais à la note, aux alertes et à
    # l'écran (14/10/2026).
    try:
        from pipeline.smart_money.fond_score import charger_contestations
        _cont = charger_contestations(_FOND_BRUT, FAITS_DATA)
        if _cont:
            logger.info(f"Grandeurs contestées, suspendues partout : {sorted(_cont)}")
    except Exception as _e:
        logger.warning(f"contestations non chargées ({_e})")
    _n_pb = sum(1 for t in FAITS_DATA if not t.startswith("_") and _pb_sourcé(t, 1.0) is not None)
    logger.info(f"Faits AMMC chargés : {len([t for t in FAITS_DATA if not t.startswith('_')])} "
                f"émetteurs, dont {_n_pb} avec un price-to-book calculable")
    now_ca = datetime.now(_tz_maroc()).replace(tzinfo=None)  # heure locale, registre
    h, mn = now_ca.hour, now_ca.minute
    tot = h * 60 + mn
    day = now_ca.weekday()  # 0=lun, 5=sam, 6=dim
    # Un férié prévu (calendrier de la Bourse compris) ferme la Bourse aussi sûrement qu'un dimanche. Sans
    # ce test, le statut annonçait OPEN de 9h30 à 15h30 les 20 et 21/08, deux
    # jours fériés : l'en-tête du terminal affichait un marché ouvert, et le
    # disjoncteur « marché fermé + source en panne » ne protégeait pas.
    if day >= 5 or est_ferie_prevu(now_ca.strftime("%Y-%m-%d")):
        mkt_status = "CLOSED"
    elif 9*60+20 <= tot < 9*60+30:
        mkt_status = "PRE_MARKET"
    elif 9*60+30 <= tot < 15*60+30:
        mkt_status = "OPEN"
    else:
        mkt_status = "CLOSED"
    logger.info(f"Statut marché BVC : {mkt_status} ({now_ca.strftime('%H:%M')} CAS)")

    # 2. MASI
    masi = fetch_masi()
    logger.info(f"MASI: {masi['value']:,.2f} pts ({masi['chg']:+.2f}%)")

    # 3. Cours live IDBourse
    logger.info("Récupération IDBourse (batch)...")
    live_prices = fetch_all_idb()
    logger.info(f"IDBourse: {len(live_prices)}/{len(TICKERS)} tickers reçus")
    # ── Fusion des deux sources de cotation ─────────────────────────────
    # CDG Capital Bourse passe en PREMIÈRE source, IDBourse en seconde.
    # Décision d'Abd Moutalib du 27/08, appuyée sur trois constats mesurés :
    #
    #   1. CDG est une société de bourse agréée, membre du marché ; IDBourse
    #      est une plateforme d'information qui lit elle-même une copie.
    #   2. L'univers de CDG EST celui de la BVC : 80 titres sur 81 s'apparient
    #      à notre référentiel, et les deux exceptions sont exactement les deux
    #      anomalies déjà documentées — SAM radiée, TIM probablement radié.
    #   3. CDG laisse les champs VIDES quand un titre n'a pas coté, et fournit
    #      son cours de référence à part. IDBourse rediffuse la veille comme
    #      s'il s'agissait du jour : c'est la source de la moitié de nos
    #      incidents de séance fantôme.
    #
    # CDG apporte en outre le chandelier complet (ouverture, haut, bas,
    # clôture, quantité) et les seuils réglementaires, là où IDBourse ne donne
    # que le dernier cours.
    #
    # ⚠️ Mais IDBourse reste indispensable : elle est la SEULE à fournir la
    # capitalisation boursière, absente des 26 champs de CDG.
    #
    # L'arbitrage se fait ligne par ligne et par la DATE, jamais par la
    # préférence : la cotation la plus récente gagne, et CDG ne l'emporte à
    # égalité que parce qu'elle est désormais la source de référence. Si CDG
    # prend du retard un jour, IDBourse reprend la main d'elle-même — c'est ce
    # mécanisme, dans l'autre sens, qui a sauvé la séance du 27/08.
    #
    # ⚠️ La séance fantôme se détecte AVANT l'arbitrage — 06/11/2026.
    # Ce jour-là (Marche Verte, Bourse fermée), IDBourse a rediffusé la clôture
    # du 05/11 datée du 06 ; CDG, elle, la datait justement du 05. L'arbitrage
    # par la date a donc préféré IDBourse sur 64 titres, puis le détecteur a
    # ramené leur date au 05 : prix justes, mais montants échangés d'IDBourse,
    # qui ne recoupaient plus le volume CDG du briefing — quatre passages du
    # soir refusés par test_tableau_de_bord_seance. Une date fictive ne doit
    # jamais gagner un arbitrage : on la corrige d'abord, CDG l'emporte alors à
    # égalité. Le second appel, après fusion, couvre une rediffusion qui
    # viendrait d'une autre source.
    seance_fictive = arbitrer_cotations(live_prices)
    _ecarter_masi_annule(masi)
    # ⚠️ 17/11/2026 — Règle g (IAS 21) : le taux BCT du JOUR DU COURS de chaque
    # titre publiant ses comptes en dinars (ENK) n'était relevé qu'à la main —
    # le dernier datait du 19/10, et la capitalisation en TND restait vide
    # depuis. Relevé ici à chaque passage ; la BCT ne servant que les journées
    # publiées, un jour absent reste sans conversion (jamais un autre jour).
    if ECRITURE_AUTORISEE and not dry_run:
        _completer_taux_bct(live_prices)
    # ⚠️ 17/11/2026 — Titres cotés hors de notre registre (JET ENERGY, NRJ,
    # introduite le 16/11) : chiffrés sur la séance enregistrée, pour que le
    # recoupement synthèse / fiches sache expliquer l'écart (voir
    # `marche_history.annoter_hors_registre`).
    try:
        _hr = [l for l in CDG_HORS_REGISTRE if l.get("asof") == str(masi.get("asof") or "")[:10]]
        for _l in _hr:
            logger.warning(f"titre coté absent du référentiel : {_l['code']} ({_l.get('libelle')}) "
                           f"— {_l['echange_dh']:,.0f} DH, {_l['qte']} titres le {_l['asof']} "
                           "(ajout au registre : décision à part, R2)")
        if ECRITURE_AUTORISEE and not dry_run:
            from pipeline.marche_history import annoter_hors_registre
            annoter_hors_registre(str(masi.get("asof") or "")[:10], _hr,
                                  connus=set(IDB_TICKER_MAP.values()))
    except Exception as _e:                                # noqa: BLE001
        logger.warning(f"titres hors registre : annotation impossible ({_e})")
    if seance_fictive:
        # La Bourse n'a pas coté : ni le calendrier des fériés à date fixe ni
        # l'horaire ne le savaient — le Mawlid suit le calendrier lunaire et
        # n'est confirmé par décret que quelques jours avant. C'est la donnée
        # du marché qui l'établit, et elle doit primer sur les deux.
        if mkt_status != "CLOSED":
            logger.warning(f"Statut marché corrigé : {mkt_status} → CLOSED "
                           f"(aucune cotation le {seance_fictive})")
            mkt_status = "CLOSED"
        # Le MASI est récupéré AVANT la cotation des titres, donc avant que le
        # détecteur ait pu s'exprimer : il portait encore la date annoncée par
        # la source. Relevé le 25/08 — l'indice valait la clôture du 24 et
        # s'affichait « à jour au 25 », non périmé.
        if masi.get("asof") == seance_fictive:
            logger.warning(f"MASI : la source le date du {seance_fictive}, jour "
                           f"sans cotation — ramené à la séance du {IDB_ASOF}")
            masi["asof"], masi["stale"] = IDB_ASOF, True

    # ── Cliquet de séance : une séance déjà gravée ne peut pas reculer ───
    # Relevé le 28/08 à 15h59. CDG a servi pendant une fenêtre transitoire,
    # juste après la clôture, la séance PRÉCÉDENTE : son `Cours` valait le
    # `CoursDeReferance` du 27 et `DateDernierCours` portait le 27. IDBourse
    # étant elle aussi au 27 ce jour-là, plus aucune source ne contredisait
    # cette date — la séance de référence est retombée au 27/08 et data.json
    # est passé de 73 titres au 28 à zéro. Addoha affichait 36,95 (clôture du
    # 27) au lieu de 36,05. Sept minutes plus tôt le même run avait tout juste.
    #
    # L'arbitrage par la date (R3) ne protège pas de ce cas : il compare les
    # sources ENTRE ELLES, et elles avaient toutes reculé ensemble. Il manquait
    # la comparaison avec ce que nous savions déjà.
    #
    # Les chandelles font foi : elles portaient le 28 et l'étape 6c avait
    # refusé d'y écrire un prix daté du 27, ce qui les a laissées justes. On
    # écarte donc les lignes antérieures à la dernière séance enregistrée et
    # on laisse la chaîne de repli faire son travail — elles retomberont sur
    # `candles`, qui tiennent la vraie clôture. Rien n'est inventé : on refuse
    # seulement de remplacer du connu par du plus ancien (R1).
    IDB_ASOF = _cliquet_seance(live_prices, IDB_ASOF)
    # ⚠️ 09/10/2026 — même séance, instantané plus ancien : voir `_cliquet_volume`.
    _cliquet_volume(live_prices)
    # 28/12/2026 — limites de cotation vides après la clôture : même séance seulement.
    _conserver_limites(live_prices)
    # ── Quarantaine par titre (lot 1b-2, 19/12/2026) ─────────────────────
    # Posée par `pipeline/quarantaine_titres.py` quand la garde a refusé le
    # passage sur un contrôle qui ne nomme que ce(s) titre(s). Leurs cotations
    # du jour sont écartées et la chaîne de repli (R3) reprend la main : le
    # dernier cours connu, daté, donc marqué périmé avec sa date. Rien n'est
    # inventé ; on refuse seulement de publier ce que la garde a contesté.
    _quarantaine = titres_en_quarantaine()
    for _s in _quarantaine:
        if live_prices.pop(_s, None) is not None:
            logger.warning(f"quarantaine : {_s} — cotation du jour écartée "
                           f"({_quarantaine[_s].get('tests')})")

    # Circuit breaker : ne pas écraser data.json avec des zéros si toutes les sources sont down
    idb_ok = len(live_prices) > 0
    if not idb_ok and mkt_status == "CLOSED" and not dry_run:
        logger.info("Circuit breaker : marché fermé + IDBourse down — data.json inchangé")
        return None


    # Enregistrement de l'indice du jour : sans série conservée, la
    # performance depuis janvier n'existe pas. Écriture
    # idempotente — quatre runs par jour ouvré déposent la même date.
    try:
        sys.path.insert(0, str(Path(__file__).parent / "pipeline"))
        from masi_history import enregistrer as _masi_enr
        # ⚠️ `--dry-run` promet « aperçu sans écrire » (docstring, ligne 12) et
        # écrivait pourtant masi_history.json à chaque appel. Trouvé le
        # 09/09/2026 : un dry-run laissait le fichier modifié dans git status.
        # Un mode d'essai qui modifie l'état n'est pas un mode d'essai — et
        # c'est précisément l'outil qu'on utilise pour vérifier sans risque.
        if dry_run:
            logger.info(f"  [DRY RUN] MASI {masi.get('value')} NON enregistré")
        elif seance_annulee(str(masi.get("asof") or "")[:10]):
            # ⚠️ `masi_history.json` n'écrit qu'en AJOUT et ne réécrit jamais une
            # date connue. Une séance annulée qui y entre y reste pour toujours.
            # C'est arrivé le 17/09 : 2026-09-17 → 17 953,096, inscrit avant que
            # l'annulation ne soit connue.
            logger.error(f"  MASI : séance {str(masi.get('asof'))[:10]} ANNULÉE "
                         f"— NON enregistrée dans l'historique")
        elif _masi_enr(masi.get("value"), masi.get("asof")):
            logger.info(f"  MASI {masi.get('value')} enregistré au {str(masi.get('asof'))[:10]}")
    except Exception as _e:
        logger.warning(f"  Historique MASI indisponible : {_e}")

    # ⚠️ 06/11/2026 : plus de « contexte marché global » (`mkt_ctx_base` :
    # `market_status`, `masi_ytd`) — il ne servait qu'à la pondération de la
    # note v5.3 (`get_weights`), retirée avec elle. L'historique de l'indice
    # reste enregistré ci-dessus ; le YTD publié vient de `_etat_marche()`.

    from zoneinfo import ZoneInfo
    from pipeline.session_candles import preparer
    _series_cotations = preparer(
        live_prices, IDB_ASOF,
        datetime.now(_tz_maroc()).date().isoformat(),
        Path(__file__).parent / 'pipeline' / 'candles', TICKERS)

    # Pré-chargement des candles OHLCV (pipeline/candles/*.json) pour OBV / ADX
    _candles_cache: dict = {}
    _series_courtes: dict = {}          # moins de 20 bougies : hors calculs, mais pas « aucune chandelle »
    try:
        _candles_dir = Path(__file__).parent / "pipeline" / "candles"
        if _candles_dir.exists():
            for _jf in _candles_dir.glob("*.json"):
                _sym = _jf.stem.upper()
                _raw = json.loads(_jf.read_text(encoding="utf-8"))
                if isinstance(_raw, list) and _raw:
                    _ranger_serie(_sym, _raw, _candles_cache, _series_courtes)
        for _sym, _serie in _series_cotations.items():
            _ranger_serie(_sym, _serie, _candles_cache, _series_courtes)
        if _candles_cache:
            logger.info(f"  Candles OHLCV chargées : {len(_candles_cache)} tickers")
    except Exception as _e:
        logger.warning(f"  Candles cache : {_e}")

    # Pré-chargement des fichiers JSON statiques (une seule lecture pour tous les tickers)
    _hd_all  = {}
    _fd_all  = {}
    _sf_all  = {}
    _ex_all  = {}
    _ex_raw  = {}
    try:
        _p = Path(__file__).parent / "pipeline" / "historical_data.json"
        if _p.exists():
            _hd_all = json.loads(_p.read_text(encoding="utf-8"))
            logger.info(f"  historical_data.json préchargé : {len(_hd_all)} tickers")
            # Bollinger, formule du 29/12/2026 : toute la cote, cotée ou non ce jour.
            from recalculer_cache import bandes_a_jour
            _hd_all = {k: bandes_a_jour(v) if isinstance(v, dict) else v for k, v in _hd_all.items()}
    except Exception as _e:
        logger.warning(f"  historical_data.json : {_e}")
    # Calculer AVANT le tableau de bord sur la même série que son graphique.
    if _series_cotations:
        from recalculer_cache import _collecteur, _df, _synchroniser_un_ajout
        _producteur = _collecteur()
        for _sym, _serie in _series_cotations.items():
            if _sym not in _hd_all:
                _hd_all[_sym] = _producteur.compute_indicators(_df(_serie))
            else:
                _entree, _rapport = _synchroniser_un_ajout(
                    _sym, _hd_all[_sym], _serie, _producteur)
                if _entree is None:
                    raise ValueError(f'Cache {_sym}: {_rapport}')
                _hd_all[_sym] = _entree
    try:
        _p = Path(__file__).parent / "financial_data.json"
        if _p.exists():
            _fd_all = json.loads(_p.read_text(encoding="utf-8")).get("data", {})
    except Exception as _e:
        logger.warning(f"financial_data.json illisible ({_e}) — repli « financial » indisponible")
    try:
        _p = Path(__file__).parent / "pipeline" / "static_fallback.json"
        if _p.exists():
            _sf_all = json.loads(_p.read_text(encoding="utf-8"))
    except Exception as _e:
        logger.warning(f"static_fallback.json illisible ({_e}) — repli « static » indisponible")
    try:
        if OUTPUT.exists():
            _ex_raw = json.loads(OUTPUT.read_text(encoding="utf-8"))
            _ex_all = {t["symbol"]: t for t in _ex_raw.get("tickers", []) if "symbol" in t}
    except Exception as _e:
        # ⚠️ Sans le data.json précédent, le repli « data_json_precedent » et
        # la détection de nouvelle séance tombent en silence.
        logger.warning(f"data.json précédent illisible ({_e}) — repli et nouvelle séance non évaluables")

    # Déterminer si on est sur une nouvelle session (date changée depuis dernier data.json)
    _tz_ca = _tz_maroc()
    _today_str = datetime.now(_tz_ca).strftime("%Y-%m-%d")
    _prev_date_str = ""
    try:
        _prev_upd = _ex_raw.get("updated", "") if _ex_raw else ""
        if _prev_upd:
            _prev_date_str = datetime.fromisoformat(_prev_upd).astimezone(_tz_ca).strftime("%Y-%m-%d")
    except Exception as _err:  # noqa: BLE001
        logger.warning(f"run : ignoré, {_err!r}")
        pass
    _new_session = _today_str != _prev_date_str
    if _new_session:
        logger.info(f"Nouvelle session détectée ({_prev_date_str} → {_today_str}) — recalcul chg depuis clôtures")

    # 4. Traitement par ticker
    _dividendes = _charger_dividendes_detaches()
    tickers_out = []
    passe1 = {}          # ce que `appliquer_note_sectorielle` relit, par titre
    for ticker in TICKERS:
        fd = FOND_DATA.get(ticker, {})
        lp = live_prices.get(ticker, {})

        # Prix — on trace d'où il vient et de quelle séance, pour le bloc
        # _meta émis plus bas : sans ça le frontend ne peut pas distinguer un
        # cours du jour d'une valeur figée dans un fichier statique.
        lp_asof = lp.get("asof") or ""
        price, chg, opn, src_prix, prix_asof, lp_perime = prendre_prix_live(
            lp, IDB_ASOF)

        # Correction données IDBourse : toujours recalculer vs vraie clôture j-1 (candle)
        # IDBourse peut référencer une mauvaise date de référence, surtout sur 2e run intraday
        # ⚠️ Un titre SUSPENDU n'a pas de variation du jour : il n'a pas coté.
        #
        # Sa série s'arrête à la dernière séance échangée, pendant que la
        # source continue de diffuser le dernier cours connu. L'écart entre
        # les deux n'est pas un mouvement de la séance, c'est la marche qui a
        # PRÉCÉDÉ la suspension. CMT affichait ainsi −3,35 % tous les jours —
        # 4 350 comparés au 4 501 du 16/07 — sur un titre qui n'a plus échangé
        # un seul titre depuis.
        #
        # Ce défaut est apparu EN RETIRANT les 28 bougies fantômes : tant
        # qu'elles étaient là, la comparaison portait 4 350 contre 4 350 et
        # donnait zéro. Nettoyer une donnée fausse a mis au jour un calcul qui
        # s'appuyait dessus — le zéro affiché était juste par accident.
        if price and _suspendu_maintenant(ticker):
            chg = 0.0
        elif price:
            _df_c = _candles_cache.get(ticker)
            if _df_c is not None and len(_df_c) >= 1:
                try:
                    last_close = _cloture_precedente(_df_c, IDB_ASOF) or 0
                    if last_close > 0:
                        if abs(price - last_close) < 0.01:
                            chg = 0.0
                        else:
                            chg = round((price - last_close) / last_close * 100, 2)
                except Exception as _err:  # noqa: BLE001
                    logger.warning(f"run : ignoré, {_err!r}")
                    pass

        # Détection données stales IDBourse : prix = cours de référence J-1
        # Se produit pour les titres peu liquides ou en début de séance
        _idb_vol = lp.get("vol", 0)
        if price > 0 and chg == 0 and _idb_vol == 0:
            logger.warning(f"  {ticker}: IDBourse suspect — chg=0%, vol=0 → vérification Médias24")

        # ⚠️ AVANT DE RABOTER : une reprise de cotation n'est pas une erreur de
        # source. Le jour où l'opérateur remet la référence, la variation se
        # calcule sur CETTE référence — sinon on publie 0,00 % un jour où le
        # titre a bougé de près de dix pour cent (R9).
        _ref_reprise = reference_de_reprise(ticker, prix_asof or "")
        if _ref_reprise and price > 0:
            chg = round((price - _ref_reprise) / _ref_reprise * 100, 2)
            logger.info(f"  {ticker}: reprise de cotation — variation calculée "
                        f"sur la référence {_ref_reprise} du registre "
                        f"({chg:+.2f} %)")

        # Safety cap : BVC limite réglementaire stricte ±10%/j
        # Toute variation > 10% est une erreur source (mauvais cours de référence IDBourse)
        elif abs(chg) > plafond_variation_pct(ticker, prix_asof):
            chg = 0.0  # sera recalculé par Médias24 puis recalcul final depuis candles

        # Historique Médias24 pour indicateurs techniques
        df = pd.DataFrame()
        if price > 0:
            logger.info(f"  {ticker}: {price} DH ({chg:+.2f}%) — historique...")
            df = fetch_history(ticker, days=95)
            time.sleep(0.3)  # éviter rate limiting Médias24
        else:
            logger.warning(f"  {ticker}: prix non disponible — données statiques")

        # Indicateurs techniques
        vol = lp.get("vol", 0)  # volume du jour depuis IDBourse

        # ⚠️ LE MONTANT RÉELLEMENT ÉCHANGÉ, ET LA CONDITION QUI LE REND VALIDE.
        #
        # Le fournisseur sert `Volumes` — la contrepartie en dirhams de la
        # séance — que le projet n'a jamais lue : il approchait partout par
        # `volume × clôture`. Chaque transaction se faisant à SON prix,
        # l'approximation dérive. Mesuré contre deux briefings extérieurs sur
        # la séance du 24/09 : TGCC 26,15 M DH réels contre 25,96 approchés.
        #
        # ⚠️ IL N'EST RETENU QUE SI LE PRIX PUBLIÉ VIENT DE LA MÊME LIGNE.
        # La chaîne de repli peut retenir une chandelle, un historique ou la
        # table figée (R3) : y accoler le montant d'une ligne CDG écartée
        # reviendrait à mélanger deux séances. Le rapprochement se fait sur la
        # SOURCE et sur la DATE, jamais sur la seule présence du champ.
        #
        # Reste `None` quand la condition n'est pas remplie — « on ne sait
        # pas » et non zéro : un montant nul est une séance sans échange, ce
        # qui est une information tout à fait différente.
        echange_dh, _seuil_bas, _seuil_haut = _echange_rapprochable(
            lp, src_prix, prix_asof, lp_asof)
        # ⚠️ LE COURS DE RÉFÉRENCE — 30/09/2026. La variation se lit contre la
        # clôture de la VEILLE ; sans elle à l'écran, MNG (veille 1 580,
        # ouverture 1 600, clôture 1 600, +1,27 %) semblait faux. Servi par
        # CDG, jamais déduit du pourcentage arrondi (qui donnerait 1 579,93).
        # Même règle que le montant : même source, même séance.
        _reference = (lp.get("reference")
                      if src_prix in SOURCES_TETE and prix_asof and prix_asof == lp_asof
                      else None)
        macd_val = macd_sig = macd_hist = None
        bb_upper = bb_mid = bb_lower = None
        stoch_k = stoch_d = None
        ma200 = h52w = l52w = None
        obv_val = None
        # ⚠️ AUCUN INDICATEUR PAR DÉFAUT — 29/09/2026. Absents tant qu'aucun
        # historique réel ne les a produits.
        rsi = ma20 = ma50 = h90 = l90 = None
        adx_val = pdi_val = mdi_val = None

        # OBV + ADX depuis les candles OHLCV longues (pipeline/candles/)
        _df_c = _candles_cache.get(ticker)
        if _df_c is not None and len(_df_c) >= 20:
            try:
                _cc = pd.to_numeric(_df_c["c"], errors="coerce").dropna()
                _hh = pd.to_numeric(_df_c["h"], errors="coerce").dropna()
                _ll = pd.to_numeric(_df_c["l"], errors="coerce").dropna()
                _vv = pd.to_numeric(_df_c["v"], errors="coerce").fillna(0)
                if len(_cc) >= 20:
                    # Les volumes d'avant l'export de l'opérateur ne sont pas des
                    # titres : jamais additionnés (pipeline/volumes_lisibles.py).
                    from pipeline.volumes_lisibles import volumes_ecartes
                    _ec = volumes_ecartes(ticker, _df_c.to_dict("records"))
                    obv_val = calc_obv(_cc, _vv.where(_df_c["d"].astype(str) >= _ec["avant"], 0)
                                       if _ec else _vv)
                if len(_cc) >= 30:
                    adx_val, pdi_val, mdi_val = calc_adx(_hh, _ll, _cc)
            except Exception as _err:  # noqa: BLE001
                logger.warning(f"run : ignoré, {_err!r}")
                pass

        if not df.empty and len(df) >= 14:
            closes = df["close"]
            highs  = df["high"]
            lows   = df["low"]
            # RSI sur les SÉANCES ÉCHANGÉES seulement (pipeline/seance.py).
            # L'ouverture de cette série est reconstituée (clôture de la
            # veille) : elle n'entre donc pas dans le test de recopie.
            rsi    = calc_rsi(clotures_echangees(
                closes, df["vol"] if "vol" in df else None, highs, lows))
            ma20   = calc_ma(closes, 20)
            ma50   = calc_ma(closes, 50)
            h90    = round(float(highs.max()), 2)
            l90    = round(float(lows.min()), 2)
            if not price:
                price = round(float(closes.iloc[-1]), 2)
                src_prix, prix_asof = "medias24_hist", str(df["date"].iloc[-1])[:10]
            # Variation = prix live vs dernière clôture historique
            #
            # ⚠️ SAUF si le titre est suspendu. Sa série s'arrête à la dernière
            # séance cotée, et la source continue de diffuser le dernier cours
            # connu : l'écart entre les deux n'est pas une variation du jour,
            # c'est la marche qui a précédé la suspension. CMT affichait ainsi
            # −3,35 % chaque jour depuis le 17/07 — 4 350 comparés au 4 501 du
            # 16/07 — sur un titre qui n'a pas échangé un seul titre depuis.
            #
            # Ce défaut est apparu EN RETIRANT les 28 bougies fantômes : tant
            # qu'elles étaient là, la comparaison portait sur 4 350 contre
            # 4 350 et donnait zéro. Nettoyer une donnée fausse a révélé un
            # calcul qui s'appuyait dessus.
            if not chg and price and len(closes) >= 1 and not _suspendu_maintenant(ticker):
                prev = float(closes.iloc[-1])
                if prev > 0:
                    chg = round((price - prev) / prev * 100, 2)
            if not opn and len(df) >= 1:
                opn = round(float(df["open"].iloc[-1]), 2)
            # Volume de la dernière séance Médias24 si IDBourse n'en a pas
            if not vol and "vol" in df.columns:
                vol = int(df["vol"].iloc[-1])
            # Indicateurs avancés (besoin d'historique suffisant)
            if len(closes) >= 35:
                macd_val, macd_sig, macd_hist = calc_macd(closes)
            if len(closes) >= 20:
                bb_upper, bb_mid, bb_lower = calc_bollinger(closes)
            if len(closes) >= 14:
                stoch_k, stoch_d = calc_stoch(closes, highs, lows)
            # MA200 / H52w / L52w depuis le cache préchargé
            hd_t  = _hd_all.get(ticker, {})
            ma200 = hd_t.get("ma200")
            h52w  = hd_t.get("h52w")
            l52w  = hd_t.get("l52w")
        else:
            # Repli prix : dernière clôture des chandelles, avant tout le reste.
            # pipeline/candles/*.json est le fichier OHLCV tenu à jour à chaque
            # run ; historical_data.json n'en est qu'un instantané dérivé,
            # régénéré bien moins souvent, dont last_close peut donc être en
            # retard de plusieurs séances. Holcim y restait à 1736 alors que la
            # clôture du 07/08 valait 1800.
            if not price:
                _df_p = _candles_cache.get(ticker)
                if _df_p is not None and "c" in _df_p and len(_df_p):
                    try:
                        _s = pd.to_numeric(_df_p["c"], errors="coerce").dropna()
                        if len(_s) and float(_s.iloc[-1]) > 0:
                            price = round(float(_s.iloc[-1]), 2)
                            src_prix = "candles"
                            _d_col = _df_p["d"] if "d" in _df_p else None
                            prix_asof = str(_d_col.iloc[-1])[:10] if _d_col is not None else IDB_ASOF
                            logger.info(f"  {ticker}: prix depuis les chandelles ({price} DH)")
                    except Exception as _err:  # noqa: BLE001
                        logger.warning(f"run : ignoré, {_err!r}")
                        pass

            # Une cotation réelle, même d'une séance antérieure, prime sur
            # toute valeur dérivée : historical_data.json et le data.json du
            # run précédent sont des copies sans date propre, qui se
            # reconduisent d'un run à l'autre. Diac Salaf n'a pas coté depuis
            # le 05/08 — mieux vaut ce cours daté, marqué `stale`.
            if not price and lp_perime and lp.get("price"):
                price = lp["price"]
                src_prix, prix_asof = "idbourse_perime", lp_asof
                logger.info(f"  {ticker}: dernière cotation connue {price} DH "
                            f"(séance {lp_asof})")

            # Fallback A : historical_data.json (cache préchargé)
            _hist_loaded = False
            hd_t = _hd_all.get(ticker, {})
            if not hd_t:
                hd_t = _indicateurs_depuis_candles(_candles_cache.get(ticker))
                if hd_t:
                    logger.warning(
                        f"  {ticker}: absent de historical_data.json — "
                        f"indicateurs recalculés depuis {hd_t.get('n_candles', 0)} chandelles")
            if hd_t.get("rsi") is not None and hd_t.get("ma20") is not None:
                rsi       = hd_t["rsi"]
                ma20      = hd_t["ma20"]
                ma50      = hd_t.get("ma50")
                h90       = hd_t.get("h90")
                l90       = hd_t.get("l90")
                macd_val  = hd_t.get("macd")
                macd_sig  = hd_t.get("macd_signal")
                macd_hist = hd_t.get("macd_hist")
                bb_upper  = hd_t.get("bb_upper")
                bb_mid    = hd_t.get("bb_mid")
                bb_lower  = hd_t.get("bb_lower")
                stoch_k   = hd_t.get("stoch_k")
                stoch_d   = hd_t.get("stoch_d")
                ma200     = hd_t.get("ma200")
                h52w      = hd_t.get("h52w")
                l52w      = hd_t.get("l52w")
                if not price:
                    price = hd_t.get("last_close", 0)
                    if price:
                        src_prix  = "historical"
                        prix_asof = str(hd_t.get("last_date") or "")[:10]
                _hist_loaded = True
                logger.info(f"  {ticker}: indicateurs depuis historical_data.json "
                            f"(BVCscrap, {hd_t.get('n_candles',0)} bougies)")

            if not _hist_loaded:
                # Fallback B : le data.json du run précédent — PRIX SEULEMENT.
                #
                # ⚠️ Il recopiait aussi RSI, moyennes, extrêmes, MACD… du run
                # précédent, qui les avait lui-même recopiés : une valeur
                # figée se reconduisait indéfiniment. Relevé le 29/09/2026 :
                # Sanlam publiait une « MA20 » de 2 940 — un ancien cours — et
                # un « plus-haut 90 j » de 3 381 = 2 940 × 1,15. Sa note
                # technique valait 7,2 sur des mesures qui n'existaient pas.
                # Sans historique, les indicateurs restent ABSENTS ; le prix
                # garde son repli (R3), marqué `data_json_precedent`.
                ex_t = _ex_all.get(ticker, {})
                if ex_t:
                    if not price:
                        price = ex_t.get("price", 0)
                        if price:
                            src_prix, prix_asof = "data_json_precedent", ""
                    if not vol:
                        vol = ex_t.get("vol", 0)

        # Fallback 3 : financial_data.json (cache préchargé)
        if not price:
            fd_t = _fd_all.get(ticker, {})
            fd_p = fd_t.get("market", {}).get("price") or 0
            if fd_p:
                price = fd_p
                tech  = fd_t.get("technical", {})
                # Indicateurs calculés par le pipeline v9 : repris s'ils
                # existent, jamais remplacés par le cours ou par 50.
                if ma20 is None: ma20 = tech.get("ma20")
                if ma50 is None: ma50 = tech.get("ma50")
                if rsi is None:  rsi  = tech.get("rsi_14")
                if h90 is None:  h90  = tech.get("high_90d")
                if l90 is None:  l90  = tech.get("low_90d")
                src_prix, prix_asof = "financial", ""
                logger.info(f"  {ticker}: prix depuis financial_data.json ({price} DH)")

        # Fallback 4 : static_fallback.json (cache préchargé)
        if not price:
            sf_t = _sf_all.get(ticker, {})
            sf_p = sf_t.get("price") or 0
            if sf_p:
                price = sf_p
                # ⚠️ La table statique ne fournit que le PRIX, dernier
                # recours (R3). Ses RSI et moyennes sont des valeurs saisies,
                # pas des mesures : ils ne sont plus lus (29/09/2026).
                src_prix, prix_asof = "static", ""
                logger.info(f"  {ticker}: prix depuis static_fallback.json ({price} DH) — données statiques")

        # Médias24 getStockInfo — source primaire pour prix et variation
        # IDBourse retourne parfois la session précédente pour les titres peu échangés
        # → Médias24 garantit des données fraîches de la session en cours
        q = fetch_med24_quote(ticker)
        if q:
            price = q["price"]          # Médias24 prioritaire
            chg   = q["chg"]
            src_prix, prix_asof = "medias24", IDB_ASOF
            if not opn: opn = q.get("open")
            if not vol: vol = q.get("vol") or lp.get("vol", 0)
            logger.info(f"  {ticker}: Médias24 → {price} DH (chg={chg:+.2f}%, vol={vol})")
            time.sleep(0.2)
        elif not price:
            logger.warning(f"  {ticker}: Médias24 et IDBourse indisponibles — données statiques")

        if not price:
            logger.warning(f"  {ticker}: ignoré (aucune donnée)")
            continue

        # ── Recalcul final chg depuis candles ─────────────────────────────────
        # IDBourse ET Médias24 peuvent retourner variation=0 alors que le prix a bougé
        # (IDBourse retourne parfois le cours de référence J-1 comme cours actuel).
        # On recalcule toujours la variation depuis la dernière clôture connue (candles).
        # Si le résultat dépasse ±10% → anomalie de données → on garde 0 et on alerte.
        chg = recalculer_variation(ticker, price, chg,
                                   _candles_cache.get(ticker), IDB_ASOF,
                                   asof_prix=prix_asof or "",
                                   reference_servie=_reference,
                                   dividendes=_dividendes)

        # ── Titre suspendu : la référence de prix est la DERNIÈRE COTATION ──
        #
        # ⚠️ Ajouté le 10/09/2026, sur la troisième remarque de l'audit externe :
        # « clarifier la référence de prix de CMT et ses dates ».
        #
        # Trois dates se confondaient dans un seul champ :
        #   · la date de RÉCUPÉRATION chez le fournisseur — aujourd'hui, toujours ;
        #   · la date de la dernière COTATION RÉELLE — le 16/07 pour CMT ;
        #   · la date du prix retenu pour les RATIOS.
        #
        # La source rediffuse 4 350 DH estampillés du jour ; le bulletin de CDG
        # donne CMT à 0,00 sur toutes les colonnes, trois séances de suite. La
        # dernière cotation réelle est celle du 16/07 à 4 501 DH, seule à porter
        # un volume (67 515 titres). Publier 4 350 daté d'aujourd'hui affirme un
        # échange qui n'a pas eu lieu.
        #
        # On retient donc la dernière bougie PORTANT UN VOLUME, et sa date. Le
        # cours rediffusé est conservé à part, pour que l'écart reste visible
        # plutôt que d'être arbitré en silence.
        _susp = _suspendu_maintenant(ticker)
        _prix_diffuse = None
        _reprise_constatee = False
        # ⚠️ UN REGISTRE NE SE PÉRIME PAS TOUT SEUL. La suspension de CMT était
        # déclarée à la main, et rien ne pouvait la lever sans qu'un humain
        # l'écrive. Le 16/09, le titre a recoté à 2 438 — le bulletin de
        # l'opérateur le montre — et le terminal a continué d'afficher 4 350
        # avec l'étiquette SUSPENDU, faute d'avoir été prévenu.
        #
        # Le marché, lui, sait toujours. Un ÉCHANGE RÉEL — un volume non nul
        # sur une séance postérieure au début de la suspension — contredit le
        # registre, et c'est le registre qui a tort.
        #
        # ⚠️ Le volume est le seul discriminant valable. Pendant deux mois la
        # source a diffusé 4 350 tous les jours À VOLUME NUL : un cours
        # rediffusé n'est pas une cotation, et s'y fier aurait « levé » la
        # suspension dès le lendemain de sa déclaration.
        if _susp and (vol or 0) > 0 and prix_asof and prix_asof > _susp["depuis"]:
            _reprise_constatee = True
            logger.warning(
                f"  {ticker}: LE MARCHÉ CONTREDIT LE REGISTRE — cotation du "
                f"{prix_asof} à {price} pour {vol} titre(s), alors que la "
                f"suspension du {_susp['depuis']} est toujours déclarée. "
                "Le cours coté est retenu ; mettre à jour SUSPENSIONS.")
            _susp = None
        if _susp:
            _df_s = _candles_cache.get(ticker)
            try:
                _reelles = [b for b in (_df_s.to_dict("records") if _df_s is not None else [])
                            if (b.get("v") or 0) > 0]
            except Exception:
                _reelles = []
            _ref = reference_suspendu(price, prix_asof, _reelles)
            if _ref["source"]:
                logger.info(f"  {ticker}: suspendu — référence ramenée à la "
                            f"dernière cotation réelle {_ref['price']} du "
                            f"{_ref['prix_asof']} (la source diffusait {price})")
                src_prix = _ref["source"]
                chg = 0.0
            elif _ref["prix_diffuse"] is not None:
                logger.info(f"  {ticker}: suspendu sans cotation connue — date "
                            f"du cours rediffusé ({prix_asof}) retirée")
            price, prix_asof = _ref["price"], _ref["prix_asof"]
            if _ref["prix_diffuse"] is not None:
                _prix_diffuse = _ref["prix_diffuse"]

        # ⚠️ R9 — TITRE NON COTÉ À LA SÉANCE DE RÉFÉRENCE (audit du 22/10/2026).
        #
        # Seize titres (source `candles`, `stale: true`) publiaient `chg: 0.0`
        # et une ouverture égale à la clôture, comme s'il s'agissait de
        # mesures : « 0,00 % » se lit « a coté à prix inchangé », ce que R9
        # interdit d'affirmer sans vérification. Le titre n'a pas coté à la
        # séance de référence : sa variation et son ouverture du jour
        # N'EXISTENT PAS, elles sont publiées `null` (« — » à l'écran). Le
        # volume, lui, est une vraie mesure — zéro titre échangé —, gardé à 0
        # et motivé par `_meta.motif_vol` (`volume_de_seance`, `motif_volume`).
        # `stale` n'en dépend pas : il est déjà vrai par la date du cours.
        if non_cote_a_la_seance(prix_asof, IDB_ASOF):
            chg = opn = None
        elif not opn:
            opn = round(price / (1 + chg / 100), 2) if chg else price

        rsi, ma20, ma50, h90, l90, isin_suspect = neutraliser_si_isin_suspect(
            ticker, price, rsi, ma20, ma50, h90, l90)

        # Reprise de cotation : les indicateurs d'avant ne décrivent plus ce
        # titre-ci. On les retire plutôt que de les afficher à côté d'un cours
        # qui n'a plus le même point de départ.
        _seances_depuis_reprise = reprise_trop_recente(
            ticker, _candles_cache.get(ticker))
        if _seances_depuis_reprise is not None:
            logger.warning(
                f"  {ticker}: reprise de cotation — seulement "
                f"{_seances_depuis_reprise} séance(s) depuis. Indicateurs "
                "techniques neutralisés et signal suspendu : ceux d'avant "
                "décrivent un autre régime de prix.")
            rsi = ma20 = ma50 = h90 = l90 = ma200 = None
            isin_suspect = True

        # 25/12/2026 : au-delà de ces 20 séances, une moyenne dont la fenêtre
        # remonte avant une référence remise à neuf reste absente (CMT, MA200).
        _bg_ma = _candles_cache.get(ticker)
        if _bg_ma is not None:
            from pipeline.score_bvc import moyennes_apres_reprise
            _bandes_a_part = ma20 is not None or _seances_depuis_reprise is not None
            ma20, ma50, ma200 = moyennes_apres_reprise(
                ticker, [{"d": str(d)[:10]} for d in _bg_ma["d"]], ma20, ma50, ma200)
            # Les bandes de Bollinger sont bâties sur ces vingt mêmes clôtures :
            # elles s'absentent avec la MA20, sur la fiche comme sur la courbe.
            if ma20 is None and _bandes_a_part:
                bb_upper = bb_mid = bb_lower = None

        # ⚠️ 06/11/2026 (lot 2) : plus de score technique v5.3
        # (`calc_score_tech`) ni de note composée. La note fondamentale
        # ci-dessous reste publiée (`note_fond`), avec ses composantes.
        # Score fondamental : fondamentaux.json en priorité, table statique en fallback
        #
        # ⚠️ La valorisation lit le PER sur douze mois PUBLIÉ (cours du jour ÷
        # BPA 12 mois des comptes), pas le `forward_per` saisi — décision du
        # 01/10/2026 (R8), voir `compute_fond_score`. Il dépend du cours, d'où
        # le calcul ici plutôt qu'au chargement.
        #
        # ⚠️ Lot 4 (02/10/2026) : PER sur douze mois, sinon PER de l'exercice
        # (les deux tirés des comptes) ; croissance lue seulement si elle vient
        # des comptes semestriels (BPA 12 mois établi). Aucune saisie.
        # ⚠️ Note de la grille ACTUELLE — publiée tant que la note par famille
        # est en mode comparaison (`bvc_config.NOTE_METIER_PUBLIEE` faux, 11/10).
        # La note par famille (`fond_score_sectoriel`) est calculée après la
        # boucle par `appliquer_note_sectorielle`, quand les cours des 80
        # titres sont connus (valorisations relatives aux pairs).
        _b = BPA_DATA.get(ticker) or {}
        _per_12m = _per(price, _b.get("bpa_12m")) if _b.get("bpa_12m") is not None else _per(price, _b.get("bpa"))
        # ⚠️ Le DÉTAIL est publié (`note_fond`) : composantes notées, poids,
        # mesure ou motif de chaque absence, couverture. Une note sans ses
        # composantes ne se vérifie pas (14/10/2026). Absente de
        # fondamentaux.json : rien de mesuré, pas de note — ni la table
        # figée, ni un 5,0.
        from pipeline.smart_money.fond_score import detail_fond_score as _dfs
        _note_fond = _dfs(ticker, None if ticker in _FOND_COMPUTED else {},
                          per_publie=_per_12m, croissance_sourcee=_b.get("bpa_12m") is not None)
        score_fond = _note_fond["note"]
        # Couverture APPLICABLE : une composante sans objet pour le métier
        # (dette/EBITDA d'une financière) ne compte pas comme manquante ; une
        # donnée indisponible, si (15/10/2026).
        _p_so = sum(c["poids"] for c in _note_fond["composantes"].values()
                    if c["note"] is None and "sans objet" in (c.get("motif") or ""))
        _note_fond["couverture_applicable"] = (round(_note_fond["couverture"] / (1 - _p_so), 4)
                                               if _p_so < 1 else None)
        _note_fond["motif"] = None if score_fond is not None else (
            f"composantes mesurées : {_note_fond['couverture']:.0%} du poids, sous le "
            f"seuil de 50 % — " + " ; ".join(
                f"{k} : {c['motif']}" for k, c in _note_fond["composantes"].items() if c["note"] is None))

        # Pilier technique illisible (peu liquide, fixing) : publié dans
        # `technique_neutralise`, lu par la règle A (`non_comparable`) et par
        # le pilier technique v2 (mode ombre). Il ne module plus aucune note
        # depuis le retrait de la v5.3 (06/11/2026).
        # ⚠️ Un titre SUSPENDU n'a pas de motif à publier : « aucune
        # chandelle » se lirait comme un défaut de données (relecture du 03/10).
        _tech_nf = None if _suspendu_maintenant(ticker) else (
            (motif_serie_courte(_series_courtes.get(ticker)) if _candles_cache.get(ticker) is None else None)
            or technique_non_fiable(_candles_cache.get(ticker)))

        # Objectifs (retirés le 01/10/2026, champs publiés à null) et alertes
        # calculées — affichées comme information, sans effet sur aucune note.
        _obj = _objectifs(ticker, price, fd)
        _alertes = detecter_alertes(_FOND_BRUT.get(ticker), rsi, ticker)

        info = TICKER_INFO.get(ticker, {})
        # La capitalisation est confrontée à prix × actions sourcées AVANT
        # d'être publiée. Une valeur refusée ne bloque que ce titre-ci.
        # ⚠️ LA CAPITALISATION PUBLIÉE HIER PASSE AVANT LA TABLE FIGÉE.
        #
        # C'était `lp.get("cap") or fd.get("cap")` : dès que la ligne vivante
        # disparaissait, on sautait par-dessus tout ce qu'on savait pour
        # retomber sur `FOND_DATA` — une table écrite en dur où Wafa Assurance
        # vaut 6 500 MDHS depuis toujours, contre 18 200 au marché.
        #
        # Le cas s'est présenté le 17/09 : la séance ayant été annulée, toutes
        # les lignes vivantes ont été écartées et la capitalisation de la moitié
        # de la cote est retombée sur la table. Les contrôles l'ont vu — quatre
        # tests ont rougi d'un coup — mais le défaut, lui, existait depuis
        # toujours : il suffisait que les sources soient muettes.
        #
        # `_ex_all` porte le data.json précédent. Une capitalisation publiée
        # hier est datée, vérifiée, et cohérente avec le cours d'hier.
        _cap_precedente = (_ex_all.get(ticker) or {}).get("cap")
        _cap_servie = lp.get("cap") or _cap_precedente or fd.get("cap")
        _cap_retenue, _cap_source = _capitalisation(
            ticker, price, _cap_servie, src_prix,
            cloture_veille=_cloture_precedente(_candles_cache.get(ticker),
                                               prix_asof or IDB_ASOF),
            temoin_du_jour=bool(lp.get("cap")))
        # ⚠️ ET LE CHAMP DIT D'OÙ ELLE VIENT. « servie » pour une valeur reprise
        # du fichier de la veille serait un mensonge par raccourci : elle a été
        # servie, mais hier. Un chiffre repris sans le dire est exactement ce
        # qu'on reproche à la table figée.
        if _cap_source == "servie" and not lp.get("cap") and _cap_precedente:
            _cap_source = "publiee_la_veille"
        # Arguments de `_meta_ticker`, gardés pour la rappeler au second passage
        # (`appliquer_note_sectorielle`) si la note fondamentale est incalculable.
        vol = volume_de_seance(vol, prix_asof, IDB_ASOF)
        _meta_args = (ticker, src_prix, prix_asof,
                      _candles_cache.get(ticker), isin_suspect)
        _meta_kw = dict(
            ratios_calcules=bool(
                ticker in BPA_DATA and BPA_DATA[ticker].get("bpa") and price > 0),
            # Même condition que le champ `div` publié plus bas.
            dividende_sur_piece=bool(
                ticker in BPA_DATA and BPA_DATA[ticker].get("div_dh") is not None
                and price > 0),
            chg=chg, vol=vol, prix_diffuse=_prix_diffuse,
            motif_vol=motif_volume(prix_asof, IDB_ASOF),
            cap_source=_cap_source,
            cap_servie=lp.get("cap"),
            # ⚠️ L'âge du relevé officiel se mesure à la DATE D'ANALYSE (22/10/2026).
            # Mesuré au cours retenu, il devenait négatif pour un titre non coté
            # dont le cours précède le relevé : SRM −8 j, NEJ −22 j au 21/10.
            cap_detail=_cap_detail(ticker, _cap_source, _cap_retenue, lp.get("cap"),
                                   date_analyse(), cours=price, reference=_reference),
            cliquet_volume=lp.get("cliquet_volume", False),
            seuils_conserves_du=lp.get("seuils_du") if _seuil_haut is not None else None,
            seuils_motif=motif_limites(_seuil_bas, _seuil_haut, src_prix, prix_asof,
                                       lp_asof, IDB_ASOF),
            seances_depuis_reprise=_seances_depuis_reprise)
        # Règle A (27/10/2026, accord R8) : titre très peu liquide, non comparable.
        _nc = non_comparable(_tech_nf)
        # Entrées du second passage (`appliquer_note_sectorielle`).
        passe1[ticker] = {"tech_nf": _tech_nf, "depuis_reprise": _seances_depuis_reprise,
                          "meta_args": _meta_args, "meta_kw": _meta_kw,
                          "non_comparable": _nc}
        tickers_out.append({
            "symbol": ticker,
            # ── Bloc _meta (spécification CLAUDE.md) ─────────────────────────
            # Sans lui, rien ne distingue à l'écran un cours coté ce jour d'une
            # valeur figée depuis des semaines dans static_fallback.json. Le
            # frontend doit supposer stale=true en son absence.
            # `ratios_calcules` : vrai quand `pe` et `div` sortent d'un
            # bénéfice réel (bpa.json) plutôt que de la table figée FOND_DATA.
            # C'est la même condition que celle qui gouverne les champs `pe` et
            # `div` juste en dessous — elle est écrite ici pour que la
            # provenance annoncée ne puisse pas diverger de la valeur publiée.
            "_meta": _meta_ticker(*_meta_args, **_meta_kw),
            # Code officiel BVC, pour l'affichage seulement. Nos symboles
            # internes sont la clé primaire d'ISIN_MAP, des chandelles et de
            # six ans de corpus WhatsApp : on ne les renomme pas. Mais un
            # investisseur marocain lit « SNA » comme Stokvis, pas comme
            # Sonasid — afficher notre code à l'écran désoriente face à
            # n'importe quelle autre source.
            "code_bvc": IDB_TICKER_MAP.get(ticker, ticker),
            # Rentabilité CALCULÉE sur comptes publiés (ratios_financiers.py),
            # datée et sourcée.
            "ratios_publies": (_FOND_BRUT.get(ticker) or {}).get("ratios_publies"),
            "name":   info.get("name", ticker),
            "sector": info.get("sector", ""),
            "price":  round(price, 2),
            # `None` quand le titre n'a pas coté à la séance de référence (R9,
            # 22/10/2026) : une variation qui n'a pas eu lieu n'est pas 0,00 %.
            "chg":    round(chg, 2) if chg is not None else None,
            "vol":    int(vol) if vol else 0,
            # ⚠️ Le montant RÉEL de la séance, en dirhams — voir la condition
            # de validité plus haut. `None` signifie « pas rapprochable », pas
            # « zéro échangé ».
            "echange_dh": round(echange_dh, 2) if echange_dh else None,
            "reference": round(_reference, 2) if _reference else None,
            # ⚠️ Seuils servis par CDG (`SeuilBas` / `SeuilHaut`), recopiés
            # tels quels. Leur SENS DÉPEND DE L'HEURE du relevé :
            #   · EN SÉANCE — bornes de RÉSERVATION, ±3 % GLISSANTS autour du
            #     dernier cours (d'où l'asymétrie d'un titre qui a déjà bougé :
            #     voir `fetch_all_cdg`, relevé du 25/09) ;
            #   · APRÈS LA CLÔTURE — ±10 % de la RÉFÉRENCE du jour, au pas de
            #     cotation près (mesuré sur le run du 22/10 à 00h12 UTC, séance
            #     du 21/10 : 60 titres à ±10 %/±9,9 %) ;
            #   · EXCEPTION — CDG sert ±6 % pour MGL et REB (même relevé ;
            #     OUL et REB au 29/09, voir `pipeline/briefing.py`) : la liste
            #     varie, d'où la lecture des seuils servis plutôt qu'un 10 % écrit.
            # Ni l'un ni l'autre n'est la règle R10 : le plafond journalier de
            # ±10 % est publié à part, dans `niveaux.bornes_seance`. La note ne
            # les lit pas ; le briefing s'en sert pour « au seuil de la séance ».
            "seuil_bas":  _seuil_bas,
            "seuil_haut": _seuil_haut,
            # `None` pour un titre non coté à la séance de référence (R9) :
            # recopier la clôture ferait croire à une séance sans amplitude.
            "open":   round(opn, 2) if opn is not None else None,
            "close":  round(price, 2),
            # ⚠️ LE PER AFFICHÉ EST CELUI DU DERNIER EXERCICE PUBLIÉ — 24/12/2026,
            # accord d'Abd Moutalib : cours ÷ bénéfice par action de l'exercice,
            # un résultat que la société a publié tel quel. Le PER sur douze mois
            # glissants (exercice + semestre − semestre précédent, 29/09/2026)
            # est notre addition : il reste publié en second, `pe_12m`.
            # `pe_base` dit toujours sur quelle période porte `pe`.
            # Capital augmenté en numéraire depuis : `pe` et `pe_12m` sont repris
            # sur les actions actuelles (`pipeline/per_capital_actuel.py`).
            #
            # ⚠️ UNE PERTE N'A PAS DE PER — 01/10/2026 : `_per` rend None sur un
            # BPA négatif, et rien ne vient prendre sa place (ni les douze mois,
            # ni une table figée).
            "pe":     _per(price, _bpa_affiche(BPA_DATA.get(ticker))[0]),
            "pe_annuel": _per(price, (BPA_DATA.get(ticker) or {}).get("bpa")),
            "pe_base": _bpa_affiche(BPA_DATA.get(ticker))[1],
            "pe_12m": _per(price, (BPA_DATA.get(ticker) or {}).get("bpa_12m")),
            "pe_12m_base": ("12 mois au " + BPA_DATA[ticker]["fin_12m"]
                            if (BPA_DATA.get(ticker) or {}).get("bpa_12m") is not None else None),
            "bpa":    BPA_DATA[ticker]["bpa"] if ticker in BPA_DATA else None,
            "bpa_12m": (BPA_DATA.get(ticker) or {}).get("bpa_12m"),
            # ⚠️ RÈGLE e — 20/10/2026 — IAS 33.19-20 et 33.64 : le PER ci-dessus
            # est cours ÷ BPA sur le nombre MOYEN PONDÉRÉ d'actions de la
            # période (`bvc_config.HISTORIQUE_ACTIONS`). La capitalisation ÷ le
            # résultat 12 mois, qui lit le nombre d'actions ACTUEL, s'affiche
            # en regard : les deux divergent quand le capital a varié (CIH, CDM).
            "pe_capitalisation": _per(_cap_retenue, (BPA_DATA.get(ticker) or {}).get("rnpg_12m")),
            "bpa_reserve": (BPA_DATA.get(ticker) or {}).get("reserve_bpa"),
            # ⚠️ EXCEPTION DÉCLARÉE À LA RÈGLE c — 09/11/2026. Le PER 12 mois
            # lit en principe le résultat PUBLIÉ. Un titre qui y déroge (RIS :
            # hors éléments non courants, plus-value de cession du Sofitel
            # Casablanca Tour Blanche) le DIT ici — base, formule, motif,
            # réserve, résultat publié en regard — et la fiche l'affiche.
            # None partout ailleurs (`pipeline/resultats_semestriels.py`).
            "pe_exception": (BPA_DATA.get(ticker) or {}).get("exception_regle_c"),
            # ⚠️ Le price-to-book vient désormais des FAITS SOURCÉS quand ils
            # existent, et vaut None sinon — jamais la constante de FOND_DATA.
            # Sur Alliances, la table annonçait 0,80 quand les comptes 2025
            # donnent 2,32 : le sens de l'information s'inversait. Publier un
            # nombre faux avec un avertissement est pire que ne rien publier,
            # parce que le lecteur retient le nombre.
            "pb":     _pb_sourcé(ticker, price),
            # ⚠️ ZÉRO N'EST PAS UNE ABSENCE. Le test était
            # `BPA_DATA[ticker].get("div_dh")` — une valeur, pas une présence.
            # En Python `0.0` est faux : un dividende de zéro, VÉRIFIÉ dans le
            # rapport annuel, retombait donc sur le rendement figé de FOND_DATA.
            # CMT publiait 0,5 % de rendement là où la société n'a rien versé
            # (« Dividende 0,00 dirhams », RFA 2025 p.79) — et neuf autres
            # titres avec elle. Signalé par l'audit externe du 09/09/2026.
            #
            # C'est la famille 9 d'ERRORS retournée : non plus combler une
            # absence, mais PRENDRE UNE VALEUR RÉELLE POUR UNE ABSENCE. Le
            # remède est le même — tester la présence, jamais la valeur.
            #
            # ⚠️ PLUS DE RENDEMENT FIGÉ — 02/10/2026, demande d'Abd Moutalib :
            # « les ratios de valorisation doivent être calculés sur le cours
            # actuel et suivre chaque changement du cours ». Sept titres (CIM,
            # ZLD, MGL, STR, SLM, INV, FNB) retombaient sur le rendement écrit
            # en dur dans FOND_DATA, qui ne bouge jamais avec le cours. Sans
            # dividende par action connu, le rendement est ABSENT, pas figé.
            "div":    (round(BPA_DATA[ticker]["div_dh"] / price * 100, 2)
                       if (ticker in BPA_DATA
                           and BPA_DATA[ticker].get("div_dh") is not None
                           and price > 0)
                       else None),
            "div_dh": BPA_DATA[ticker].get("div_dh") if ticker in BPA_DATA else None,
            # Capitalisation : celle d'IDBourse, calculée sur le cours du jour,
            # prime sur FOND_DATA — table codée en dur qui n'a suivi ni les
            # splits ni les corrections d'ISIN (Sonasid y valait 1 100 MDHS
            # pour une capitalisation réelle de 7 800).
            # ⚠️ Mais elle est confrontée à prix × actions sourcées avant d'être
            # publiée : voir `_capitalisation()`.
            "cap":    _cap_retenue,
            # ⚠️ RÈGLE g — 20/10/2026 — IAS 21.21 : comptes publiés dans une
            # autre monnaie (ENK : TND) → capitalisation convertie au taux
            # officiel (BCT) DU JOUR DU COURS, taux, date et source stockés ;
            # sans taux de ce jour, pas de conversion. None pour un titre en MAD.
            "cap_devise_comptes": _cap_en_devise(
                _cap_retenue, prix_asof, ((FAITS_DATA.get(ticker) or {}) if isinstance(FAITS_DATA.get(ticker), dict)
                                          else {}).get("devise"), _TAUX_MAD_TND),
            # ⚠️ None-safe, comme `ma200` juste en dessous. Un titre qui
            # reprend sa cotation n'a pas de plage 90 jours comparable à son
            # nouveau cours : la borne est ABSENTE, pas égale au prix.
            "h90":    round(h90, 2) if h90 is not None else None,
            "l90":    round(l90, 2) if l90 is not None else None,
            "ma200":  round(ma200, 2) if ma200 else None,
            "h52w":   round(h52w, 2) if h52w else None,
            "l52w":   round(l52w, 2) if l52w else None,
            "rsi":    rsi,
            "ma20":   ma20,
            "ma50":   ma50,
            # Indicateurs avancés
            "macd":        macd_val,
            "macd_signal": macd_sig,
            "macd_hist":   macd_hist,
            "bb_upper":    bb_upper,
            "bb_mid":      bb_mid,
            "bb_lower":    bb_lower,
            "stoch_k":     stoch_k,
            "stoch_d":     stoch_d,
            "obv":         obv_val,
            "adx":         adx_val,
            "adx_pdi":     pdi_val,
            "adx_mdi":     mdi_val,
            # ⚠️ 06/11/2026 — LA NOTE v5.3 N'EST PLUS PUBLIÉE (lot 2, décision
            # d'Abd Moutalib : « l'ancien scoring doit disparaître »). `v53`,
            # `score_version`, `score_tech` et `score_fond` sortent du flux ;
            # le score publié est le Score BVC (`score_bvc`, annexé plus bas).
            # La note fondamentale reste publiée avec ses composantes.
            # Garde-fou : tests/test_retrait_v53.py.
            "note_fond":  _note_fond,
            # Pourquoi le technique pèse zéro sur ce titre, s'il pèse zéro.
            "technique_neutralise": _tech_nf,
            # ⚠️ 06/11/2026 : plus de `sig`, `verdict_plafonne`, `setup`,
            # `bonus` ni `poids`. Ce que le signal disait d'un titre suspendu,
            # en reprise ou sans données se lit dans `_meta` (`suspendu`,
            # `reprise_recente`, `confidence`), que le terminal affiche.
            # Alerte variation extrême (≥ ±8% approche limite BVC ±10%)
            "chg_alert": chg is not None and abs(round(chg, 2)) >= 8.0,
            # Fondamentaux
            **_obj,
            # ⚠️ `flags` compte désormais les alertes CALCULÉES et expliquées
            # (`alertes`), plus la table figée ; None = non évaluable.
            "alertes": _alertes,
            "flags":  len(_alertes["liste"]) if _alertes["evaluable"] else None,
        })
        # `_meta.non_comparable` : {motif, montant_median_dh, seuil}, posé SI ET
        # SEULEMENT SI `non_comparable_publie` le rend (condition de liquidité).
        _poser_non_comparable(tickers_out[-1], non_comparable_publie(
            ticker, _nc, _seances_depuis_reprise))

        # (le journal « ✓ » est écrit par `appliquer_note_sectorielle`, une fois
        # la note de la famille connue.)

    # 4b. Note fondamentale PAR FAMILLE — MODE COMPARAISON (11/10/2026).
    #
    # Calculée et publiée à côté (`note_fond_metier`) ; la confiance publiée
    # reste celle de la grille actuelle tant que `bvc_config.NOTE_METIER_PUBLIEE`
    # est faux. Décision d'Abd Moutalib du
    # 10/10/2026 (R8 assoupli sur le CONTENU, pas sur les poids), corrections
    # exigées le 11/10 avant toute bascule.
    note_metier_du_run(tickers_out, passe1, fondamentaux=_FOND_BRUT, bpa=BPA_DATA, faits=FAITS_DATA,
                       ex_all=_ex_all)

    # 5. Construction data.json
    output = {
        # ⚠️ L'offset +01:00 était écrit en dur sur un `datetime.now()` naïf.
        # Les runners GitHub sont en UTC : l'heure produite était donc celle
        # d'UTC, étiquetée Casablanca — soit une heure de retard affichée en
        # permanence dans l'en-tête du terminal. Le message de commit, lui,
        # utilise `TZ=Africa/Casablanca date` et donnait l'heure juste : d'où
        # un data.json marqué 11h31 dans un commit intitulé 12h31.
        "updated": datetime.now(_tz_maroc()).strftime("%Y-%m-%dT%H:%M:%S%z"),
        # ⚠️ La date RÉELLEMENT utilisée pour les décisions datées (suspensions).
        # Écrite dans le fichier produit, et non seulement dans un manifeste :
        # un dossier peut se tromper, le fichier ne peut pas.
        "date_analyse": date_analyse(),
        "source":  "sociétés de bourse agréées / IDBourse",
        "market_status": mkt_status,
        "masi": {
            "value":      masi["value"],
            "change_pct": masi["chg"],
            "asof":       masi.get("asof"),
            "stale":      masi.get("stale", True),
            **masi_veille(masi.get("asof"), masi.get("value")),
            # ⚠️ LA LARGEUR DE MARCHÉ — publiée le 25/09/2026.
            #
            # Un indice peut monter porté par trois grosses capitalisations
            # pendant que le marché recule. La variation seule ne le dit pas.
            # Au 24/09 : 16 hausses contre 42 baisses sur 68 valeurs — le MASI
            # perdait 0,95 %, mais deux titres sur trois reculaient.
            #
            # Collectée depuis le 24/09 et restée invisible : elle était dans
            # `marche_history.json`, que le terminal ne lit pas. Une donnée
            # calculée qu'on n'affiche pas ne sert à personne.
            **(lambda e: {} if not e else {
                "largeur": e.get("largeur"),
                "hausses": e.get("hausses"),
                "baisses": e.get("baisses"),
                "inchanges": e.get("inchanges"),
                "valeurs_traitees": e.get("valeurs_traitees"),
                # ⚠️ LE VOLUME GLOBAL DE LA SÉANCE — publié le 25/09/2026.
                #
                # Il était collecté par `marche_history` depuis le 24/09 et le
                # bloc `masi` n'en portait AUCUN champ. Le terminal affichait
                # donc la variation de l'indice sans jamais dire sur combien
                # d'échanges elle s'était faite — or 181 M DH et 400 M DH ne
                # décrivent pas la même séance, à variation identique.
                #
                # Trois champs, parce qu'ils ne disent pas la même chose :
                #   volume_mad      la contrepartie en DIRHAMS
                #   titres_echanges le nombre de TITRES
                #   transactions    le nombre d'OPÉRATIONS
                # Le rapport des deux derniers donne la taille moyenne d'une
                # transaction — une séance de 2 293 opérations pour 568 414
                # titres n'est pas une séance de 50 blocs.
                "volume_mad": e.get("volume_mad"),
                # ⚠️ 17/11/2026 : la part de ce volume échangée sur des titres
                # que notre registre ne connaît pas (introduction en bourse).
                "volume_hors_registre_dh": e.get("volume_hors_registre_dh"),
                "hors_registre": e.get("hors_registre"),
                "titres_echanges": e.get("titres_echanges"),
                "transactions": e.get("transactions"),
                # Vrai quand la source compte des transactions sans servir
                # volume ni largeur (premières minutes de séance) : les champs
                # ci-dessus valent alors None, jamais 0 (marche_history.extraire).
                "synthese_partielle": bool(e.get("synthese_partielle")),
                # ⚠️ Le YTD que le WeightEngine croyait incalculable.
                # RECALCULÉ depuis la clôture et l'ancrage du 31/12 : le champ
                # tout fait de la source décrit la veille (cf. `_ytd()`).
                "ytd_pct": e.get("ytd_pct"),
                # Renseigné quand la base annuelle de la source n'est pas notre
                # clôture de fin décembre : la case reste vide (01/01/2027).
                "ytd_motif": e.get("ytd_motif"),
            })(_etat_marche(masi.get("asof"))),
        },
        # ⚠️ LE MASI 20 — ajouté le 25/09/2026, à côté du MASI et non à sa
        # place. Le MASI est pondéré par les capitalisations ; le MASI 20 ne
        # contient QUE les vingt premières. Les comparer sépare ce que fait le
        # haut de la cote de ce que fait le marché — au 25/09, −13,0 % contre
        # −5,2 % sur l'année, près de huit points d'écart.
        # `None` si la collecte échoue : c'est un complément, pas une
        # dépendance, et le bulletin se publie sans lui.
        "masi20": fetch_masi20(),
        "tickers": tickers_out,
    }

    # ⚠️ NOUVEAU PILIER TECHNIQUE EN MODE OMBRE — 03/10/2026.
    # Calculé et publié À CÔTÉ de l'ancien, il n'entre PAS dans la note : on
    # l'observe sur des séances que personne n'a encore vues avant de proposer
    # de remplacer l'ancien (R8). Recette et mesure :
    # `pipeline/technical/score_v2.py`, `pipeline/calibrage_score_v2.py`.
    # Un échec ici ne doit jamais emporter la publication.
    try:
        from technical.score_v2 import scores_cote as _v2_cote
        _masi_h = json.loads((Path(__file__).parent / "pipeline" / "masi_history.json")
                             .read_text(encoding="utf-8")).get("seances", {})
        _liq = {x["symbol"] for x in tickers_out if not x.get("technique_neutralise")}
        _v2 = _v2_cote({x["symbol"]: _candles_cache.get(x["symbol"]) for x in tickers_out},
                       _masi_h, _liq)
        output["regime_technique"] = {**_v2["regime"],
                                      "_statut": "mode ombre — n'entre pas dans la note"}
        for x in tickers_out:
            _s = _v2["titres"].get(x["symbol"])
            x["score_tech_v2"] = None if _s is None else {
                k: _s[k] for k in ("score", "cassure_recente", "surachat_recent",
                                   "pullback", "rang_mom120", "date")}
        logger.info(f"  🌑 pilier technique v2 (ombre) : régime "
                    f"{'en tendance' if _v2['regime']['tendance'] else 'hors tendance'}, "
                    f"{sum(1 for x in tickers_out if x.get('score_tech_v2'))} titres notés")
    except Exception as _e:
        logger.warning(f"  🌑 pilier technique v2 (ombre) non calculé ({_e})")

    # MESURES DE RISQUE PAR TITRE — 14/10/2026, `pipeline/risque.py`.
    #
    # ⚠️ DESCRIPTIVES, HORS NOTE (R8). Calculées APRÈS la note, le signal et
    # la confiance, et rien en aval ne les lit : volatilité, bêta, perte
    # maximale, VaR/CVaR et liquidité, chacune avec son effectif et sa
    # période. Uniquement nos chandelles et l'historique du MASI.
    #
    # ⚠️ Pendant la séance, la bougie du jour est provisoire : la fenêtre
    # s'arrête à la dernière séance CLOSE. Le run de 15h45 et le filet de 18h
    # y font entrer la séance du jour.
    try:
        from pipeline.risque import mesurer_cote as _risque_cote
        _masi_r = json.loads((Path(__file__).parent / "pipeline" / "masi_history.json")
                             .read_text(encoding="utf-8")).get("seances", {})
        _jusqu_r = None
        if mkt_status == "OPEN":
            _jusqu_r = (datetime.now(_tz_maroc()).date() - timedelta(days=1)).isoformat()
        _series_r = {**_series_courtes,
                     **{s: df.to_dict("records") for s, df in _candles_cache.items()
                        if df is not None}}
        _risques = _risque_cote(_series_r, _masi_r, [x["symbol"] for x in tickers_out],
                                jusqu_au=_jusqu_r, suspendu_le=date_analyse())
        for x in tickers_out:
            x["risque"] = _risques.get(x["symbol"])
        _mes = sum(1 for r in _risques.values()
                   if r and r["volatilite"]["valeur"] is not None)
        logger.info(f"  📐 risque mesuré : {_mes}/{len(_risques)} titres sur un an "
                    f"(au {next(iter(_risques.values()), {}).get('asof')})")
    except Exception as _e:                               # noqa: BLE001
        logger.warning(f"  📐 mesures de risque non calculées ({_e})")

    # SÉANCES ÉCHANGÉES SUR LES 60 DERNIÈRES (29/12/2026), dites en tête du bloc
    # technique de la fiche. Descriptif : aucun score ne lit `echanges_60`.
    try:
        from pipeline.risque import calendrier_seances as _cal_ech
        from pipeline.technique_fiable import echanges_recents
        _series_e = {**_series_courtes,
                     **{s: df.to_dict("records") for s, df in _candles_cache.items()
                        if df is not None}}
        # En séance, la journée en cours ne compte pas encore comme manquée.
        _veille_e = ((datetime.now(_tz_maroc()).date() - timedelta(days=1)).isoformat()
                     if mkt_status == "OPEN" else "9999-12-31")
        _cal_e = [d for d in _cal_ech(_series_e) if d <= _veille_e]
        for x in tickers_out:
            x["echanges_60"] = echanges_recents(_series_e.get(x["symbol"]), _cal_e)
    except Exception as _e:                               # noqa: BLE001
        logger.warning(f"  séances échangées non publiées ({_e})")

    # OBV SUR 20 SÉANCES ET VOLUMES ÉCARTÉS (29/12/2026, lot 3). Le graphique ne
    # dessine pas un volume d'avant `volumes_ecartes.avant`. Descriptif : aucun
    # score ne lit ces deux champs. Un titre suspendu s'arrête à sa dernière bougie.
    try:
        from pipeline.risque import calendrier_seances as _cal_obv
        from pipeline.volumes_lisibles import obv_recent, volumes_ecartes
        _series_o = {**_series_courtes,
                     **{s: df.to_dict("records") for s, df in _candles_cache.items()
                        if df is not None}}
        _cal_o = _cal_obv(_series_o)
        for x in tickers_out:
            _b = _series_o.get(x["symbol"]) or []
            _fin = (str(_b[-1]["d"])[:10] if _b and (x.get("_meta") or {}).get("suspendu")
                    else "9999-12-31")
            x["volumes_ecartes"] = volumes_ecartes(x["symbol"], _b)
            x["obv_20"] = obv_recent(x["symbol"], _b, [d for d in _cal_o if d <= _fin],
                                     x["volumes_ecartes"])
    except Exception as _e:                               # noqa: BLE001
        logger.warning(f"  OBV sur 20 séances non publié ({_e})")

    # SÉANCES DE SUSPENSION, POUR LE GRAPHIQUE — 03/11/2026, demande d'Abd
    # Moutalib. Le registre `SUSPENSIONS`, avec les séances où le MARCHÉ a coté
    # pendant chaque période (calendrier déduit de toutes les chandelles). Le
    # terminal les marque sur l'axe du temps ; aucune bougie n'est écrite (R11).
    # Descriptif : rien en aval ne le lit, ni la note ni le signal.
    try:
        from pipeline.risque import calendrier_seances as _cal_seances
        from pipeline.seance import suspensions_publiees as _susp_pub
        _cal_s = _cal_seances({s: df.to_dict("records") for s, df in _candles_cache.items()
                               if df is not None})
        for x in tickers_out:
            _periodes_s = SUSPENSIONS.get(x["symbol"])
            if not _periodes_s:
                continue
            _df = _candles_cache.get(x["symbol"])
            _prem = (str(min(_df["d"]))[:10] if _df is not None and len(_df) else "9999-12-31")
            x.setdefault("_meta", {})["suspensions"] = _susp_pub(
                _periodes_s, _cal_s, premiere=_prem, jusqu_au=date_analyse())
    except Exception as _e:                               # noqa: BLE001
        logger.warning(f"  séances de suspension non publiées ({_e})")

    # SCORE DESCRIPTIF (référentiel BVC Nour) — MODE FANTÔME, 28/10/2026.
    #
    # ⚠️ PUBLIÉ À CÔTÉ, JAMAIS DANS LA NOTE (R8). Décision d'Abd Moutalib du
    # 28/10 : étape 1 = construire le référentiel de Nour dans notre moteur et
    # mesurer ses fréquences ; la bascule viendra après, sur accord et sur
    # preuves. Calculé APRÈS `confidence` et le classement, et rien en aval ne
    # le lit : ces champs sont identiques avec ou sans ce bloc
    # (essai à blanc jumeau, voir `pipeline/score_descriptif.py`).
    # Un échec ici ne doit jamais emporter la publication.
    # ⚠️ 17/11/2026 — LES SCORES LISENT LA SÉRIE ENTIÈRE, MÊME COURTE. Le cache
    # `_candles_cache` écarte les séries de moins de 20 bougies (OBV / ADX) ;
    # JET ENERGY, introduite le 16/11, en a une. Le score se calculait alors
    # sans aucune bougie (« cours en désaccord avec la dernière clôture ») et
    # le contrôle, qui relit le fichier, trouvait un autre résultat. Même
    # série des deux côtés : `_series_courtes`, quand le cache ne l'a pas.
    def _bougies_du_score(s):
        return _serie_entiere(s, _candles_cache, _series_courtes)

    # Lot 2, 19/12/2026 (Ennakl) : PER, P/B et ROE dans la monnaie des comptes
    # (TND), au taux BCT daté (règle g, option 2). Champ `ratios_devise`,
    # placé AVANT le score : il en lit le ROE depuis le 26/12/2026 (accord R8).
    # Non bloquant, signalé avec sa pile.
    try:
        from pipeline.ratios_devise import ratios_en_devise as _rdev
        _n_dev = 0
        for _x in tickers_out:
            if isinstance(_x.get("cap_devise_comptes"), dict):
                _x["ratios_devise"] = _rdev(_x["symbol"], _x["cap_devise_comptes"])
                _n_dev += bool((_x["ratios_devise"] or {}).get("ratios"))
        logger.info(f"fiche : ratios en devise des comptes calculés pour {_n_dev} titre(s)")
    except Exception as _e:                               # noqa: BLE001
        logger.exception(f"fiche : ratios en devise non publiés ({_e})")

    try:
        from pipeline.score_descriptif import annexer as _sd_annexer
        _sd = _sd_annexer(
            tickers_out,
            _bougies_du_score)
        logger.info(f"  👻 score descriptif (fantôme) : "
                    f"{sum(1 for v in _sd.values() if v['valeur'] is not None)} valeurs, "
                    f"{sum(1 for v in _sd.values() if v['etat'] == 'PARTIEL')} partiels, "
                    f"{sum(1 for v in _sd.values() if v['etat'] == 'NON_CALCULABLE')} non calculables")
    except Exception as _e:                               # noqa: BLE001
        logger.exception(f"  👻 score descriptif non calculé ({_e})")

    # SCORE BVC UNIQUE (Nour + Boursenews) — MODE FANTÔME, 03/11/2026, demandé
    # par Abd Moutalib ; toute bascule de la note ou du signal attend la mesure
    # et son accord explicite (R8). Même garde que ci-dessus : aucun autre champ lu en écriture.
    try:
        from pipeline.score_bvc import annexer_bvc as _bvc_annexer
        _sb = _bvc_annexer(
            tickers_out,
            _bougies_du_score)
        logger.info(f"  👻 score BVC (fantôme) : "
                    f"{sum(1 for v in _sb.values() if v['valeur'] is not None)} valeurs")
    except Exception as _e:                               # noqa: BLE001
        logger.exception(f"  👻 score BVC non calculé ({_e})")

    # ⚠️ 17/11/2026 — SCORE DE LA SEMAINE, décision d'Abd Moutalib : « les
    # mouvements pendant une journée ne laissent pas une bonne lecture du
    # score ». `score_bvc` devient le Score BVC de la DERNIÈRE SEMAINE CLOSE
    # (même formule, chandelles arrêtées à sa dernière séance) ; le score du
    # jour reste publié sous `score_bvc_jour` (journal des scores, mesure).
    # Vérifié : au 13/11, 64/64 titres cotés ce jour-là retrouvent exactement
    # le score publié le 13/11 au soir.
    try:
        from pipeline.score_bvc import annexer_bvc_semaine, fin_de_semaine_close, seances_du_marche
        _seances = seances_du_marche(_bougies_du_score(_t["symbol"]) for _t in tickers_out)
        _ici = datetime.now(_tz_maroc())
        _fin_sem = fin_de_semaine_close(_seances, _ici.date().isoformat(), _ici.hour * 100 + _ici.minute)
        _sem = annexer_bvc_semaine(tickers_out, _bougies_du_score, _fin_sem)
        logger.info(f"  score BVC de la semaine close le {_fin_sem} : "
                    f"{sum(1 for v in _sem.values() if v['valeur'] is not None)} valeurs")
    except Exception as _e:                               # noqa: BLE001
        logger.exception(f"  score BVC de la semaine non calculé ({_e}) — score du jour conservé")

    # ⚠️ LE FLUX SE CONTRÔLE LUI-MÊME — ajouté le 24/09/2026.
    #
    # « Un score qui ne se vérifie pas lui-même ne peut pas être calibré. » La
    # remarque vient d'une lecture extérieure du terminal ; elle est juste, et
    # elle était réparable en une passe.
    #
    # Ce relevé ne juge pas si un chiffre est VRAI — c'est le rôle du
    # recoupement au bulletin, qui compare à l'extérieur. Il juge si les
    # chiffres publiés peuvent COEXISTER : une série peut être entièrement
    # fausse et parfaitement cohérente, l'inverse jamais.
    #
    # ⚠️ Il ne bloque pas la publication. Un contrôle qui arrêterait le bulletin
    # du matin à la première anomalie nouvelle coûterait plus qu'il ne protège ;
    # c'est un test dédié qui décide ce qui empêche de publier.
    # ⚠️ COMMENT NOS CHIFFRES SONT CALCULÉS — ajouté le 24/09/2026.
    #
    # Un recoupement avec une source extérieure a donné, sur la moyenne 20
    # séances d'un titre, 414,49 contre 416,22. Ni l'un ni l'autre n'était
    # faux : elle EXCLUT la séance du jour de sa moyenne, nous l'incluons.
    # L'écart valait 1,73 DH et il a fallu le chercher.
    #
    #     nos 20 dernières clôtures        414,49
    #     les 20 clôtures SANS le jour     416,21  ← la source disait 416,22
    #
    # Un centime. Deux conventions, toutes deux légitimes, et aucune écrite
    # nulle part. Tant qu'elle ne l'est pas, chaque comparaison extérieure
    # produit un écart inexplicable — et un écart inexplicable finit par être
    # attribué à une erreur de données, ce qui fait chercher au mauvais
    # endroit.
    #
    # Ce bloc ne change aucun calcul. Il dit lequel est fait.
    output["_conventions"] = {
        "moyennes_mobiles": (
            "moyenne arithmétique des N DERNIÈRES clôtures, séance du jour "
            "INCLUSE. Rendue absente tant que N séances ne sont pas "
            "disponibles — jamais une moyenne sur ce qu'on a."),
        "rsi": "RSI(14) de Wilder, amorçage par moyenne arithmétique.",
        "macd": "MACD(12, 26, 9) sur moyennes exponentielles.",
        "bollinger": ("moyenne des 20 dernières clôtures ± 2 écarts-types, écart-type "
                      "divisé par 20 (population) : la même formule que le graphique."),
        "stochastique": "%K(14) et %D(3) sur les extrêmes de la fenêtre.",
        "adx": "ADX(14) de Wilder — mesure la FORCE d'une tendance, pas son "
               "sens. Sous 20, il n'y a pas de tendance à suivre.",
        "seances_retenues": (
            "les séances réellement cotées. Sont exclues : les jours où la "
            "Bourse n'a pas ouvert (registre SEANCES_SANS_COTATION) et les "
            "séances annulées par l'opérateur (SEANCES_ANNULEES). Une fenêtre "
            "de 20 séances ne couvre donc pas 20 jours calendaires."),
        "volume": (
            "un NOMBRE DE TITRES, jamais un montant en dirhams. Les séries "
            "recoupées à l'export de l'opérateur portent sa colonne « Titres "
            "Échangés » ; voir datasets/historiques_importes/."),
        "risque": (
            "bloc `risque` de chaque titre, hors note (pipeline/risque.py). "
            "Fenêtre : les 250 dernières séances CLOSES du marché (120 pour la "
            "liquidité). Rendement = clôture échangée / clôture échangée "
            "précédente − 1 ; bougies à volume nul exclues, saut > 10 % exclu "
            "et compté (R10). Volatilité = écart-type (n−1) × √250. Bêta et "
            "corrélation sur les intervalles où le MASI est connu aux deux "
            "bornes, sans interpolation. VaR 95 % = la ⌈5 % × n⌉-ième pire "
            "perte ; CVaR = moyenne de ces pertes. Séance sans échange : séance "
            "réelle du marché (≥ 20 titres échangés) sans échange sur le titre "
            "— jamais un férié ni un week-end. Moins de 120 observations : null, "
            "avec le motif."),
        # ⚠️ LA CONVENTION QUI FERA DIVERGER TOUT RECOUPEMENT EXTÉRIEUR.
        #
        # Précisée par Abd Moutalib le 25/09/2026, et vérifiée : l'opérateur
        # ne publie la performance annuelle de l'indice QU'À LA SÉANCE
        # SUIVANTE. Le champ `VariationAnneeP` servi le 25/09 vaut −5,19 %,
        # qui est le rapport de la clôture du 24/09 à la base du 31/12.
        #
        # ⚠️ IL RECALCULE, IL N'ADDITIONNE PAS — l'écart tranche entre les
        # deux méthodes :
        #     somme des variations : −4,27 + (−0,95) = −5,22 %
        #     rapport à la base    : 17869,0571 / 18846,3502 − 1 = −5,1856 %
        #     effectivement servi  : −5,19 %          ← le rapport
        #
        # NOUS PUBLIONS LA PERFORMANCE DE LA CLÔTURE AFFICHÉE, pas celle de
        # la veille : le terminal montre le MASI à 17 869,06 et doit montrer
        # à côté le YTD de CE cours-là. Afficher −4,27 % en face de
        # 17 869,06 accolerait un prix et la performance d'un autre prix.
        #
        # Les deux sont dans le flux : `masi.ytd_pct` est le nôtre,
        # `ytd_pct_source_veille` celui de l'opérateur. Un recoupement qui
        # trouve un écart d'une séance a donc de quoi le constater au lieu
        # de le prendre pour une erreur.
        "ytd_indice": (
            "performance de l'indice depuis la clôture du 31 décembre, "
            "calculée sur la CLÔTURE QUE NOUS AFFICHONS. ⚠️ L'opérateur, lui, "
            "ne publie cette performance qu'à la séance SUIVANTE : son champ "
            "décrit toujours la veille. Les deux figurent dans le flux — "
            "`masi.ytd_pct` (le nôtre) et `ytd_pct_source_veille` (le sien) — "
            "pour qu'un écart d'une séance se constate au lieu de passer pour "
            "une erreur. Il recalcule depuis la base annuelle, il n'additionne "
            "pas les variations : sur la séance du 24/09, la somme donnerait "
            "−5,22 % contre −5,19 % réellement servis."),
        "_pourquoi": (
            "Publié pour qu'un recoupement extérieur compare ce qui est "
            "comparable. Un écart de convention pris pour un écart de donnée "
            "fait chercher au mauvais endroit."),
    }

    # ⚠️ 19/11/2026 (audit Manus) : « Dividende inconnu : aucun versement relevé
    # sur pièce » était faux pour ENK, dont le calendrier de la Bourse porte un
    # détachement de 2,81 le 06/07/2026. Un rendement absent dit désormais ce
    # que le registre sait.
    try:
        _f_div = Path(__file__).parent / "datasets" / "dividendes_bvc.json"
        if _f_div.exists():
            motifs_dividende(tickers_out, json.loads(_f_div.read_text(encoding="utf-8")).get("dividendes") or {},
                             date_analyse())
    except Exception as _e:                               # noqa: BLE001
        logger.warning(f"motifs de dividende non écrits ({_e})")

    # 26/12/2026 (accord d'Abd Moutalib) : après une augmentation de capital, le
    # PER se calcule sur les actions d'aujourd'hui. AVANT le rang sectoriel, qui
    # lit `pe`. Le Score BVC ne lit pas le PER (R8).
    try:
        from pipeline.per_capital_actuel import appliquer as _pca
        _n = _pca(tickers_out, date_analyse(), HISTORIQUE_ACTIONS, BPA_DATA)
        logger.info(f"PER : {_n} titres calculés sur leur nombre d'actions actuel")
    except Exception as _e:                               # noqa: BLE001
        logger.exception(f"fiche : PER au capital actuel non publié ({_e})")

    # ⚠️ UN RATIO NE VEUT RIEN DIRE SEUL — ajouté le 24/09/2026.
    #
    # « Un P/B de 2,16 n'a pas le même sens dans l'immobilier que dans les
    # télécoms. » Une banque à 1,2 de price-to-book est chère, un éditeur de
    # logiciels à 1,2 est bradé — et personne ne fait cette comparaison de tête
    # sur quatre-vingts titres.
    #
    # ⚠️ Le rang N'ENTRE PAS dans le score (R8). C'est une lecture posée à côté
    # du chiffre, pas dedans : l'y faire entrer déplacerait la note de tous les
    # titres, ce qui exige un backtesting et un accord explicite.
    try:
        from pipeline.rang_sectoriel import rangs as _rangs, resume as _resume
        _r = _rangs(tickers_out)
        for _t in tickers_out:
            _e = _r.get(_t.get("symbol"))
            if _e:
                _t["rang_secteur"] = _e
        output["rang_sectoriel"] = _resume(_r, tickers_out)
        logger.info(f"rang sectoriel : {len(_r)}/{len(tickers_out)} titres situés "
                    f"dans leur secteur")
    except Exception as _e:
        logger.warning(f"rang sectoriel : indisponible ({_e})")

    # ⚠️ « 99 JOURS », OUI — MAIS PAR RAPPORT À QUOI ? — 25/09/2026.
    #
    # Le terminal affichait l'âge des fondamentaux et s'arrêtait là. Un âge
    # sans point de comparaison : quatre-vingt-dix-neuf jours, est-ce grave ?
    # On ne peut pas le dire tant qu'on ignore si la société a publié
    # entre-temps.
    #
    # Relevé du 25/09 : DIX-SEPT SOCIÉTÉS ont déposé leurs comptes du premier
    # semestre 2026 entre le 7 et le 24 septembre, et ces dépôts étaient DÉJÀ
    # dans notre collecte d'actualités depuis des jours.
    #
    # ⚠️ Ce bloc ne lit PAS les chiffres des rapports. Il dit QUE des comptes
    # plus récents existent, QUAND ils ont été déposés et OÙ les lire. Les
    # extraire est un chantier distinct : mal fait, il produirait des chiffres
    # faux là où il n'y en avait aucun.
    #
    # ⚠️ N'entre dans aucun score (R8) : c'est un avertissement de fraîcheur.
    try:
        from pipeline.fondamentaux_frais import par_ticker as _frais, resume as _res_frais
        _articles = []
        try:
            _articles = (json.loads(
                (Path(__file__).parent / "news.json").read_text(encoding="utf-8"))
                .get("articles") or [])
        except Exception:                                 # noqa: BLE001
            _articles = []
        # ⚠️ 29/09/2026 : la liste des dépôts du régulateur, lue directement.
        # Non bloquant : sans réseau, on garde ce que le cache a déjà vu.
        _depots_ammc = {}
        try:
            from pipeline.depots_ammc import depots_par_ticker as _ammc_par_ticker
            _entrees = _entrees_depots_ammc()
            _depots_ammc = _ammc_par_ticker(_entrees)
            logger.info(f"dépôts AMMC : {len(_entrees)} entrées, "
                        f"{len(_depots_ammc)} titres avec un dépôt de résultats")
        except Exception as _ee:                          # noqa: BLE001
            logger.warning(f"dépôts AMMC : indisponibles ({_ee})")
        _integres = {}
        try:
            _integres = {k: v.get("url") for k, v in json.loads(
                (Path(__file__).parent / "datasets" / "resultats_s1_2026.json")
                .read_text(encoding="utf-8")).get("titres", {}).items()}
        except Exception as _ee:                          # noqa: BLE001
            logger.warning(f"dépôts intégrés illisibles ({_ee})")
        _r = _frais(tickers_out, _articles, _depots_ammc, _integres)
        for _t in tickers_out:
            _e = _r.get(_t.get("symbol"))
            if _e:
                _t.setdefault("_meta", {})["comptes_plus_recents"] = _e
        output["fondamentaux_frais"] = _res_frais(_r, tickers_out)
        logger.info(f"fraîcheur des fondamentaux : {len(_r)} société(s) ont "
                    f"publié des comptes postérieurs à nos chiffres")
    except Exception as _e:                               # noqa: BLE001
        logger.warning(f"fraîcheur des fondamentaux : indisponible ({_e})")

    # ⚠️ LES NIVEAUX, EN DISTINGUANT LE FAIT DE LA CONVENTION — 25/09/2026.
    #
    # Un briefing extérieur écrit « SGTM : 620 = pivot ; 635-645 = pullback
    # digéré ». Les chiffres sont peut-être justes ; rien ne dit d'où ils
    # viennent. Le lecteur ne peut ni les reproduire ni les contester.
    #
    # Ici chaque niveau porte sa méthode, et deux familles sont SÉPARÉES :
    #   · faits       — bornes réglementaires du groupe de cotation (R10), extrêmes réellement
    #                   atteints, moyennes réellement calculées ;
    #   · conventions — points pivots, de l'arithmétique sur une séance.
    #
    # ⚠️ La borne réglementaire est le niveau le plus sûr de tous, et personne
    # ne le publie comme tel : le cours de demain est borné PAR LA LOI, pas
    # par une opinion.
    #
    # ⚠️ Aucun n'entre dans le score (R8), et aucun ne dit quoi faire.
    try:
        from pipeline.niveaux import composer as _niv, derniere_seance_close as _close
        _ouvert, _auj = mkt_status == "OPEN", datetime.now(_tz_maroc()).date().isoformat()
        _n_ok = 0
        for _t in tickers_out:
            # ⚠️ La série du passage, pas le fichier : il n'a pas encore la séance du
            # jour, et les pivots du soir restaient ceux d'un passage plus tôt.
            _v = _niv(_t, _close(_bougies_du_score(_t.get("symbol")), _auj, _ouvert), _ouvert)
            if _v:
                _t["niveaux"] = _v
                _n_ok += 1
        logger.info(f"niveaux : {_n_ok}/{len(tickers_out)} titres")
    except Exception as _e:                               # noqa: BLE001
        logger.warning(f"niveaux : indisponibles ({_e})")

    # FICHE : « DERNIER SEMESTRE » ET « À SAVOIR » — 09/11/2026, demande d'Abd
    # Moutalib. Range pour la fiche ce qui est DÉJÀ relevé sur pièce : le
    # tableau S1 2026 / S1 2025 (datasets/resultats_s1_2026.json, avec sources
    # et réserves du relevé) et les faits datés des registres de bvc_config.py.
    # ⚠️ DESCRIPTIF (R8) : posé après la note, la confiance, le score et le rang
    # sectoriel ; rien en aval ne le lit. Invariance prouvée par un essai à
    # blanc jumeau (tests/test_fiche_comptes.py). Un échec ici ne doit jamais
    # emporter la publication, et il se signale avec sa pile (R5).
    try:
        from pipeline.fiche_comptes import annexer_fiche as _fiche, resume as _res_fiche
        _rf = _res_fiche(_fiche(tickers_out, jour=date_analyse()))
        logger.info(f"fiche : dernier semestre relevé pour {_rf['dernier_semestre']}/{_rf['titres']} "
                    f"titres, « à savoir » non vide pour {_rf['a_savoir_non_vide']}")
    except Exception as _e:                               # noqa: BLE001
        logger.exception(f"fiche : dernier semestre et « à savoir » non publiés ({_e})")

    # Lot 2, 19/12/2026 : « Dernier trimestre » sur la fiche, depuis les
    # communiqués T3-2026 relevés (datasets/indicateurs_trimestriels/). Rangé,
    # jamais estimé ; hors Score BVC (R8). Non bloquant, signalé avec sa pile.
    try:
        from pipeline.fiche_trimestre import annexer_trimestre as _trim
        _ct = _trim(tickers_out)
        logger.info(f"fiche : dernier trimestre relevé pour "
                    f"{sum(1 for v in _ct.values() if v and v['etat'] == 'releve')}/{len(_ct)} titres")
    except Exception as _e:                               # noqa: BLE001
        logger.exception(f"fiche : dernier trimestre non publié ({_e})")

    # 26/12/2026 (audit) : l'alerte de dette dit la date de ses comptes, et la
    # dette publiée depuis. Lit le bloc `trimestre` ci-dessus. Ratio inchangé.
    try:
        from pipeline.dette_recente import annexer_dette_recente as _dettes
        logger.info(f"alertes : date des comptes écrite pour {_dettes(tickers_out)} ratios de dette")
    except Exception as _e:                               # noqa: BLE001
        logger.exception(f"alertes : dette publiée depuis non annexée ({_e})")

    # 26/12/2026 (audit) : depuis quand court la MA20 d'un titre peu échangé.
    from pipeline.periode_moyennes import annexer_periode_ma20 as _pma
    logger.info(f"MA20 : {_pma(tickers_out)} titres dont les 20 clôtures couvrent 30 séances ou plus")

    # 26/12/2026 (audit) : pas de 5/5 sur une fiche sans PER ni P/B.
    from pipeline.fiabilite_ratios import plafonner_sans_ratio as _psr
    logger.info(f"fiabilité : {_psr(tickers_out)} ramenés à 4/5, aucun ratio publié")

    # ⚠️ QUATRE INDICATEURS CORRÉLÉS NE VALENT PAS QUATRE VOTES — 24/09/2026.
    #
    # La critique est juste en général : agréger des mesures corrélées
    # surestime la confiance qu'on peut leur accorder. Mais « corrélés à 0,9 »
    # est une hypothèse, et le relevé la nuance — au 24/09 :
    #
    #     stoch_k ~ stoch_d   +0,940     rsi ~ adx    +0,021
    #     rsi     ~ stoch_k   +0,801     macd ~ adx   +0,182
    #
    # Le RSI et les deux stochastiques disent la même chose. L'ADX, lui, est
    # INDÉPENDANT — il mesure la force d'une tendance, pas sa direction, et le
    # compter comme redondant serait la faute symétrique de celle qu'on
    # corrige. Six indicateurs publiés, quatre réellement distincts.
    #
    # ⚠️ Rien n'est retiré du calcul (R8) : ce bloc MESURE et publie. La
    # décision de corriger la redondance dans le score demande un backtesting
    # et un accord explicite — elle se prendra avec ce chiffre sous les yeux
    # plutôt qu'avec une intuition.
    try:
        from pipeline.redondance import mesurer as _mesurer
        output["redondance_technique"] = _mesurer(tickers_out)
        _d = output["redondance_technique"]
        if _d.get("mesurable"):
            logger.info(f"redondance : {_d['indicateurs_declares']} indicateurs "
                        f"publiés, {_d['indicateurs_distincts']} distincts")
    except Exception as _e:
        logger.warning(f"redondance : mesure indisponible ({_e})")

    try:
        from pipeline.coherence import controler_tous
        rapport = controler_tous(tickers_out)
        output["coherence"] = {k: v for k, v in rapport.items() if k != "detail"}
        output["coherence"]["detail"] = rapport["detail"]
        if rapport["erreurs"]:
            logger.warning(
                f"cohérence : {rapport['erreurs']} ERREUR(S) sur "
                f"{rapport['titres_avec_anomalie']} titre(s) — {rapport['par_code']}")
        elif rapport["titres_avec_anomalie"]:
            logger.info(
                f"cohérence : 0 erreur, {rapport['titres_avec_anomalie']} titre(s) "
                f"avec avertissement — {rapport['par_code']}")
        else:
            logger.info("cohérence : aucun signalement")
    except Exception as _e:
        # Un contrôle qui tombe ne doit pas emporter la publication avec lui.
        logger.warning(f"cohérence : contrôle indisponible ({_e})")

    # Volume global : l'indice CDG peut retarder sur les fiches (06/10/2026).
    try:
        _vc = volume_indice_coherent(output.get("masi") or {}, tickers_out)
        if _vc:
            # Relais : le montant EST la somme des lignes du site officiel, pas
            # la synthèse de la source de tête. La provenance publiée le dit.
            if (_etat_marche(masi.get("asof")) or {}).get("source") == "bourse_officielle":
                _vc["volume_source"] = "somme_des_titres_bourse_officielle"
            output["masi"].update(_vc)
            if _vc.get("volume_source") not in ("indice_cdg", "somme_des_titres_bourse_officielle"):
                logger.warning(f"volume global : {_vc['volume_source']} — "
                               f"indice {_vc.get('volume_mad_indice_cdg') or output['masi'].get('volume_mad')} DH, "
                               f"titres {_vc.get('volume_titres_dh')} DH")
    except Exception as _e:                               # noqa: BLE001
        logger.warning(f"volume global : contrôle indisponible ({_e})")

    elapsed = round(time.time() - ts_start, 1)
    logger.info(f"\n{'═'*60}")
    logger.info(f"Résumé: {len(tickers_out)}/{len(TICKERS)} tickers traités en {elapsed}s")

    if dry_run:
        logger.info("[DRY RUN] Aperçu data.json :")
        print(json.dumps(output, ensure_ascii=False, indent=2)[:3000] + "\n...")
        return output

    # La quarantaine se lit sur la fiche : `_meta.quarantaine` (motif, tests,
    # séance refusée) à côté de `stale` et de la date réelle du cours.
    for _t in tickers_out:
        if _t.get("symbol") in _quarantaine:
            _t.setdefault("_meta", {})["quarantaine"] = _quarantaine[_t["symbol"]]

    # 6. Écriture data.json
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(f"✅ data.json écrit → {OUTPUT}")

    # 6a'. Journal des scores publiés — ajouté le 25/09/2026.
    #
    # ⚠️ IL NE SERT À RIEN AUJOURD'HUI, ET C'EST VOULU. Il écrit ce qu'une
    # mesure future réclamera. Le 25/09, la décision de geler le pilier NLP
    # n'a pu s'appuyer que sur 13 jours et 194 observations, alors que 87
    # jours de `v53` existaient : les notes par pilier n'étaient publiées
    # que depuis le 12/09, et le backtest ne peut déterrer que ce qui avait
    # été enterré. Le journal supprime cette dépendance à l'archéologie git.
    #
    # ⚠️ La séance retenue est celle des COURS, pas la date du run. Un run
    # du matin porte la clôture de la veille ; l'étiqueter du jour ferait
    # comparer un score à un rendement décalé d'une séance.
    try:
        from pipeline.score_history import enregistrer as _journal
        _asof = [ (t.get("_meta") or {}).get("prix_asof") for t in tickers_out ]
        _asof = [a for a in _asof if a]
        if _asof:
            _seance = max(set(_asof), key=_asof.count)   # la séance majoritaire
            _j = _journal(_seance, tickers_out, _etat_marche())
            logger.info(f"  📒 score_history.json — séance {_seance}, "
                        f"{len(_j.get('seances') or {})} séance(s) au journal")
        else:
            logger.warning("  📒 journal des scores ignoré : aucune séance datée")
    except Exception as _e:                               # noqa: BLE001
        # ⚠️ Le journal est une commodité pour plus tard, jamais une
        # dépendance du bulletin du matin. Son échec ne doit pas faire
        # échouer un run de production.
        logger.warning(f"  📒 journal des scores non écrit ({_e})")

    # 6a''. Le briefing de la séance — ajouté le 25/09/2026.
    #
    # ⚠️ ÉCRIT LE SOIR POUR ÊTRE LU LE MATIN. Le produit est J+1 : le briefing
    # porte la séance CLOSE. Le générer ici, au run qui fixe le cours, le rend
    # disponible toute la nuit et à 8h — sans qu'aucune tâche n'ait à se
    # déclencher le matin. C'est ce qui le rend indépendant du cron matinal,
    # qui reste le premier risque du produit.
    #
    # ⚠️ Le terminal ne collecte rien : il lit ce fichier. Un bouton sur un
    # site statique ne peut rien faire d'autre.
    try:
        from pipeline.briefing import (composer as _brief, ecrire as _brief_ecrire,
                                       dater as _brief_dater,
                                       ecrire_moment as _brief_moment)
        from bvc_config import heure_maroc as _heure_maroc
        _maintenant = _heure_maroc()
        # ⚠️ Le relevé de la séance — trajectoire du MASI, indices sectoriels,
        # matières premières — ajouté le 30/09/2026. La série intrajournalière
        # de CDG ne vit qu'une journée : relevée ici, par les passages de
        # 15h45 et 18h45, ou perdue. Non bloquant : le briefing dit ce qui
        # manque au lieu de ne pas s'écrire.
        try:
            from pipeline.seance_marche import mettre_a_jour as _releve_seance
            _seance_b = max((str((_x.get("_meta") or {}).get("prix_asof") or "")
                             for _x in output.get("tickers") or []), default="")
            if _seance_b:
                _rs = _releve_seance(_seance_b, _maintenant.date().isoformat())
                logger.info(f"  📈 séance {_seance_b} : trajectoire "
                            f"{'relevée' if _rs.get('trajectoire') else 'absente'}, "
                            f"{len(_rs.get('secteurs') or [])} secteur(s), "
                            f"{len(_rs.get('matieres') or [])} matière(s) première(s)")
        except Exception as _e:                           # noqa: BLE001
            logger.warning(f"  📈 relevé de séance non écrit ({_e})")
        # Marchés mondiaux (02/10/2026) — contexte affiché, hors note.
        try:
            from pipeline.marches_mondiaux import mettre_a_jour as _monde
            _mm = _monde()
            logger.info(f"  🌍 marchés mondiaux : {sum(len(g['lignes']) for g in _mm['groupes'])} valeur(s)")
        except Exception as _e:                           # noqa: BLE001
            logger.warning(f"  🌍 marchés mondiaux non relevés ({_e})")
        _b = _brief_dater(_brief(output), _maintenant.date().isoformat(),
                          _maintenant.hour * 100 + _maintenant.minute)
        # ⚠️ 19/12/2026 — LOT 1b-1, QUARANTAINE DE LA SYNTHÈSE DE SÉANCE.
        # Du 05/11 au 18/12, la synthèse de l'opérateur (volume du marché
        # central) qui ne recoupait pas nos montants par titre a refusé toute
        # publication cinq jours, cours justes à chaque fois. Désormais l'écart
        # est DÉCLARÉ (masi.recoupement, constat du briefing), la concentration
        # retirée, et les cours partent. Un écart non déclaré bloque toujours :
        # une erreur ici laisse data.json sans déclaration, la garde refuse.
        try:
            from pipeline.quarantaine_releve import appliquer as _quarantaine
            _q = _quarantaine(output, _b)
            if _q:
                OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=2),
                                  encoding="utf-8")
                for _c in _q["controles"]:
                    logger.warning(f"  🧪 synthèse de séance en quarantaine ({_c['controle']}) : "
                                   f"titres {_c['total_titres_dh']:,} DH, opérateur "
                                   f"{_c['volume_operateur_dh']:,} DH, écart {_c['ecart_dh']:,}")
        except Exception as _e:                           # noqa: BLE001
            logger.warning(f"  🧪 quarantaine de la synthèse non évaluée ({_e})")
        # ⚠️ La lecture rédigée (01/10/2026) : version sèche par défaut ; une
        # rédaction de la routine Claude, pour la même séance et le même
        # moment, est gardée tant qu'elle passe le contrôle des chiffres.
        try:
            from pipeline.redaction import rediger as _rediger
            from pipeline.briefing import FICHIERS_MOMENT as _FM
            _anc = None
            _fm = _FM.get(_b.get("moment"))
            if _fm and (Path(__file__).parent / _fm).exists():
                _anc = json.loads((Path(__file__).parent / _fm).read_text(encoding="utf-8"))
            _rediger(_b, _anc)
        except Exception as _e:                           # noqa: BLE001
            logger.warning(f"  ✍  lecture rédigée non écrite ({_e})")
        _brief_ecrire(_b)
        # ⚠️ Mi-journée et clôture ont chacune leur fichier : `briefing.json`
        # est réécrit à chaque passage et ne peut garder la trace d'un moment.
        _bm = _brief_moment(_b)
        if _bm:
            logger.info(f"  📰 briefing de {_b['moment']} — {_bm}")
            # ⚠️ Et dans l'archive datée, figée après la séance (30/09/2026).
            try:
                from pipeline.briefing import archiver as _brief_archiver
                _ba = _brief_archiver(_b, _maintenant.date().isoformat())
                if _ba:
                    logger.info(f"  🗄  archive — {_ba}")
            except Exception as _e:                       # noqa: BLE001
                logger.warning(f"  🗄  archive du briefing non écrite ({_e})")
        _na = len((_b.get("actualites") or {}).get("titres") or [])
        logger.info(f"  📰 briefing.json — {len(_b.get('constats') or [])} constat(s), "
                    f"{_na} publication(s) retenue(s)")
        # ⚠️ Le bilan de semaine est régénéré à CHAQUE run, pas seulement le
        # vendredi. Deux raisons : il porte « la semaine jusqu'à la dernière
        # séance close », donc il est juste tous les jours ; et le réserver au
        # vendredi le rendrait dépendant d'un run qui peut être sauté — c'est
        # précisément ce qui arrive au cron depuis le 26/08.
        from pipeline.briefing_hebdo import composer as _hebdo, ecrire as _h_ecr
        _bh = _hebdo(output)
        _h_ecr(_bh)
        logger.info(f"  🗓  briefing_hebdo.json — {_bh['semaine']['n']} séance(s), "
                    f"{_bh.get('n_titres', 0)} titre(s) mesuré(s)")
    except Exception as _e:                               # noqa: BLE001
        # ⚠️ Un briefing manquant ne doit pas faire échouer la publication des
        # cours. Le terminal DIT alors que le briefing manque, plutôt que
        # d'afficher un panneau vide qui se lirait « rien à signaler ».
        logger.warning(f"  📰 briefing non écrit ({_e})")

    # 6b. Snapshot post-clôture — sauvegarde les vrais cours de fermeture
    # Permet de recalculer la variation J+1 même si IDBourse retourne des prix stales
    try:
        snap_path = Path(__file__).parent / "snapshot_cloture.json"
        today_str = datetime.now().strftime("%Y-%m-%d")
        snap_closes = {e["symbol"]: e["price"] for e in tickers_out if e.get("price", 0) > 0}
        snap_data = {"date": today_str, "closes": snap_closes, "generated": datetime.now().isoformat()}
        # Charger snapshot existant pour garder historique J-1
        if snap_path.exists():
            prev = json.loads(snap_path.read_text(encoding="utf-8"))
            snap_data["prev"] = {"date": prev.get("date"), "closes": prev.get("closes", {})}
        snap_path.write_text(json.dumps(snap_data, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info(f"  📸 snapshot_cloture.json sauvegardé ({len(snap_closes)} tickers)")
    except Exception as _e:
        logger.warning(f"  snapshot_cloture : {_e}")

    # 6c. Bougie de la séance cotée : OHLCV observés, jamais d'extrêmes inventés.
    candles_dir = Path(__file__).parent / "pipeline" / "candles"
    for sym, existing in _series_cotations.items():
        cfp = candles_dir / f"{sym}.json"
        if not _ecrire_candles_sous_garde(sym, existing, cfp):
            raise ValueError(f"{sym}: écriture refusée, publication interrompue")
    if _series_cotations:
        # ⚠️ 21/10/2026 — L'HORODATAGE SUIT L'ÉCRITURE. Les entrées synchronisées
        # ci-dessus sont recalculées à la date du jour (`compute_indicators`
        # sans `as_of`), mais `_updated` gardait la date de l'écriture
        # précédente. Le 21/10, un plus haut de STK (137,0) est sorti de la
        # fenêtre de 52 semaines : le cache, calculé aujourd'hui, disait 132,8,
        # et le contrôle bloquant (test_import_sna_stk), qui rejoue le calcul
        # à `_updated`, retrouvait 137,0 — trois passages refusés. Même
        # convention que collect_history_bvcscrap.py : on date ce qu'on écrit.
        _hd_all["_updated"] = datetime.now(timezone.utc).isoformat()
        # ⚠️ 03/11/2026 — ET LES ENTRÉES NON SYNCHRONISÉES SUIVENT L'HORODATAGE.
        # Seuls les titres cotés du run sont recalculés ; les autres gardaient
        # des extrêmes glissants calculés la veille. Passé minuit, un plus-haut
        # sort de la fenêtre de 52 semaines (SNA 2 600 du 03/11/2025) : le
        # cache, daté du jour, décrivait la veille — 33 titres au 03/11, et le
        # contrôle bloquant (test_import_sna_stk) a refusé tous les passages
        # du 02/11 au soir au 03/11. Même règle que la synchronisation
        # (`extremes_glissants`) : recalcul sur la copie stockée, fenêtre non
        # couverte → valeur préservée.
        reancrer_extremes_du_cache(_hd_all, _hd_all["_updated"])
        (Path(__file__).parent / "pipeline" / "historical_data.json").write_text(
            json.dumps(_hd_all, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info(f"Chandelles et cache synchronisés : {len(_series_cotations)} titres au {IDB_ASOF}")
    try:
        # Filet : les chandelles sont aussi écrites par generate_candles.py et
        # collect_history_bvcscrap.py, qui tiennent leur date de leurs propres
        # sources. Le recalage ci-dessus ne protège que ce run — ce balayage
        # rattrape ce qu'un autre a pu déposer.
        sys.path.insert(0, str(Path(__file__).parent / "pipeline"))
        from seance import (purger_seance_fantome, reparer_ohlc,
                            purger_suspensions)
        _dj, _nj = purger_seance_fantome()
        if _dj:
            logger.warning(f"  Séance fantôme {_dj} purgée : {_nj} bougies retirées")
        # Même logique : un balayage global après écriture. Les trois écrivains
        # de chandelles ont chacun leur façon de composer une bougie, et une
        # fourchette qui n'englobe pas son ouverture ne se voit qu'en relisant
        # le fichier. Coût mesuré : 0,3 s sur 32 677 bougies.
        _no, _fo = reparer_ohlc()
        # Balayage des suspensions — après écriture, comme les deux autres.
        _ns, _fs = purger_suspensions()
        if _ns:
            logger.info(f"  Suspensions : {_ns} bougie(s) fantôme(s) retirée(s) "
                        f"de {_fs} fichier(s)")
        if _no:
            logger.warning(f"  OHLC : {_no} bougies élargies sur {_fo} tickers")
        # Petites courbes du classement : tirées des chandelles définitives.
        import courbes
        logger.info(f"  courbes.json : {courbes.ecrire()} titres")
    except Exception as _e:
        logger.warning(f"  Candles J update : {_e}")

    # 7. Git commit + push (optionnel)
    if push:
        _git_push(OUTPUT, token)

    return output


def _git_push(json_path: Path, token=""):
    """Commit et push data.json vers GitHub."""
    repo = json_path.parent
    ts   = datetime.now().strftime("%d/%m/%Y %H:%M")
    try:
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "noreply@anthropic.com"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name",  "BVC-Bot"], check=True)
        subprocess.run(["git", "-C", str(repo), "add", "data.json"], check=True)
        result = subprocess.run(
            ["git", "-C", str(repo), "diff", "--cached", "--stat"],
            capture_output=True, text=True
        )
        if not result.stdout.strip():
            logger.info("Git: aucun changement à committer")
            return
        subprocess.run(
            ["git", "-C", str(repo), "commit", "-m", f"data: mise à jour automatique {ts}"],
            check=True
        )
        remote = f"https://{token}@github.com/abdmoutalib207-lang/-bvc-analyzer.git" if token else "origin"
        subprocess.run(["git", "-C", str(repo), "push", remote, "main"], check=True)
        logger.info("✅ data.json poussé vers GitHub")
    except subprocess.CalledProcessError as e:
        logger.error(f"Git push échoué : {e}")


# ─────────────────────────────────────────────────────────────────────────────
# POINT D'ENTRÉE
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BVC Analyzer — Mise à jour data.json")
    parser.add_argument("--dry-run", action="store_true", help="Aperçu sans écrire ni pousser")
    parser.add_argument("--push",    action="store_true", help="Git commit + push après écriture")
    parser.add_argument("--token",   default="",          help="GitHub token pour le push")
    args = parser.parse_args()

    run(dry_run=args.dry_run, push=args.push, token=args.token)
