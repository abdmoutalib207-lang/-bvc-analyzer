"""Textes de l'écran qui disaient faux (audit du 31/12/2026 : SCORE-01, M04, STAT-01, STAT-02, M03).

Chaque cas échoue sur la version d'avant ; la règle derrière : un texte dit la date, l'unité
et ce qui a été écarté du chiffre qu'il accompagne.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from pipeline import briefing, mesure_courante as mc, seance_marche  # noqa: E402
from pipeline.marches_mondiaux import GROUPES  # noqa: E402

SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")


def _bloc(debut, fin):
    i = SRC.index(debut)
    return SRC[i:SRC.index(fin, i)]


def test_l_aide_du_score_dit_la_semaine_close():
    for nom, fin in (("const Weights=", "const Guide="), ("const Guide=", "\n// ──")):
        b = _bloc(nom, fin)
        assert "il décrit la situation du titre {semaineDite(fin)}" in b, nom
        assert "situation du titre à la dernière séance" not in b
    assert "<Weights fin={finSemaineScore(rows)}/>" in SRC
    assert "fin={finSemaineScore(rows)}/>}" in SRC[SRC.index("<Guide "):]


def _unites_ecran():
    m = re.search(r"const UNITES_MATIERES=(\{.*?\});", SRC, re.S)
    return json.loads(m.group(1))


def test_chaque_matiere_premiere_porte_son_unite():
    assert _unites_ecran() == seance_marche.UNITES
    suivies = {t for g, att in GROUPES if g == "Matières premières" for t, _ in att}
    suivies |= {t for t, _ in seance_marche.MATIERES_TV}
    assert suivies <= set(seance_marche.UNITES), suivies - set(seance_marche.UNITES)
    assert "contrat à terme ·" in _bloc("const SourceCotation=", "// ──")


def test_le_briefing_ecrit_l_unite():
    t = briefing.texte({"constats": [], "matieres": [
        {"ticker": "COMEX:GC1!", "nom": "Or", "valeur": 3596.7, "devise": "USD",
         "variation_pct": 1.79, "horodatage_utc": "2026-12-31T22:25:58Z"}]})
    assert "USD/once" in t and "contrat à terme" in t


def test_les_rendements_sur_plusieurs_seances_sont_dits():
    b = _bloc("const RisqueMesure=", "// ── FICHE")
    assert "rd.sur_plusieurs_seances" in b and "couvrant plusieurs séances" in b


def test_la_page_actualites_retire_les_doublons():
    assert "setAllNews(dedoublonnerArticles(d.articles))" in SRC


def test_un_titre_non_lisible_le_dit_sous_son_score():
    assert "muet: techniqueMuette(r)" in (RACINE / "fiche_essentiel.js").read_text(encoding="utf-8")
    assert "score-sans-lecture" in _bloc("const ScoreBVC=", "const RisqueMesure=")


# ── La période de la mesure ────────────────────────────────────────────────

def test_la_derniere_semaine_a_vingt_seances_de_recul():
    p = mc.lire()
    serie = sorted(json.loads((RACINE / "pipeline/masi_history.json").read_text(encoding="utf-8"))["seances"])
    jours = [d for d in serie if p["periode"]["calendrier_du"] <= d <= p["periode"]["calendrier_au"]]
    i = jours.index(p["periode"]["derniere_semaine"])
    assert i + p["horizon_seances"] < len(jours), "une entrée sans recul ne peut pas être mesurée"
    assert any("le MASI sans" in x for x in p["reserves"])


def _masi(tmp_path, jours):
    f = tmp_path / "masi.json"
    f.write_text(json.dumps({"seances": {d: 1.0 for d in jours}}))
    return f


def test_une_date_qui_ne_recoupe_pas_est_refusee(tmp_path):
    from datetime import date, timedelta
    jours = [(date(2026, 1, 5) + timedelta(days=7 * s + j)).isoformat() for s in range(8) for j in range(5)]
    cal = {"du": jours[0], "au": jours[-1], "seances": 40}
    f = _masi(tmp_path, jours)
    assert mc.derniere_semaine_mesurable(cal, 20, 4, f) == jours[19]
    with pytest.raises(ValueError):
        mc.derniere_semaine_mesurable(cal, 20, 5, f)
    with pytest.raises(ValueError):
        mc.derniere_semaine_mesurable({**cal, "seances": 41}, 20, 4, f)


# ── Le motif de la performance annuelle ────────────────────────────────────

def _absences(masi):
    b = briefing.composer({"masi": masi, "tickers": []})
    return " | ".join(b["non_mesurable"])


def test_le_briefing_dit_le_vrai_motif_de_l_annee():
    perimee = "base annuelle de la source différente de la clôture de fin décembre enregistrée"
    t = _absences({"value": 1.0, "asof": "2027-01-04", "ytd_pct": None, "ytd_motif": perimee})
    assert perimee in t and "ne l'a pas servie" not in t
    assert "ne l'a pas servie" in _absences({"value": 1.0, "asof": "2027-01-04", "ytd_pct": None})


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_la_semaine_dite_porte_sa_date():
    code = "\n".join(re.search(rf"^const {n}=.*$", SRC, re.M).group(0)
                     for n in ("jjmm", "jjmmaaaa", "finSemaineScore", "semaineDite"))
    code += ("\nconst f=finSemaineScore([{score_bvc:{semaine:{fin:'2026-12-25'}}},{},"
             "{score_bvc:{semaine:{fin:'2026-12-31'}}}]);console.log(semaineDite(f));console.log(semaineDite(null));")
    out = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout.splitlines()
    assert out[0] == "à la clôture de la dernière semaine terminée (31/12/2026), pas à la séance du jour"
    assert out[1] == "à la clôture de la dernière semaine terminée, pas à la séance du jour"
