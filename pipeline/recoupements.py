"""Deux recoupements arithmétiques sur ce qui est publié — audit du 26/12/2026.

L'audit a faussé le MASI de 1 % et changé le ratio de dette d'Akdital de 3,52 en
0,35 : tous les tests passaient. Ici, chaque chiffre se refait depuis les
nombres publiés à côté de lui. Fonctions pures, sans réseau.
"""
from __future__ import annotations

import ast
import operator
import re

# La variation est publiée à deux décimales : 0,005 point d'arrondi, soit 0,8 point
# d'indice vers 16 000. 0,02 % laisse passer l'arrondi et rien d'autre.
TOLERANCE_MASI_PCT = 0.02
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def ecarts_masi(masi: dict | None) -> list[str]:
    """MASI = veille × (1 + variation), et points = MASI − veille.

    ⚠️ ALERTE, jamais un refus de publier : `veille` vient de masi_history.json,
    qu'un passage refusé laisse troué. Bloquer là-dessus enfermerait le moteur
    (rejeu du 26/12/2026 : 26 des 27 refus venaient d'une veille d'historique
    fausse, du 17 au 19/11, l'indice lui-même étant juste).
    """
    m = masi or {}
    v, veille, chg, pts = (m.get(k) for k in ("value", "veille", "change_pct", "variation_points"))
    if m.get("stale") and (chg is None or v == veille):
        return []   # séance annulée ou pas encore cotée : l'indice reconduit ne se recoupe pas
    if v is None or veille is None or chg is None:
        return ["MASI sans valeur, veille ou variation : recoupement impossible"]
    out = []
    attendu = veille * (1 + chg / 100)
    if abs(v / attendu - 1) * 100 > TOLERANCE_MASI_PCT:
        out.append(f"MASI {v} pour {veille} la veille et {chg:+} % : {attendu:.2f} attendus")
    if pts is not None and abs((v - veille) - pts) > 0.02:
        out.append(f"MASI : {pts:+} points publiés, {v - veille:+.2f} calculés")
    return out


def _calcul(expr: str) -> float:
    def n(x):
        if isinstance(x, ast.Constant) and isinstance(x.value, (int, float)):
            return float(x.value)
        if isinstance(x, ast.UnaryOp) and isinstance(x.op, ast.USub):
            return -n(x.operand)
        if isinstance(x, ast.BinOp) and type(x.op) in _OPS:
            return _OPS[type(x.op)](n(x.left), n(x.right))
        raise ValueError(expr)
    return n(ast.parse(expr.strip(), mode="eval").body)


def refaire(formule: str | None) -> float | None:
    """Le quotient écrit dans `formule` (« 554 ÷ (2638.9 + 1178 − 1184.5) (MMAD) — … »), ou None."""
    m = re.match(r"\s*([-+−\d.\s()]+?)\s*÷\s*(\(\([-+−\d.\s]+\)\s*/\s*\d+\)|\([-+−\d.\s]+\)(?:\s*/\s*\d+)?|[-−]?[\d.]+)", formule or "")
    if not m:
        return None
    try:
        a, b = (_calcul(x.replace("−", "-")) for x in m.groups())
        return a / b
    except (ValueError, SyntaxError, ZeroDivisionError):
        return None


def ecarts_ratios(tickers: list) -> tuple[int, list[str]]:
    """(nombre de ratios refaits, écarts) : la valeur publiée contre sa propre formule."""
    n, out = 0, []
    for t in tickers:
        for cle, r in (t.get("ratios_publies") or {}).items():
            if not isinstance(r, dict) or not isinstance(r.get("valeur"), (int, float)):
                continue
            q = refaire(r.get("formule"))
            if q is None:
                continue
            n += 1
            attendu = q if cle.startswith("dette_nette_ebitda") else q * 100   # « fois », sinon %
            if abs(attendu - r["valeur"]) > 0.051:
                out.append(f"{t.get('symbol')} {cle} : {r['valeur']} publié, {attendu:.2f} par sa formule")
    return n, out


def mouvement_sans_volume(serie: list, dividendes: list) -> bool:
    """La dernière bougie bouge-t-elle sans échange NI dividende détaché ?

    Sans échange, la Bourse reporte la clôture ; elle ne la baisse que du
    dividende détaché. Écart admis : 0,1 % du cours, l'opérateur arrondit la référence.
    """
    if len(serie) < 2 or serie[-1].get("v"):
        return False
    a, b = serie[-2], serie[-1]
    ecart = (a.get("c") or 0) - (b.get("c") or 0)
    if not ecart:
        return False
    detache = sum(float(d.get("montant_ajuste_split") or d.get("montant") or 0) for d in dividendes
                  if a["d"] < str(d.get("detachement") or "")[:10] <= b["d"])
    return not detache or abs(ecart - detache) > a["c"] * 0.001
