"""La dette publiée APRÈS les comptes sur lesquels l'alerte de dette est calculée.

Audit du 26/12/2026 : le ratio dette nette / EBITDA de TGCC (0,21) lit la dette
du 31/12/2025, 554 M DH ; la société en a publié 3 831 au 30/09/2026. Le ratio
reste à dates égales (règle b de ratios_financiers) : on n'y met pas la dette
d'une date et l'EBITDA d'une autre. On DIT la date des comptes lus, et on montre
la dernière dette publiée, telle quelle.
"""
from __future__ import annotations

import json
from pathlib import Path

ETATS = Path(__file__).resolve().parents[1] / "datasets" / "etats_publies"
CLES = ("dette_nette_publiee", "dette_nette_societe_seule", "dette_nette_perimetre_nd")


def derniere_dette_publiee(etats: dict | None, trimestre: dict | None) -> dict | None:
    """La dette nette publiée la plus récente : états financiers, puis trimestre. Pure."""
    trouve = None
    for vue in ((etats or {}).get("vues") or {}).values():
        for cle in CLES:
            for p, c in zip(vue.get("periodes") or [], (vue.get("cellules") or {}).get(cle) or []):
                v = (c or {}).get("v")
                if isinstance(v, (int, float)) and (trouve is None or p["cloture"] > trouve["date"]):
                    trouve = {"date": p["cloture"], "valeur_mdh": v}
    t = trimestre or {}
    for s in t.get("soldes") or []:
        if s.get("cle") == "endettement_net" and s.get("unite") == "MDH" and isinstance(s.get("valeur"), (int, float)):
            if t.get("fin_periode") and (trouve is None or t["fin_periode"] > trouve["date"]):
                trouve = {"date": t["fin_periode"], "valeur_mdh": s["valeur"]}
    return trouve


def annexer_dette_recente(tickers: list, dossier: Path = ETATS) -> int:
    """Complète `alertes` EN PLACE : date des comptes du ratio, dette publiée depuis. Rend le nombre de titres datés."""
    n = 0
    for t in tickers:
        a = t.get("alertes")
        r = (t.get("ratios_publies") or {}).get("dette_nette_ebitda") or {}
        if not a or not a.get("evaluable") or not r.get("date") or "dette nette / EBITDA" in (a.get("non_evalues") or []):
            continue
        a["dette_comptes_au"] = r["date"]
        a["dette_recente"] = None
        n += 1
        f = dossier / f"{t.get('symbol')}.json"
        etats = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
        d = derniere_dette_publiee(etats, t.get("trimestre"))
        if d and d["date"] > r["date"]:
            a["dette_recente"] = d
    return n
