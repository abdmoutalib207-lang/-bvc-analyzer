#!/usr/bin/env python3
"""Passages du moteur lus dans l'API GitHub — lot 1, stabilité du run (19/12/2026).

POURQUOI
────────
`etat_service.json` dit à quelle heure chaque clôture a été publiée. Il ne dit
pas combien de passages ont été REFUSÉS avant. Le 16/12, la clôture est partie
à 15h56 comme d'habitude, alors que le moteur n'avait rien publié de 09h55 à
13h34 : le journal des clôtures ne le voit pas. Un passage refusé ne commite
rien, et ne laisse donc aucune trace dans le dépôt. Seule l'API GitHub
(résultat de chaque passage d'`update_bvc` et de ses étapes) le sait.

CE QUI EST UN BLOCAGE
─────────────────────
Un passage qui n'a PAS publié alors qu'il aurait dû le faire :

    refus_garde        l'étape « Contrôles bloquants » a échoué
    coupure            le passage a été coupé (durée maximale) avant de publier
    echec_publication  l'étape de commit a échoué (réseau, conflit de push)
    echec_moteur       une autre étape a échoué avant la publication

Ce qui n'en est PAS un, à dessein :
    · un passage réussi, y compris quand rien n'avait changé ;
    · un passage coupé APRÈS avoir publié (commit réussi) : le 08/12, neuf
      passages notés « annulés » avaient tous publié ;
    · un passage annulé en file d'attente, dont aucune étape n'a tourné ;
    · un passage en cours (le passage qui écrit l'état en est un).

Le classement ne lit QUE le nom des étapes et leur conclusion, jamais un
journal d'exécution : il ne dépend pas d'un format de message.

Lecture par `gh api` (préinstallé sur les machines de GitHub Actions et ici).
Bibliothèque standard seulement (R4). Une erreur lève `ErreurPassages` : c'est
à l'appelant d'en faire un avertissement, jamais un blocage de publication.

    python3 pipeline/passages_moteur.py 2026-11-04      # affiche les blocages
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from bvc_config import heure_maroc  # noqa: E402

DEPOT_DEFAUT = "abdmoutalib207-lang/-bvc-analyzer"
WORKFLOW = "update_bvc.yml"
ETAPE_GARDE = "Contrôles bloquants sur le fichier généré"
ETAPE_COMMIT = "Commit data.json si modifié"
MOTIFS = ("refus_garde", "coupure", "echec_publication", "echec_moteur")

# Bornes : un passage du moteur ne doit pas passer son temps dans l'API.
PAGES_MAX = 20          # 2 000 passages, soit plus de deux mois au rythme actuel
DETAILS_MAX = 120       # appels « étapes » pour les passages non réussis
DELAI_APPEL = 30        # secondes


class ErreurPassages(RuntimeError):
    """L'API n'a pas pu être lue : aucun chiffre plutôt qu'un chiffre faux."""


def _gh(chemin: str) -> dict:
    try:
        r = subprocess.run(["gh", "api", chemin], capture_output=True, text=True,
                           timeout=DELAI_APPEL)
    except (OSError, subprocess.TimeoutExpired) as ex:
        raise ErreurPassages(f"gh api {chemin} : {ex}") from ex
    if r.returncode != 0:
        raise ErreurPassages(f"gh api {chemin} : {r.stderr.strip()[:200]}")
    try:
        return json.loads(r.stdout)
    except ValueError as ex:
        raise ErreurPassages(f"gh api {chemin} : réponse illisible") from ex


def classer(conclusion: str | None, etapes: list[dict]) -> tuple[str | None, str | None]:
    """(motif, étape) d'un passage, ou (None, None) s'il n'est pas un blocage.

    `etapes` : liste de {"name", "conclusion"} telle que l'API la donne.
    """
    if conclusion not in ("failure", "cancelled", "timed_out"):
        return None, None
    commit = next((e.get("conclusion") for e in etapes if e.get("name") == ETAPE_COMMIT), None)
    if commit == "success":
        return None, None          # publié, puis coupé ou échoué après
    fautive = next((e for e in etapes
                    if e.get("conclusion") in ("failure", "cancelled", "timed_out")), None)
    if fautive is None:
        return None, None          # annulé en file : rien n'a tourné
    nom = fautive.get("name")
    if nom == ETAPE_GARDE:
        motif = "refus_garde" if fautive["conclusion"] == "failure" else "coupure"
    elif nom == ETAPE_COMMIT:
        motif = "echec_publication"
    elif fautive["conclusion"] != "failure":
        motif = "coupure"
    else:
        motif = "echec_moteur"
    return motif, nom


def jour_local(iso: str) -> str:
    """Jour à l'heure de Casablanca d'un instant de l'API (« …Z »)."""
    instant = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return heure_maroc(instant).date().isoformat()


def lire_passages(depuis: date, depot: str = DEPOT_DEFAUT, gh=_gh) -> dict:
    """Passages d'`update_bvc` créés depuis `depuis` (inclus), par jour local.

    Retour : {jour: {"passages": n, "bloques": {numero: {"motif", "etape", "a"}}}}
    où `passages` compte les passages TERMINÉS. Lève ErreurPassages.
    """
    base = f"repos/{depot}/actions/workflows/{WORKFLOW}/runs"
    runs, page = [], 1
    while True:
        if page > PAGES_MAX:
            raise ErreurPassages(f"plus de {PAGES_MAX} pages depuis {depuis} : fenêtre trop large")
        lot = gh(f"{base}?per_page=100&page={page}&created=%3E%3D{depuis.isoformat()}")
        lus = lot.get("workflow_runs") or []
        runs.extend(lus)
        if len(lus) < 100:
            break
        page += 1
    jours: dict[str, dict] = {}
    details = 0
    for r in runs:
        if r.get("status") != "completed":
            continue
        jour = jour_local(r["created_at"])
        j = jours.setdefault(jour, {"passages": 0, "bloques": {}})
        j["passages"] += 1
        if r.get("conclusion") not in ("failure", "cancelled", "timed_out"):
            continue
        details += 1
        if details > DETAILS_MAX:
            raise ErreurPassages(f"plus de {DETAILS_MAX} passages non réussis à détailler")
        jobs = gh(f"repos/{depot}/actions/runs/{r['id']}/jobs").get("jobs") or []
        etapes = [e for job in jobs for e in (job.get("steps") or [])]
        motif, etape = classer(r.get("conclusion"), etapes)
        if motif:
            j["bloques"][str(r["run_number"])] = {"motif": motif, "etape": etape,
                                                  "a": r["created_at"]}
    return jours


def resume(jours: dict) -> dict:
    """Totaux sur une fenêtre de jours (dict produit par lire_passages)."""
    motifs = Counter(b["motif"] for j in jours.values() for b in j["bloques"].values())
    return {"passages": sum(j["passages"] for j in jours.values()),
            "passages_bloques": sum(motifs.values()),
            "jours_touches": sum(1 for j in jours.values() if j["bloques"]),
            "par_motif": {m: motifs.get(m, 0) for m in MOTIFS}}


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    depuis = date.fromisoformat(args[0]) if args else date.today() - timedelta(days=30)
    try:
        jours = lire_passages(depuis)
    except ErreurPassages as ex:
        print(f"passages_moteur : {ex}", file=sys.stderr)
        return 1
    for jour in sorted(jours):
        j = jours[jour]
        if j["bloques"]:
            detail = ", ".join(f"#{n} {b['motif']}" for n, b in sorted(j["bloques"].items()))
            print(f"{jour}  {len(j['bloques'])}/{j['passages']}  {detail}")
    print(json.dumps(resume(jours), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
