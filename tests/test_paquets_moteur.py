"""Le moteur n'a que ses propres paquets.

28/12/2026 : la lecture des bons du Trésor importait bs4 et pdfplumber, que le
moteur n'installe pas. Tout passait en local, dans la suite et au diagnostic,
qui les avaient ; en production elle aurait échoué à chaque passage, en
silence. On suit donc chaque import du chemin du moteur, y compris ceux écrits
dans une fonction, et on exige qu'il soit dans `requirements_moteur.txt`.
"""

import ast
import re
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent

# Le nom qu'on importe n'est pas toujours celui du paquet.
PAQUET = {"bs4": "beautifulsoup4", "yaml": "pyyaml", "PIL": "pillow", "dateutil": "python-dateutil"}

# Importés sur ce chemin par des fonctions que le moteur n'appelle pas.
HORS_MOTEUR = {
    # Il n'y prend que `compute_indicators` ; le reste sert à fetch_historical_data.yml.
    ("BVCscrap", "pipeline/collect_history_bvcscrap.py"),
}


def _paquets():
    lignes = (RACINE / "requirements_moteur.txt").read_text(encoding="utf-8").splitlines()
    return {x.split("==")[0].lower() for x in lignes if x and x[0] != "#"}


def _local(nom, dossier):
    chemin = nom.replace(".", "/")
    for base in (dossier, RACINE, RACINE / "pipeline"):
        for f in (base / f"{chemin}.py", base / chemin / "__init__.py"):
            if f.exists():
                return f
        if (base / chemin).is_dir():
            return base / chemin
    return None


def _importes(*departs):
    """({paquet tiers: {fichiers qui l'importent}}, fichiers du dépôt suivis)."""
    a_voir, vus, tiers = [RACINE / d for d in departs], set(), {}
    while a_voir:
        f = a_voir.pop()
        if f in vus or f.is_dir():
            continue
        vus.add(f)
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            dossier = f.parent
            if isinstance(n, ast.Import):
                noms = [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                dossier = f.parents[max(n.level, 1) - 1]
                tete = [n.module] if n.module else []
                noms = tete + [".".join(tete + [a.name]) for a in n.names]
            else:
                continue
            for nom in noms:
                racine = nom.split(".")[0]
                local = _local(nom, dossier)
                if local:
                    a_voir.append(local)
                elif not (racine in sys.stdlib_module_names or _local(racine, dossier)
                          or getattr(n, "level", 0)):
                    tiers.setdefault(PAQUET.get(racine, racine).lower(), set()).add(
                        f.relative_to(RACINE).as_posix())
    return tiers, vus


@pytest.mark.parametrize("departs", [
    # Le second est chargé par son chemin, sans `import`, pour les capitalisations.
    ("update_data.py", "tools/comparer_emetteurs.py"),
    # Lancés avant le moteur, avec les mêmes paquets.
    ("pipeline/fetch_news.py", "pipeline/enrich_news.py"),
])
def test_chaque_import_du_moteur_est_installe(departs):
    tiers, _ = _importes(*departs)
    for nom, fichier in HORS_MOTEUR:
        tiers.get(nom.lower(), set()).discard(fichier)
    manquants = {p: sorted(f) for p, f in tiers.items() if f and p not in _paquets()}
    assert not manquants, f"absents de requirements_moteur.txt : {manquants}"


def test_le_chemin_est_vraiment_suivi():
    """Sans cela, un suivi cassé ne trouverait plus rien et passerait toujours."""
    tiers, vus = _importes("update_data.py")
    assert _paquets() <= set(tiers), "un paquet installé pour rien, ou un import non vu"
    assert RACINE / "pipeline/taux_officiels.py" in vus and len(vus) > 40


def test_le_diagnostic_installe_les_paquets_du_moteur_et_rien_d_autre():
    t = (RACINE / ".github/workflows/diag_sources.yml").read_text(encoding="utf-8")
    assert re.findall(r"pip install .*", t) == ["pip install -q -c requirements_verrou.txt -r requirements_moteur.txt"]
