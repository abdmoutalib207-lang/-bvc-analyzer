#!/usr/bin/env python3
"""Garde de publication avec quarantaine par titre — lot 1b-2 (19/12/2026).

POURQUOI
────────
Du 05/11 au 18/12, 52 passages du moteur ont été refusés par la garde (la
suite de tests entière sur le data.json généré). Quand le contrôle fautif ne
portait que sur UN titre (STK le 09/11, CMT le 27/11, LPH le 11/12), le refus
privait tout le marché de sa séance pour une ligne
(docs/POST_MORTEMS_MOTEUR_2026-11_2026-12.md). Décision de Noureddine du
19/12 : ce titre est mis en quarantaine et le reste publie, avec trois
garde-fous — visible à l'écran, un plafond, une alerte.

CE QUE FAIT CE MODULE (remplace l'appel direct à pytest dans update_bvc)
─────────────────────────────────────────────────────────────────────────
  1. lance la garde (`pytest -m "not registre_exterieur"`) ; si elle passe,
     rien d'autre ne se produit ;
  2. sinon, lit chaque test en échec dans le rapport JUnit et relève les titres
     que son message NOMME (symboles du data.json, en mots entiers) ;
  3. bloque tout — comme avant — si un test en échec est un contrôle de
     MARCHÉ (`TESTS_DE_MARCHE`), s'il ne nomme aucun titre, ou si plus de
     `PLAFOND` titres sont en cause ;
  4. sinon remet ces titres à leur dernier état publié (chandelles et cache du
     commit publié) et relance le MOTEUR avec `BVC_QUARANTAINE` : leurs
     cotations du jour sont écartées, la chaîne de repli (R3) leur rend le
     dernier cours connu, `stale` et daté — le terminal affiche alors le badge
     « ⚠ JJ/MM » déjà en place pour tout cours périmé ;
  5. relance la garde ENTIÈRE. Si elle passe, la publication part, la
     quarantaine est inscrite au journal `pipeline/quarantaines.json` et
     signalée (sortie `quarantaine` du pas, puis alerte du workflow). Sinon,
     on bloque : un retour à l'état publié qui ne suffit pas ne relevait pas
     d'un titre.

LE PLAFOND : 3 TITRES — mesuré, pas choisi
──────────────────────────────────────────
Sur les incidents du 04/11 au 18/12, les contrôles portant sur des titres
précis en mettaient en cause 1 ou 2 (STK ; un titre ; CMT et ADH ; NRJ ;
LPH). Ceux qui venaient de la SOURCE en touchaient 6 ou plus (6 MASI 1
périmés le 09/12, 27 bougies BMCE le 11/12, 37 titres gelés le 16/11,
64 titres mal datés le 06/11). Tout seuil de 2 à 5 sépare les deux familles ;
3 laisse une marge d'un titre au-dessus du plus grand cas « titre » observé
et de trois sous le plus petit cas « source ». « Environ 5 » demandé le
19/12 ; 5 n'aurait laissé AUCUNE marge sous les 6 MASI 1 du 09/12.

Ne touche à aucun score (R8), à aucun registre (R2, R11).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DATA = RACINE / "data.json"
CACHE = RACINE / "pipeline" / "historical_data.json"
JOURNAL = RACINE / "pipeline" / "quarantaines.json"

PLAFOND = 3

# La liste courte et écrite des contrôles de MARCHÉ : leur échec ne se règle
# jamais en écartant des titres. Préfixes de l'identifiant pytest.
TESTS_DE_MARCHE = (
    "tests/test_regles_donnees.py::test_r1_univers_complet",
    "tests/test_regles_donnees.py::test_masi1_pas_massivement_perime",
    "tests/test_regles_donnees.py::test_masi_coherent",
    "tests/test_seance_fantome.py",
    "tests/test_cliquet_seance.py",
)

GARDE = ["-m", "pytest", "-p", "no:cacheprovider", "--tb=short", "-q",
         "-m", "not registre_exterieur"]


# ── lecture des échecs ──────────────────────────────────────────────────────

def lire_junit(chemin: Path) -> list[dict]:
    """Tests en échec ou en erreur : [{id, texte}]. `id` au format pytest
    (`tests/x.py::test_y[param]`)."""
    echecs = []
    for cas in ET.parse(chemin).getroot().iter("testcase"):
        fautes = [e for e in cas if e.tag in ("failure", "error")]
        if not fautes:
            continue
        texte = "\n".join(filter(None, [(f.get("message") or "") + "\n" + (f.text or "")
                                        for f in fautes]))
        echecs.append({"id": _identifiant(cas), "texte": texte})
    return echecs


def _identifiant(cas) -> str:
    """`tests/x.py::Classe::test_y[p]` depuis `classname` (« tests.x.Classe ») :
    pytest n'écrit pas l'attribut `file`. Le module est la dernière partie qui
    commence par « test_ » ; ce qui suit est la classe."""
    parties = (cas.get("classname") or "").split(".")
    i = max((k for k, p in enumerate(parties) if p.startswith("test_")), default=len(parties) - 1)
    return "::".join(["/".join(parties[:i + 1]) + ".py", *parties[i + 1:], cas.get("name") or ""])


# Une liste tronquée par le message (« et 30 autres », « 30 more items »)
# nomme peu de titres pour beaucoup d'affectés : le plafond doit le voir.
_RESTE = re.compile(r"(\d+)\s+(?:autres|more items?)\b")


def titres_nommes(texte: str, univers: set[str]) -> set[str]:
    """Symboles de l'univers cités en mots entiers dans `texte`."""
    mots = set(re.findall(r"(?<![A-Za-z0-9_])[A-Z][A-Z0-9]{1,5}(?![A-Za-z0-9_])", texte))
    return mots & univers


