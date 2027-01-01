#!/usr/bin/env python3
"""Pointeur de la mesure courante du Score BVC, lu par le terminal.

    python3 pipeline/mesure_courante.py [ARTEFACT]

Sans argument : l'artefact `datasets/backtests/score_bvc_hebdo_*.json` le plus
récent. Écrit `datasets/backtests/score_bvc_mesure_courante.json`, que le
terminal charge au lieu de chiffres écrits à la main (feuille de route, lot 1.7).

Principes
  * Aucune mesure n'est refaite (seule la dernière semaine mesurable se déduit du calendrier) : chaque chiffre est RECOPIÉ de l'artefact
    (variante `sans_rentabilite`, la seule sans biais d'anticipation), qui reste
    l'unique source. Le fichier porte le chemin et l'empreinte SHA-256 de
    l'artefact ; `tests/test_mesure_synchronisee.py` les recalcule.
  * La conclusion est DÉDUITE des tests de l'artefact, pas écrite d'avance :
    une tranche n'est dite distincte que si les deux p (Newey-West et
    bootstrap par blocs) sont sous 5 %.
  * R8 : ce module ne change ni facteur, ni poids, ni seuil, ni tranche.
  * Stdlib seulement (R4).
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DOSSIER = RACINE / "datasets" / "backtests"
SORTIE = DOSSIER / "score_bvc_mesure_courante.json"
ARTEFACT_HORS_ECHANTILLON = "datasets/backtests/score_bvc_2026-11-03.json"
SEUIL = 0.05
SCHEMA = "mesure_score_bvc/1"


def dernier_artefact(dossier: Path = DOSSIER) -> Path:
    c = sorted(dossier.glob("score_bvc_hebdo_????-??-??.json"))
    if not c:
        raise FileNotFoundError("aucun artefact score_bvc_hebdo_*.json")
    return c[-1]


def _plage(nom: str) -> str:
    return nom.replace(" – ", "–")


def _fr(d: str) -> str:
    return "/".join(reversed(d.split("-")))


def derniere_semaine_mesurable(cal: dict, horizon: int, dates: int, masi: Path | None = None) -> str:
    """La dernière fin de semaine qui a `horizon` séances de recul.

    L'artefact ne nomme que la dernière semaine CLOSE (13/11/2026) ; une entrée
    n'est mesurée que si 20 séances la suivent, et la dernière est donc celle du
    16/10/2026 (audit du 31/12/2026, STAT-02). Le calendrier est celui de
    l'indice, borné par l'artefact. Lève si le compte ne retombe pas sur les
    dates d'entrée de l'artefact : pas de date devinée."""
    serie = json.loads((masi or RACINE / "pipeline" / "masi_history.json").read_text(encoding="utf-8"))["seances"]
    jours = sorted(d for d in serie if cal["du"] <= d <= cal["au"])
    if len(jours) != cal["seances"]:
        raise ValueError(f"calendrier : {len(jours)} séances lues, {cal['seances']} dans l'artefact")
    fins: dict = {}
    for i, d in enumerate(jours):
        fins[date.fromisoformat(d).isocalendar()[:2]] = i
    mesurables = [i for i in fins.values() if i + horizon < len(jours)]
    if len(mesurables) != dates:
        raise ValueError(f"{len(mesurables)} semaines mesurables, {dates} dates d'entrée dans l'artefact")
    return jours[max(mesurables)]


def construire(chemin: Path, racine: Path = RACINE) -> dict:
    chemin = Path(chemin)
    brut = chemin.read_bytes()
    art = json.loads(brut.decode("utf-8"))
    r = art["resultats"]["principal_echange_a_la_cloture_de_la_semaine"]["sans_rentabilite"]
    cal = art["entrees"]["calendrier"]
    fs = art["entrees"]["fins_de_semaine"]
    tr = []
    distinctes = []
    insuffisantes = []
    for nom, t in r["tranches"].items():
        tr.append({"plage": _plage(nom), "n": t["n"], "dates": t["dates"],
                   "part_battu_masi_pct": round(t["frequence_surperformance"] * 100, 1),
                   "ic95_blocs_pct": [round(x * 100, 1) for x in t["frequence_ic95_blocs"]],
                   "p_newey_west": t["p_newey_west"], "p_bootstrap_blocs": t["p_bootstrap_blocs"],
                   "effectif_suffisant": bool(t["effectif_suffisant"])})
        # Famille 27 d'ERRORS.md : « un 80 % sur 9 cas n'est pas un bon
        # résultat ». Une tranche à effectif insuffisant n'est jamais dite
        # distincte, quelle que soit sa p-valeur ; elle est nommée comme telle.
        if not t["effectif_suffisant"]:
            insuffisantes.append(_plage(nom))
        elif t["p_newey_west"] < SEUIL and t["p_bootstrap_blocs"] < SEUIL:
            distinctes.append(_plage(nom))
    if distinctes:
        concl = ("Au moins une tranche se distingue à 5 % selon les deux méthodes : "
                 + ", ".join(distinctes) + " ; à lire avec les réserves ci-dessous.")
    else:
        concl = ("Aucune tranche ne se distingue de façon robuste du taux moyen "
                 "(aucune sous 5 % selon les deux méthodes) : le Score BVC décrit "
                 "la situation, il ne distingue pas les gagnants.")
    if insuffisantes:
        concl += (" Effectif insuffisant pour conclure sur : " + ", ".join(insuffisantes) + ".")
    ut = r["utilite"]["correlation_rang_score_ecart"]
    try:
        rel = chemin.resolve().relative_to(Path(racine).resolve()).as_posix()
    except ValueError:
        rel = chemin.as_posix()
    return {
        "schema": SCHEMA,
        "_quoi": "Pointeur lu par le terminal ; chiffres recopiés de l'artefact référencé, jamais recalculés ici.",
        "_commande": "python3 pipeline/mesure_courante.py",
        "artefact": rel,
        "artefact_sha256": hashlib.sha256(brut).hexdigest(),
        "date_artefact": art["date_artefact"],
        "version_score": art["version_score"],
        "variante": "sans_rentabilite",
        "definition": "Observation = un titre échangé à la clôture d'une semaine close ; part des cas ayant fait mieux "
                      "que le MASI 20 séances plus tard, dividendes réinvestis, frais d'aller-retour déduits.",
        "horizon_seances": art["horizon_seances"],
        "frais_aller_retour_pct": round(art["frais_aller_retour"] * 100, 1),
        "periode": {"calendrier_du": cal["du"], "calendrier_au": cal["au"],
                    "premiere_semaine": fs["premiere"], "derniere_semaine": derniere_semaine_mesurable(cal, art["horizon_seances"], r["dates"]),
                    "du_fr": _fr(cal["du"]), "au_fr": _fr(cal["au"])},
        "observations": r["observations_total"],
        "dates_d_entree": r["dates"],
        "base_pct": round(r["taux_de_base_global"] * 100, 1),
        "tranches": tr,
        "correlation_rang": {"moyenne": ut["moyenne"], "p_newey_west": ut["p"], "jours": ut["jours"]},
        "conclusion": {"tranche_distincte_a_5pct": distinctes, "texte": concl},
        "hors_echantillon": {
            "artefact": ARTEFACT_HORS_ECHANTILLON,
            "formule_figee_au": "2026-11-03", "entrees_a_partir_du": "2026-11-04",
            "effectif_suffisant": "vers l'automne 2027",
            "texte": "Test hors échantillon gelé : formule figée au 03/11/2026, entrées à partir du 04/11/2026 ; "
                     "effectif suffisant vers l'automne 2027. Tant qu'il n'est pas atteint, aucune conclusion."},
        "reserves": ["Descriptif, pas une prévision.",
                     "Un seul cycle de marché (environ trois ans) ; univers des titres cotés aujourd'hui (biais du survivant).",
                     "Les titres sont mesurés dividendes compris, le MASI sans : la comparaison avantage un peu les titres.",
                     "Mesure faite sans le facteur rentabilité : le ROE 2025 n'était pas connu en 2023-2024.",
                     "Observations hebdomadaires qui se chevauchent : fourchettes par blocs de 20 séances."],
    }


def lire(chemin: Path = SORTIE) -> dict:
    """Le pointeur publié, tel que le terminal et le courriel le lisent.

    Lève si le fichier est absent, illisible ou d'un autre schéma : l'appelant
    décide de ce qu'il écrit, mais ne reçoit jamais un chiffre inventé."""
    d = json.loads(Path(chemin).read_text(encoding="utf-8"))
    if d.get("schema") != SCHEMA:
        raise ValueError(f"schéma inattendu : {d.get('schema')!r} (attendu {SCHEMA})")
    return d


def publier(chemin: Path | None = None, sortie: Path = SORTIE) -> Path:
    chemin = Path(chemin) if chemin else dernier_artefact()
    m = construire(chemin)
    Path(sortie).write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return Path(sortie)


if __name__ == "__main__":
    f = publier(sys.argv[1] if len(sys.argv) > 1 else None)
    print(f"✅ {f}")
