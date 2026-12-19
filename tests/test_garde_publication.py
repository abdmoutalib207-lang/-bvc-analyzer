"""Garde de publication d'update_bvc : une seule exclusion, et elle reste étroite.

29/11/2026, accord d'Abd Moutalib. Le 27/11, un dépôt AMMC publié le jour même
a suspendu la publication des cours : le test qui le classait relit
`pipeline/depots_ammc.json`, un registre alimenté par le monde extérieur. Les
tests marqués `registre_exterieur` ne bloquent plus la publication ; tous les
autres la bloquent toujours, y compris ceux qu'on ajoutera.

Ce fichier empêche l'exclusion de grandir en silence : la liste des tests
marqués est figée ici (l'étendre est une décision), et aucun d'eux ne peut lire
un fichier de cotation.
"""
import ast
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
WORKFLOW = RACINE / ".github" / "workflows" / "update_bvc.yml"

MARQUES_ATTENDUS = {
    ("test_actualites_emetteurs.py", "test_les_depots_du_regulateur_sont_rattaches_a_leur_emetteur"),
    ("test_file_attente_toutes_natures.py", "test_classement_des_depots_reels"),
    ("test_file_attente_toutes_natures.py", "test_file_reelle_coherente"),
    ("test_news_enrichment.py", "test_sur_le_flux_reel_le_regulateur_ne_tombe_jamais_au_rang_le_plus_bas"),
}

# Ce qu'un test exclu de la garde ne doit jamais lire : les fichiers de cotation.
FICHIERS_DE_COTATION = ("data.json", "candles", "historical_data", "figures_publiees",
                        "score_bvc", "snapshot_cloture", "marche_history")


def _marques():
    out = {}
    for f in sorted((RACINE / "tests").glob("test_*.py")):
        arbre = ast.parse(f.read_text(encoding="utf-8"))
        for n in ast.walk(arbre):
            if not isinstance(n, ast.FunctionDef):
                continue
            for d in n.decorator_list:
                if "registre_exterieur" in ast.unparse(d):
                    out[(f.name, n.name)] = ast.get_source_segment(f.read_text(encoding="utf-8"), n)
    return out


def test_la_liste_des_tests_exclus_est_celle_decidee():
    assert set(_marques()) == MARQUES_ATTENDUS


def test_aucun_test_exclu_ne_lit_un_fichier_de_cotation():
    for (f, nom), source in _marques().items():
        for motif in FICHIERS_DE_COTATION:
            assert motif not in source, f"{f}::{nom} lit {motif} : il doit rester dans la garde"


def test_controle_negatif_un_test_de_cotation_serait_refuse():
    source = 'def test_x():\n    json.loads((RACINE / "data.json").read_text())'
    assert any(m in source for m in FICHIERS_DE_COTATION)


def test_la_garde_bloque_tout_le_reste_et_n_avertit_que_pour_l_exclu():
    wf = WORKFLOW.read_text(encoding="utf-8")
    debut = wf.index("- name: Contrôles bloquants sur le fichier généré")
    fin = wf.index("- name:", debut + 10)
    etape = wf[debut:fin]
    # Depuis le lot 1b-2 (19/12/2026), la suite bloquante est lancée par
    # l'orchestrateur de quarantaine, qui l'exécute avec la même exclusion.
    assert "\n          python pipeline/quarantaine_titres.py\n" in etape
    from pipeline.quarantaine_titres import GARDE
    assert GARDE[-2:] == ["-m", "not registre_exterieur"]
    assert "--tb=short" in GARDE and "pytest" in GARDE
    # la seule commande tolérante est celle des registres extérieurs
    lignes = [ln.strip() for ln in etape.splitlines() if "python -m pytest" in ln]
    assert len(lignes) == 1
    tolerante = lignes[0]
    assert tolerante.startswith("python -m pytest --tb=short -q -m registre_exterieur")
    assert "|| echo" in etape.split(tolerante, 1)[1].splitlines()[1]
    assert "continue-on-error" not in etape
