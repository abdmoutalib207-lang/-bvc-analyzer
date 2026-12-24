"""Alertes et notes de méthode (24/12/2026).

Question d'Abd Moutalib : pourquoi nos fiches portent-elles tant de réserves ?
Parce que « le point sépare les milliers » et « conclusion sous réserve » avaient
le même signe orange. Une alerte parle de la société ; une note, de la lecture.
Règle : rien ne disparaît, et rien ne se range en note sans avoir été classé.
"""
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from pipeline import etats_publies as E  # noqa: E402
from pipeline import fiche_comptes as F  # noqa: E402

JEU = F.charger()["s1"]
ALERTES = F.charger_alertes()
AVANT = {t: r for t, r in JEU.get("_avant_fusion", {}).items() if isinstance(r, dict)}
RELEVES = {**AVANT, **JEU["titres"]}


def _brut(t):
    return F.comptes_s1(t, RELEVES[t], alertes={})


def test_chaque_reserve_du_releve_est_classee_et_a_jour():
    for t in RELEVES:
        r = _brut(t)["reserves"]
        if r:
            assert t in ALERTES["titres"], f"{t} : réserve non classée dans pipeline/alertes_fiches.json"
            assert ALERTES["titres"][t]["empreinte"] == F.empreinte_notes(r), \
                f"{t} : texte changé, relire puis empreinte {F.empreinte_notes(r)}"


def test_aucun_texte_perdu_et_les_chiffres_ne_bougent_pas():
    for t in RELEVES:
        a, b = _brut(t), F.comptes_s1(t, RELEVES[t])
        assert (a["lignes"], a["sources"]) == (b["lignes"], b["sources"]), t
        gardes = [x["texte"] for x in b["reserves"] + b["precisions"]]
        assert all(x["texte"] in gardes for x in a["reserves"] + a["precisions"]), t


def test_un_texte_nouveau_redevient_une_reserve():
    r = dict(RELEVES["ADI"], base=RELEVES["ADI"]["base"] + " ⚠️ fait nouveau")
    b = F.comptes_s1("ADI", r)
    assert any("fait nouveau" in x["texte"] for x in b["reserves"])
    assert F.charger_alertes(RACINE / "absent.json") == {}


def _nombres(t):
    return {n.replace(",", ".").rstrip(".") for n in re.findall(r"\d+(?:[.,]\d+)?", re.sub(r"(?<=\d) (?=\d{3})", "", t))}


def test_une_alerte_est_courte_sourcee_et_ses_chiffres_viennent_du_releve():
    n = 0
    for t, c in ALERTES["titres"].items():
        permis = _nombres(json.dumps(RELEVES[t], ensure_ascii=False))
        permis |= {f"{float(x) / 1000:.1f}" for x in permis if float(x) >= 1000}      # KMAD → MDH
        permis |= {f"{float(x):.1f}" for x in permis if "." in x}
        for a in c["alertes"]:
            n += 1
            assert len(a["texte"]) <= 260 and "⚠" not in a["texte"], (t, a["texte"])
            assert a["source"].startswith("https://www.ammc.ma/"), t
            assert _nombres(a["texte"]) <= permis, (t, _nombres(a["texte"]) - permis)
    assert n >= 22


def test_la_reserve_des_commissaires_passe_en_tete():
    cac = [t for t, c in ALERTES["titres"].items()
           if any(a["libelle"] == "Réserve des commissaires aux comptes" for a in c["alertes"])]
    assert sorted(cac) == ["ADI", "M2M", "MDP", "STR"]
    for t in cac:
        assert F.comptes_s1(t, RELEVES[t])["reserves"][0]["libelle"] == "Réserve des commissaires aux comptes"


def test_etats_financiers_ce_qui_change_la_lecture_reste_une_alerte():
    for x in ("Non comparable à 2024 : la comptabilisation a changé.", "rupture de série : IFRS 17",
              "Signe à relire : le relevé signale un nombre sans signe",
              "Le document suivant imprime 12 : changement de méthode. Valeur du dépôt d'origine conservée.",
              "Dette nette comprend des dettes de location non isolées dans la pièce."):
        assert E._est_alerte(x), x
    for x in ("Retraité au comparatif du dépôt suivant : 2 843 ; la valeur du dépôt d'origine est conservée.", E.R_SOCIAL, E.R_COMPARATIF, E.R_PRESUME, "Page image, lue sur le rendu ; colonne comparative des comptes 2018."):
        assert not E._est_alerte(x), x
