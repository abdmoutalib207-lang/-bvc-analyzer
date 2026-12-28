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
précédent en place.

28/12/2026, demande d'Abd Moutalib : un bloc Maroc en tête, les taux de la Fed,
de la BCE et le taux américain à 10 ans, le Bitcoin en dernier. Les taux ne
viennent pas de TradingView (il leur donne une « variation en % » qui n'a pas de
sens) mais de leurs émetteurs, une fois par jour : `pipeline/taux_officiels.py`.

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


def _publie(chemin: Path) -> dict:
    try:
        x = json.loads(chemin.read_text(encoding="utf-8"))
        return x if isinstance(x, dict) else {}
    except (OSError, ValueError):
        return {}


def mettre_a_jour(chemin=None, maintenant=None, poster=None, sources=None) -> dict:
    """Les cotations à chaque passage, les taux une fois par jour. Les deux
    sont indépendants : l'un muet, l'autre se met à jour quand même."""
    chemin = Path(chemin) if chemin else CHEMIN
    maintenant = maintenant or datetime.now(timezone.utc)
    ancien = _publie(chemin)
    out = {"groupes": []}
    try:
        tickers = [t for _, att in GROUPES for t, _ in att]
        rep = (poster or _post)(TV_GLOBAL, {"symbols": {"tickers": tickers, "query": {"types": []}},
                                            "columns": list(COLONNES_TV)}, {})
        out = assembler(rep, maintenant.strftime("%Y-%m-%dT%H:%M:%SZ"))
    except Exception as e:  # noqa: BLE001 — les taux partent sans les cotations
        print(f"marches_mondiaux : cotations non relevées ({type(e).__name__}: {str(e)[:120]})", file=sys.stderr)
    if sum(len(g["lignes"]) for g in out["groupes"]) == 0:
        # Source muette : les cotations publiées restent, avec leur heure.
        titres = {t for t, _ in GROUPES}
        out = {**ancien, "groupes": [g for g in ancien.get("groupes") or [] if g.get("titre") in titres]}
    taux, suivi = relever(ancien, maintenant, sources)
    out["groupes"] = [*taux, *out["groupes"]]
    out["sources_taux"] = suivi
    chemin.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    o = mettre_a_jour()
    print({g["titre"]: len(g["lignes"]) for g in o["groupes"]})
