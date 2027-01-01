#!/usr/bin/env python3
"""Un passage ne publie que ce qu'il a changé, et n'écrase pas ce qui est arrivé entre-temps.

Un robot part d'une copie de main, calcule plusieurs minutes, puis publie. Jusqu'au 01/01/2027
il se recalait sur main (`git reset origin/main`) et ajoutait des dossiers entiers : sa vieille
copie des fichiers qu'il n'avait PAS touchés repartait par-dessus une correction arrivée pendant
son calcul (19 cours reculés le 17/08/2026, 57 le 19/08 ; ERRORS.md, famille 67).

Trois commandes, dans l'étape de publication :

    relever      avant la boucle : d'où part le passage, et quels fichiers il a changés
    rapprocher   après `git reset origin/main` : tout fichier qu'il n'a pas changé reprend la
                 version de main (ajouts et suppressions compris)
    conflits     après `git add` : sortie 3 si un fichier à publier a aussi changé sur main

Fichiers relus à chaque passage (`FICHIERS_HORS_SEANCE`), changés des deux côtés : la version de
main reste, le passage suivant la complétera. `news.json` : la collecte la plus récente gagne.

Du code changé sur main pendant le passage ne bloque pas : on publie ce qu'on aurait publié si la
fusion était arrivée une minute plus tard, et le passage suivant calcule avec le nouveau code.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.garde_hors_seance import FICHIERS_HORS_SEANCE  # noqa: E402

CONFLIT = 3


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def _liste(*args: str) -> set[str]:
    return {f for f in _git(*args).split("\0") if f}


def _etat() -> Path:
    return Path(_git("rev-parse", "--absolute-git-dir").strip()) / "bvc_publication.json"


def _non_suivis() -> set[str]:
    return _liste("ls-files", "-z", "--others", "--exclude-standard")


def relever() -> int:
    """À appeler avant tout `git reset` : HEAD est encore le commit de départ."""
    touches = _liste("diff", "--name-only", "--no-renames", "-z", "HEAD") | _non_suivis()
    _etat().write_text(json.dumps({"depart": _git("rev-parse", "HEAD").strip(),
                                   "touches": sorted(touches)}), encoding="utf-8")
    print(f"Ce passage a changé {len(touches)} fichier(s).")
    return 0


def _reprendre(fichier: str, sur_main: set[str]) -> None:
    """La version de main dans le dossier de travail. L'index est déjà celui de main."""
    if fichier in sur_main:
        _git("checkout", "--", fichier)
    else:
        Path(fichier).unlink(missing_ok=True)


def _collecte(texte: str) -> float:
    """L'heure de collecte d'un news.json ; 0 s'il est illisible : il perd."""
    try:
        return datetime.fromisoformat(json.loads(texte)["updated"]).timestamp()
    except (ValueError, KeyError, TypeError):
        return 0.0


def rapprocher() -> int:
    etat = json.loads(_etat().read_text(encoding="utf-8"))
    touches, sur_main = set(etat["touches"]), _liste("ls-files", "-z")
    arrives = _liste("diff", "--name-only", "--no-renames", "-z", etat["depart"], "HEAD")
    au_depart = _liste("ls-tree", "-r", "--name-only", "-z", etat["depart"])

    # Modifié ou absent par rapport à main, ou supprimé de main : si ce n'est
    # pas l'œuvre du passage, c'est sa vieille copie.
    ecarts = _liste("diff", "--name-only", "--no-renames", "-z") | (_non_suivis() & au_depart)
    for f in sorted(ecarts - touches):
        _reprendre(f, sur_main)

    for f in sorted(touches & arrives & set(FICHIERS_HORS_SEANCE)):
        if (f == "news.json" and f in sur_main and Path(f).exists()
                and _collecte(Path(f).read_text(encoding="utf-8")) > _collecte(_git("show", f"HEAD:{f}"))):
            print(f"{f} : changé aussi sur main, notre collecte est plus récente — gardée.")
            continue
        _reprendre(f, sur_main)
        touches.discard(f)      # il suit main désormais, y compris si le push est refusé
        print(f"{f} : changé aussi sur main — la version de main reste.")
    _etat().write_text(json.dumps({**etat, "touches": sorted(touches)}), encoding="utf-8")

    if arrives:
        print(f"{len(arrives)} fichier(s) arrivé(s) sur main pendant le passage, conservé(s).")
    if any(f.endswith(".py") for f in arrives):
        print("::notice::Du code a changé sur main pendant ce passage : résultat calculé avec le "
              "code de départ, le passage suivant utilisera le nouveau.")
    return 0


def conflits() -> int:
    etat = json.loads(_etat().read_text(encoding="utf-8"))
    arrives = _liste("diff", "--name-only", "--no-renames", "-z", etat["depart"], "HEAD")
    deux = _liste("diff", "--cached", "--name-only", "--no-renames", "-z") & arrives
    # news.json est déjà tranché par `rapprocher`.
    deux -= set(FICHIERS_HORS_SEANCE)
    if not deux:
        return 0
    noms = sorted(deux)
    print(f"::warning::Rien n'est publié : {len(noms)} fichier(s) changé(s) à la fois par ce passage "
          f"et sur main ({', '.join(noms[:8])}{'…' if len(noms) > 8 else ''}).")
    return CONFLIT


COMMANDES = {"relever": relever, "rapprocher": rapprocher, "conflits": conflits}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDES:
        sys.exit(f"usage : publication.py {'|'.join(COMMANDES)}")
    sys.exit(COMMANDES[sys.argv[1]]())
