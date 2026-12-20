"""La méthode de travail est partagée par toute l'équipe — et le reste.

Demande d'Abd Moutalib (19/12/2026), accord sur la mise en place le
20/12/2026 : chaque session et chaque agent doit apprendre la façon de
travailler du projet. Un agent repart de zéro à chaque session ; ce qui
persiste est ce qui est écrit ET relu. Ce test échoue si le renvoi disparaît.

Ce que ce test garde :
  · `docs/METHODE_DE_TRAVAIL.md` et `.claude/memory/DECISIONS.md` existent ;
  · chacun des agents permanents renvoie aux deux, juste après son en-tête ;
  · CLAUDE.md et le README de l'équipe y renvoient ;
  · la méthode garde ses étapes clés (pièce, « n.s. », R8, accord, consigne).
"""
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
METHODE = RACINE / "docs" / "METHODE_DE_TRAVAIL.md"
DECISIONS = RACINE / ".claude" / "memory" / "DECISIONS.md"
AGENTS = sorted(p for p in (RACINE / ".claude" / "agents").glob("*.md") if p.name != "README.md")


def test_les_deux_fichiers_existent():
    assert METHODE.is_file() and DECISIONS.is_file()


def test_chaque_agent_y_renvoie_avant_d_agir():
    assert len(AGENTS) >= 13
    for p in AGENTS:
        s = p.read_text(encoding="utf-8")
        corps = s[s.index("\n---\n", 4) + 5:]
        tete = corps.lstrip()[:400]                      # juste après l'en-tête
        assert "docs/METHODE_DE_TRAVAIL.md" in tete, p.name
        assert ".claude/memory/DECISIONS.md" in tete, p.name


def test_claude_md_et_readme_y_renvoient():
    for p in (RACINE / "CLAUDE.md", RACINE / ".claude" / "agents" / "README.md"):
        s = p.read_text(encoding="utf-8")
        assert "docs/METHODE_DE_TRAVAIL.md" in s and ".claude/memory/DECISIONS.md" in s, p.name


def test_la_methode_garde_ses_etapes_cles():
    s = METHODE.read_text(encoding="utf-8")
    for x in ("Chaque chiffre a sa pièce", "« n.s. » motivé", "(R8)", "accord écrit",
              "Rendre compte en trois parties", "390 px", "Consigner", "jamais\n   de source"):
        assert x in s, x


def test_le_journal_a_le_format_attendu():
    lignes = [l for l in DECISIONS.read_text(encoding="utf-8").splitlines() if l.startswith("| ") and "/20" in l]
    assert lignes
    for l in lignes:
        assert l.count("|") == 5, l                      # date | décision | conséquence | PR
