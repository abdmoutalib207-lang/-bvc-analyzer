"""Les agents apprennent de leur travail — décision d'Abd Moutalib du 02/12/2026.

Un agent ne garde rien d'une mission à l'autre. L'apprentissage passe par
l'écrit : chaque agent a une mémoire (`.claude/memory/agents/<nom>.md`), la lit
au démarrage et la complète à la fin. Ce test empêche qu'un agent ajouté plus
tard échappe à la règle, ou qu'une mémoire soit supprimée en silence.
"""
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
AGENTS = sorted(p for p in (RACINE / ".claude" / "agents").glob("*.md") if p.name != "README.md")
MEMOIRES = RACINE / ".claude" / "memory" / "agents"


def test_il_y_a_des_agents():
    assert len(AGENTS) >= 13


def test_chaque_agent_a_sa_memoire_et_la_consigne_de_s_en_servir():
    for a in AGENTS:
        texte = a.read_text(encoding="utf-8")
        memoire = MEMOIRES / a.name
        assert memoire.exists(), f"{a.name} : mémoire absente ({memoire})"
        assert "## Apprendre de son travail" in texte, f"{a.name} : section d'apprentissage absente"
        assert f".claude/memory/agents/{a.name}" in texte, f"{a.name} : ne renvoie pas à SA mémoire"
        assert "SUIVI_RELECTURES.md" in texte


def test_aucune_memoire_orpheline():
    noms = {a.name for a in AGENTS}
    for m in MEMOIRES.glob("*.md"):
        assert m.name in noms, f"mémoire sans agent : {m.name}"


def test_le_suivi_des_relectures_existe_et_distingue_releve_et_decision():
    suivi = (RACINE / ".claude" / "memory" / "SUIVI_RELECTURES.md").read_text(encoding="utf-8")
    assert "Erreurs de relevé" in suivi and "Erreurs de décision" in suivi


def test_controle_negatif_un_agent_sans_section_serait_refuse():
    texte = "---\nname: x\n---\nTu es un agent sans mémoire."
    assert "## Apprendre de son travail" not in texte
