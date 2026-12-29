#!/usr/bin/env python3
"""Marchés mondiaux — indices, risque et devises, matières premières (02/10/2026).

Demande d'Abd Moutalib : une rubrique du menu avec les éléments de sa capture
(S&P 500, Dow Jones, CAC 40, Nikkei 225 ; USD/MAD, EUR/MAD, VIX, indice
dollar ; or, Brent, cuivre, charbon API2). Ajoutés le 14/10/2026 : MASI
(recoupé au centime avec data.json : 16 967,31, −0,44 %) et argent.

Source : le scanner public de TradingView (`/global/scan`), vérifié le 02/10
sur les douze symboles. Même règle que les matières du briefing
(`seance_marche.matieres`, réutilisée) : le nom affiché est celui que la
source sert, chaque valeur porte son HORODATAGE et son mode de diffusion
(« delayed_streaming_600 » = différé de 10 minutes, déclaré par la source).
Une ligne sans date est écartée ; une source muette laisse le fichier
précédent en place. Les taux (Maroc, Fed, BCE, 10 ans américain) viennent des
organismes qui les publient : `pipeline/taux_officiels.py`, 28/12/2026.

    python pipeline/marches_mondiaux.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from pipeline.seance_marche import COLONNES_TV, _post, matieres  # noqa: E402
from pipeline.taux_officiels import relever  # noqa: E402

CHEMIN = RACINE / "marches_mondiaux.json"
TV_GLOBAL = "https://scanner.tradingview.com/global/scan"

GROUPES = (
    ("Indices actions", (("CSEMA:MASI", "MASI"), ("SP:SPX", "S&P 500"), ("DJ:DJI", "Dow Jones"),
                         ("EURONEXT:PX1", "CAC 40"), ("TVC:NI225", "Nikkei 225"))),
    ("Risque et devises", (("FX_IDC:USDMAD", "USD/MAD"), ("FX_IDC:EURMAD", "EUR/MAD"),
                           ("CBOE:VIX", "VIX"), ("TVC:DXY", "Indice dollar"))),
    ("Matières premières", (("COMEX:GC1!", "Or"), ("COMEX:SI1!", "Argent"), ("ICEEUR:BRN1!", "Brent"),
                            ("COMEX:HG1!", "Cuivre"), ("ICEEUR:ATW1!", "Charbon (API2)"))),
    ("Cryptomonnaie", (("BITSTAMP:BTCUSD", "Bitcoin"),)),
)


def assembler(reponse, releve_utc: str) -> dict:
    """Le fichier publié, depuis la réponse du scanner. Fonction pure."""
    groupes = []
    for titre, attendus in GROUPES:
        lignes = matieres(reponse, attendus)
        for x in lignes:
            x["source"] = "TradingView — scanner public"
        groupes.append({"titre": titre, "lignes": lignes})
    return {"releve_utc": releve_utc, "groupes": groupes,
            "_note": "Valeurs de la source, chacune avec son horodatage et son mode "
                     "de diffusion déclaré. Information de contexte : n'entre pas dans la note."}


def mettre_a_jour(chemin=None, tv=None, taux=None) -> dict:
    """Relève et écrit la page. TradingView et les taux officiels sont indépendants :
    l'échec de l'un garde ses valeurs précédentes, avec leurs dates."""
    chemin = Path(chemin) if chemin else CHEMIN
    try:
        precedent = json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        precedent = {}
    tickers = [t for _, att in GROUPES for t, _ in att]
    demande = {"symbols": {"tickers": tickers, "query": {"types": []}}, "columns": list(COLONNES_TV)}
    try:
        rep = tv(demande) if tv else _post(TV_GLOBAL, demande, {})
    except Exception as e:                                # noqa: BLE001 — les taux se relèvent quand même
        print(f"  marches_mondiaux : TradingView indisponible ({e})", file=sys.stderr)
        rep = None
    out = assembler(rep, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    if sum(len(g["lignes"]) for g in out["groupes"]) == 0 and precedent.get("groupes"):
        # Source muette : ses valeurs précédentes restent, datées de leur propre relevé.
        out = {**precedent, "groupes": [g for g in precedent["groupes"] if g.get("nature") != "taux"]}
    out["groupes"] = (taux or relever)(precedent) + out["groupes"]
    if sum(len(g["lignes"]) for g in out["groupes"]) == 0:
        return out                      # tout est muet : on ne remplace rien
    chemin.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    o = mettre_a_jour()
    print({g["titre"]: len(g["lignes"]) for g in o["groupes"]})