def decider(echecs: list[dict], univers: set[str], plafond: int = PLAFOND) -> dict:
    """{"titres": {sym: [tests]}} si la quarantaine est possible, sinon
    {"bloque": motif}. Pure."""
    if not echecs:
        return {"bloque": "aucun test en échec lisible dans le rapport"}
    par_titre: dict[str, list[str]] = {}
    for e in echecs:
        if any(e["id"].startswith(m) for m in TESTS_DE_MARCHE):
            return {"bloque": f"contrôle de marché en échec : {e['id']}"}
        noms = titres_nommes(e["texte"], univers)
        if not noms:
            return {"bloque": f"échec qui ne nomme aucun titre : {e['id']}"}
        reste = max((int(n) for n in _RESTE.findall(e["texte"])), default=0)
        if len(noms) + reste > plafond:
            return {"bloque": f"{e['id']} : {len(noms)} titres nommés et {reste} autres "
                              f"(plafond {plafond})"}
        for s in noms:
            par_titre.setdefault(s, []).append(e["id"])
    if len(par_titre) > plafond:
        return {"bloque": f"{len(par_titre)} titres en cause (plafond {plafond}) : "
                          f"{sorted(par_titre)} — problème probable à la source"}
    return {"titres": {s: sorted(set(t)) for s, t in sorted(par_titre.items())}}


# ── retour à l'état publié ──────────────────────────────────────────────────

def _git_show(chemin: str, ref: str = "HEAD") -> str | None:
    r = subprocess.run(["git", "show", f"{ref}:{chemin}"], cwd=RACINE,
                       capture_output=True, text=True, check=False)
    return r.stdout if r.returncode == 0 else None


# Tout ce que le moteur ÉCRIT, remis tel que publié avant de le relancer : le
# second passage doit partir de l'état publié, comme un passage ordinaire, et
# non du fichier que la garde vient de refuser. Relecture du 19/12 : relancé
# sur le data.json refusé, le moteur y aurait repris le prix contesté par son
# repli `data_json_precedent`, et `_cliquet_volume` comme `marche_history` y
# auraient comparé leurs valeurs. Les actualités (écrites AVANT le moteur) ne
# sont pas touchées.
ECRITS_PAR_LE_MOTEUR = (
    "data.json", "pipeline/candles", "pipeline/historical_data.json",
    "pipeline/masi_history.json", "pipeline/marche_history.json",
    "pipeline/score_history.json", "pipeline/seance_marche.json",
    "snapshot_cloture.json", "briefing.json", "briefing_hebdo.json",
    "briefing_mijournee.json", "briefing_cloture.json", "briefings",
    "datasets/figures_publiees.json",
)


def sans_etat_publie(titres: list[str], ref: str = "HEAD") -> list[str]:
    """Titres sans chandelles au commit publié : aucun état où revenir."""
    return [s for s in titres if _git_show(f"pipeline/candles/{s}.json", ref) is None]


def remettre_a_l_etat_publie(ref: str = "HEAD") -> list[str]:
    """Remet à `ref` les fichiers suivis qu'écrit le moteur. Rend la liste."""
    suivis = subprocess.run(["git", "ls-files", "--", *ECRITS_PAR_LE_MOTEUR], cwd=RACINE,
                            capture_output=True, text=True, check=True).stdout.split()
    if suivis:
        subprocess.run(["git", "checkout", ref, "--", *suivis], cwd=RACINE, check=True)
    return suivis


