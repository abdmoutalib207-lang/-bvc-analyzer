"""En-tête de fiche : l'essentiel AVANT le Score BVC (13/11/2026).

Audit externe du 12/11/2026 : « le gros score coloré attire l'œil avant la
date du cours, le montant échangé et la réserve principale. Je mettrais ces
trois informations en haut de chaque fiche. »

Ce qui est vérifié :
1. dans la fiche, l'en-tête vient après la ligne du cours et AVANT le score ;
2. il rend, dans l'ordre, la date, le montant, la réserve — lus tels que le
   moteur les publie (`_meta.prix_asof`, `echange_dh`, réserves publiées) ;
3. la réserve unique suit l'ordre convenu, exécutée sous node ;
4. le score n'a pas bougé (taille, couleur) et aucun mot d'action n'entre.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")


def _bloc(src: str, debut: str) -> str:
    i = src.index(debut)
    j = src.index("{", i)
    p = 0
    for k in range(j, len(src)):
        if src[k] == "{":
            p += 1
        elif src[k] == "}":
            p -= 1
            if p == 0:
                return src[i:k + 1]
    raise AssertionError(f"accolade non refermée après {debut!r}")


JS = (RACINE / "fiche_essentiel.js").read_text(encoding="utf-8")
DETAIL = SRC[SRC.index("const Detail=({rows,sel,setSel"):]
# Depuis le 25/12/2026, l'en-tête est le début de FicheEssentiel, jusqu'au graphique.
EN_TETE = JS[JS.index("function FicheEssentiel("):JS.index("graphique && feH(")]


# ── 1. place dans la fiche ───────────────────────────────────────────────────

def test_en_tete_entre_le_cours_et_le_score():
    cours, date = JS.index('className: "fe-prix"'), JS.index('className: "fe-date"')
    reserve, score = JS.index('className: "fe-reserve"'), JS.index('className: "fe-score"')
    assert cours < date < reserve < score
    # une seule fois, et par titre (ses plis ouverts ne survivent pas à un changement de titre)
    assert DETAIL.count("<FicheEssentiel key={sym} r={r} price={price} seance={seance}") == 1


def test_la_derniere_seance_vient_des_dates_publiees():
    assert "const seance=useMemo(()=>rows.reduce(" in DETAIL
    assert "meta(x).asof" in DETAIL


# ── 2. les trois éléments, dans l'ordre ──────────────────────────────────────

def test_date_du_cours_et_pastille_reutilisee():
    assert "m.asof" in EN_TETE and "lc.complet)" in EN_TETE
    # cours ancien : la pastille ⚠ JJ/MM existante, pas une nouvelle
    assert 'feH(Perime, { r, force: true, prefixe: !m.asof ? "cours " : lc.etat === "cloture" ? "clôture du " : "cours du "' in EN_TETE
    assert "ancien = m.stale || (!!m.asof && !!seance && m.asof < seance)" in EN_TETE
    # Perime sans props garde son comportement d'avant : seulement si stale
    assert "if(!m.stale&&!force)return null;" in SRC[SRC.index("const Perime="):][:400]


def test_montant_publie_sinon_quantite_sinon_non_echange():
    # Le montant publié ; à défaut des TITRES dits tels (volumeCourt) ; rien n'est
    # reconstitué : ni cours × volume, ni médiane.
    i = [EN_TETE.index(x) for x in ("montantEntier(r.echange_dh)", "volumeCourt(r)", "non échangé à cette séance")]
    assert i == sorted(i)
    assert "price * r.vol" not in EN_TETE and "echange_median_dh" not in EN_TETE


def test_la_reserve_se_lit_en_entier():
    """Affichée en toutes lettres ; celle qui porte sur le P/B ou le BPA est
    signalée à côté de son chiffre, et dite dans l'explication."""
    assert "reserve.texte" in EN_TETE and "WebkitLineClamp" not in EN_TETE
    assert "reserve && !reserve.sur &&" in EN_TETE and "⚠ avec réserve" in EN_TETE
    assert '${marque("pe")}' in JS and '${marque("pb")}' in JS
    assert "m.pb_reserve?`" in SRC and "r.bpa_reserve?`" in SRC


# ── 3. la réserve unique, exécutée ───────────────────────────────────────────

