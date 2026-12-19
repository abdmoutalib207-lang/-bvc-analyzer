"""Le bloc JSX de terminal.src.html et le seuil de 500 000 caractères de Babel.

⚠️ Relevé le 04/12/2026 (PR #397), mesuré de nouveau le 08/12/2026 :
au-delà de 500 000 caractères, `@babel/standalone` 7.29.9 passe en sortie
COMPACTE (`format.compact = code.length > 500000`, babel.js) — index.html
change alors en entier (environ −15 000 lignes) sans qu'aucune ligne de la
source n'ait changé de sens. Un premier commentaire de #397 l'avait franchi.

Babel compte en unités UTF-16 (`String.length` en JavaScript) : c'est ce que
mesure ce test, et non le nombre de caractères Python (5 de moins le 08/12,
à cause de caractères hors du plan de base).

Marge demandée : 495 000. ⚠️ Le bloc la dépasse DÉJÀ : 499 580 unités UTF-16
(499 575 caractères) le 08/12/2026. Un test qui échouerait dès 495 000 serait
rouge aujourd'hui sans que rien ne change. Il est donc posé en CLIQUET :
- au-delà de 500 000, échec toujours (la sortie de Babel change) ;
- au-delà de 495 000, échec dès que le bloc GRANDIT par rapport au relevé du
  08/12 — tout ajout au terminal doit d'abord le ramener sous 495 000.
Quand le bloc repasse sous 495 000, abaisser RELEVE_08_12 à 495 000.
"""
from __future__ import annotations

import re
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

SEUIL_BABEL = 500_000      # babel.js : format.compact = code.length > 500000
MARGE = 495_000
RELEVE_08_12 = 495_000     # 499 580 mesurées le 08/12/2026 ; abaissé le 19/12/2026 :
                           # bloc à 487 276 après déplacement de quatre commentaires
                           # dans docs/NOTES_TERMINAL.md


def _taille_bloc_jsx() -> int:
    s = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
    blocs = re.findall(r'<script[^>]*type="text/babel"[^>]*>([\s\S]*?)</script>', s)
    assert len(blocs) == 1, f"{len(blocs)} blocs JSX : tools/compiler_terminal.js n'en attend qu'un"
    return len(blocs[0].encode("utf-16-le")) // 2


def test_le_bloc_jsx_reste_sous_le_seuil_de_babel():
    n = _taille_bloc_jsx()
    assert n <= SEUIL_BABEL, (
        f"Le bloc JSX de terminal.src.html fait {n:,} unités UTF-16, au-delà des "
        f"{SEUIL_BABEL:,} où Babel passe en sortie compacte : index.html serait réécrit "
        f"en entier. Retirer du terminal avant d'ajouter (sortir une fonctionnalité du "
        f"fichier, raccourcir des commentaires).".replace(",", " "))


def test_le_bloc_jsx_garde_sa_marge_de_5000_caracteres():
    n = _taille_bloc_jsx()
    assert n <= max(MARGE, RELEVE_08_12), (
        f"Le bloc JSX de terminal.src.html fait {n:,} unités UTF-16 : au-delà de la marge "
        f"de {MARGE:,} (seuil de Babel : {SEUIL_BABEL:,}), et plus qu'au relevé du 08/12/2026 "
        f"({RELEVE_08_12:,}). Le ramener sous {MARGE:,} avant tout ajout au terminal."
        .replace(",", " "))