# ── journal et alerte ───────────────────────────────────────────────────────

def journaliser(seance: str, titres: dict, chemin: Path = JOURNAL, maintenant=None) -> dict:
    """Ajoute une ligne au journal des quarantaines (une par passage)."""
    j = json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else {
        "_note": "Quarantaines par titre posées par pipeline/quarantaine_titres.py "
                 "(lot 1b-2). Une ligne par passage publié avec quarantaine.",
        "passages": []}
    ligne = {"seance": seance,
             "horodatage": (maintenant or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
             "run": os.environ.get("GITHUB_RUN_NUMBER"),
             "titres": titres}
    j["passages"].append(ligne)
    chemin.write_text(json.dumps(j, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ligne


def _sortie_github(cle: str, valeur: str) -> None:
    f = os.environ.get("GITHUB_OUTPUT")
    if f:
        with open(f, "a", encoding="utf-8") as h:
            h.write(f"{cle}={valeur}\n")


# ── orchestration ───────────────────────────────────────────────────────────

def _garde(rapport: Path, args: list[str]) -> int:
    return subprocess.run([sys.executable, *GARDE, f"--junitxml={rapport}", *args],
                          cwd=RACINE, check=False).returncode


def _moteur(quarantaine: dict) -> int:
    commande = os.environ.get("BVC_QUARANTAINE_MOTEUR") or f"{sys.executable} update_data.py"
    env = {**os.environ, "BVC_QUARANTAINE": json.dumps(quarantaine, ensure_ascii=False)}
    rc = subprocess.run(commande, shell=True, cwd=RACINE, env=env, check=False).returncode
    if rc == 0:
        # Même synchronisation du cache que le pas qui suit le moteur dans
        # update_bvc : une bougie réécrite rend son entrée obsolète.
        modifies = subprocess.run(["git", "diff", "--name-only", "--", "pipeline/candles/*.json"],
                                  cwd=RACINE, capture_output=True, text=True, check=False).stdout
        tickers = sorted({Path(l).stem for l in modifies.split()})
        if tickers:
            rc = subprocess.run([sys.executable, "pipeline/recalculer_cache.py", "--sync-ajouts",
                                 *tickers, "--ecrire"], cwd=RACINE, check=False).returncode
    if rc == 0 and not os.environ.get("BVC_QUARANTAINE_MOTEUR"):
        # Et les figures, qui lisent les chandelles : même règle que leur pas
        # dans update_bvc — un échec restaure le fichier publié, sans bloquer.
        if subprocess.run([sys.executable, "pipeline/figures_publiees.py"], cwd=RACINE,
                          check=False).returncode != 0:
            subprocess.run(["git", "checkout", "--", "datasets/figures_publiees.json"],
                           cwd=RACINE, check=False)
    return rc


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    dossier = Path(os.environ.get("RUNNER_TEMP") or "/tmp")
    r1 = dossier / "garde_1.xml"
    if _garde(r1, args) == 0:
        return 0

    univers = {t["symbol"] for t in json.loads(DATA.read_text(encoding="utf-8"))["tickers"]}
    decision = decider(lire_junit(r1), univers)
    if "bloque" in decision:
        print(f"::error::Garde : publication bloquée — {decision['bloque']}")
        return 1

    titres = decision["titres"]
    seance = str((json.loads(DATA.read_text(encoding="utf-8")).get("masi") or {}).get("asof") or "")[:10]
    orphelins = sans_etat_publie(list(titres))
    if orphelins:
        print(f"::error::Garde : publication bloquée — {orphelins} sans état publié où revenir")
        return 1
    print(f"::warning::Garde : quarantaine de {', '.join(titres)} — {titres}")
    remis = remettre_a_l_etat_publie()
    print(f"Retour à l'état publié de {len(remis)} fichier(s) écrits par le moteur")
    quarantaine = {s: {"motif": "garde", "tests": t, "seance_refusee": seance}
                   for s, t in titres.items()}
    if _moteur(quarantaine) != 0:
        print("::error::Garde : le moteur relancé en quarantaine a échoué — publication bloquée")
        return 1

    if _garde(dossier / "garde_2.xml", args) != 0:
        print("::error::Garde : refus maintenu après quarantaine — publication bloquée")
        return 1

    ligne = journaliser(seance, titres)
    _sortie_github("quarantaine", ",".join(titres))
    print(f"::warning::Publication avec quarantaine : {json.dumps(ligne, ensure_ascii=False)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