def _reserves(rows):
    node = shutil.which("node")
    if not node:                                    # pragma: no cover
        pytest.skip("node absent de cette machine")
    meta = _bloc(SRC, "const meta=r=>")
    rp = _bloc(SRC, "const reservePrincipale=r=>")
    res = _bloc(SRC, "const reserveEnTete=r=>")
    jj = SRC[SRC.index("const jjmm=d=>"):].split("\n", 1)[0]
    script = (jj + "\n" + meta + ";\n" + rp + ";\n"
              + res + ";\nconsole.log(JSON.stringify(%s.map(reserveEnTete)));"
              % json.dumps(rows))
    r = subprocess.run([node, "-"], input=script, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_l_en_tete_ne_dit_que_les_vrais_doutes():
    """24/12/2026 (lot 3) : ce qui manque à la note interne (ROIC, équivalent bancaire, dette
    nette non publiée) mettait un avertissement orange sur 25 fiches dont les chiffres sont bons."""
    m = {"_meta": {"confidence": 5}}
    muets = [{**m, "note_fond": {"composantes": {k: {"note": None, "motif": x}}}}
             for k, x in (("qualite", "ROIC non calculé"), ("bilan", "dette nette non publiée"),
                          ("qualite", "financière : équivalent bancaire"))]
    muets.append({**m, "note_fond": {"composantes": {"qualite": {"note": 5, "reserve": "Couverture Bucket 3 : x"}}}})
    parle = {**m, "note_fond": {"composantes": {"bilan": {"note": None, "motif": "SUSPENDU : contestée"}}}}
    out = _reserves(muets + [parle])
    assert out[:4] == [None] * 4 and out[4]["texte"] == "Grandeur financière contestée, non retenue"


def test_ordre_des_reserves():
    pb, bpa = "fonds propres sans la levée", "BPA sur le nombre d'actions actuel"
    rows = [
        {"_meta": {"confidence": 0, "suspendu": True, "pb_reserve": pb}, "bpa_reserve": bpa},
        {"_meta": {"confidence": 1, "pb_reserve": pb}, "bpa_reserve": bpa},
        {"_meta": {"confidence": 4, "pb_reserve": pb}, "bpa_reserve": bpa},
        {"_meta": {"confidence": 4}, "bpa_reserve": bpa},
        # 25/12/2026 : une moyenne à cheval sur une reprise n'est plus publiée,
        # donc plus de réserve sur elle.
        {"_meta": {"confidence": 4}, "score_bvc": {"facteurs": {"moyennes_mobiles": {"apres_reprise":
            {"reprise": "2026-09-16", "seances": 40, "moyennes": ["MM50", "MM200"]}}}}},
        {"_meta": {"confidence": 5}, "score_bvc": {"facteurs": {"moyennes_mobiles": {"points": 35}}}},
        {},                                            # sans _meta : confiance 0
    ]
    out = _reserves(rows)
    assert out[0]["texte"] == "Cotation suspendue"   # avant la confiance (règle du 24/09)
    assert out[1]["texte"] == "Données insuffisantes" and out[1]["c"] == "#8892a4"   # gris
    assert out[2]["texte"] == pb and out[2]["sur"] == "le P/B"
    assert out[3]["texte"] == bpa and out[3]["sur"] == "le BPA"
    assert out[4] is None
    assert out[5] is None                              # rien : on n'invente pas
    assert out[6]["texte"] == "Données insuffisantes"


# ── 4. le score inchangé, aucun mot d'action ─────────────────────────────────

def test_le_score_garde_sa_couleur_et_dit_pourquoi_il_manque():
    tete = JS[JS.index('className: "fe-score" }'):JS.index('className: "fe-score-detail"')]
    assert "couleurChiffre(r)" in tete and "exactBVC(vBVC)" in tete
    assert "décrit la situation, ne prédit pas" in tete
    assert "r.score_bvc.motif" in tete and "etatBVC(r)" in tete


def test_aucun_mot_d_action():
    texte = (EN_TETE + _bloc(SRC, "const reserveEnTete=r=>")).lower()
    for mot in ("acheter", "achat", "vendre", "vente", "éviter", "surveiller", "conserver", "renforcer"):
        assert not re.search(rf"\b{mot}\b", texte), mot


def test_une_seule_reserve_principale_sur_la_fiche():
    """13/11/2026 : l'en-tête et la ligne « Réserve principale » sous le score
    suivaient deux règles et pouvaient se contredire (T2S). L'en-tête est la
    seule ; il reprend `reservePrincipale` à défaut des réserves précédentes."""
    assert "Réserve principale : <span" not in SRC
    corps = SRC[SRC.index("const reserveEnTete="):SRC.index("const precisionGarantie=")]
    assert "reservePrincipale(r)" in corps
    assert "incluent des cours d'avant la reprise du" not in corps


def test_a_defaut_la_reserve_principale_de_la_note():
    rows = [{"_meta": {"confidence": 4, "comptes_absents": {"dernier_depot": "2023-06-30"}}},
            {"_meta": {"confidence": 4, "stale": True, "prix_asof": "2026-09-28"}}]
    out = _reserves(rows)
    assert out[0]["texte"] == "Aucuns comptes publiés récents"
    assert out[1] is None            # le cours ancien est dit par la pastille de la date, pas répété

