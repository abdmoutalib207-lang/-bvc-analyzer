"""Les règles R1 à R10 transformées en tests exécutables sur `data.json`.

Ces tests portent sur le fichier RÉELLEMENT PUBLIÉ. Un `data.json` dégradé qui
arriverait dans le dépôt fait rougir l'intégration continue — c'est le filet
que le projet n'avait pas, et qui lui a coûté deux régressions en une semaine.

⚠️ Les seuils sont des invariants du marché ou du produit, jamais les chiffres
exacts d'un jour donné. Un test calé sur la valeur du jour échouerait le
lendemain, et une alarme peu fiable finit ignorée.
"""

import warnings

import pytest

# R1 — l'univers complet. Passé de 81 à 80 le 01/09/2026 : Timar a été retirée
# après vérification qu'elle est radiée de la cote depuis le 10/06/2024. Une
# réduction délibérée, pas une régression — une société radiée n'a plus de
# cours, et la publier revenait à recopier indéfiniment un prix de 195 DH quand
# son retrait s'est fait à 660.
# 26/11/2026 : la taille de l'univers se lit dans `TICKERS_ALL` (82 depuis LPH,
# Laprophan) ; elle n'est plus codée ici à chaque introduction en bourse.
NB_MASI1 = 19            # R1 — les valeurs suivies en priorité
LIMITE_VARIATION = 10.0  # R10 — plafond réglementaire BVC, ±10 %/séance


# ── R1 : aucune régression sur la couverture ────────────────────────────────

def test_r1_univers_complet(config, titres):
    assert set(titres) == config.titres_attendus(titres)


def test_r1_masi1_present_et_cote(config, titres):
    assert len(config.TICKERS_ACTIFS) == NB_MASI1
    sans_prix = [t for t in config.TICKERS_ACTIFS
                 if not (titres.get(t, {}).get("price") or 0) > 0]
    assert not sans_prix, f"MASI 1 sans prix : {sans_prix}"


def test_r1_tout_titre_a_un_prix(titres):
    sans = [s for s, x in titres.items() if not (x.get("price") or 0) > 0]
    assert not sans, f"titres sans prix : {sans}"


# ── R10 : le plafond de variation est un invariant réglementaire ────────────

def test_r10_aucune_variation_hors_limite(config, titres):
    """Au-delà de ±10 %, c'est une erreur de source, jamais un mouvement réel —
    sauf les cinq premières séances d'une introduction inscrite au registre,
    plafonnées à ±20 % (décision AMMC du 23/06/2026 ; NRJ, +19,97 % le 16/11)."""
    hors = {s: x["chg"] for s, x in titres.items()
            if abs(x.get("chg") or 0) > config.plafond_variation_pct(
                s, (x.get("_meta") or {}).get("prix_asof"))}
    assert not hors, f"variations impossibles : {hors}"


# ── R8 : le scoring v5.3 est sacré ─────────────────────────────────────────

def test_r8_les_ponderations_somment_a_cent(titres):
    """Fondamental + Technique = 100 %, quelle que soit l'adaptation.

    Le WeightEngine module la répartition selon le contexte, mais la somme est
    un invariant. L'ancienne documentation annonçait 47 + 36 + 25 = 108 % —
    mathématiquement impossible, et personne ne l'avait vu.
    """
    faux = {s: p for s, x in titres.items()
            if (p := x.get("poids")) and sum(p.values()) != 100}
    assert not faux, f"pondérations qui ne somment pas à 100 : {faux}"


def test_r8_score_dans_l_intervalle(titres):
    hors = {s: x["v53"] for s, x in titres.items()
            if x.get("v53") is not None and not 0 <= x["v53"] <= 10}
    assert not hors, f"scores v5.3 hors [0, 10] : {hors}"


def test_r8_aucun_score_manquant_sans_explication(titres):
    """Depuis le 10/10/2026 (note fondamentale par famille), un titre dont la
    grille manque de la moitié de son poids n'a PAS de note fondamentale. Ce
    n'est admis que s'il est ANNONCÉ : motif publié dans `note_fond`.

    ⚠️ 06/11/2026 (lot 2) : `v53`, `score_fond` et `sig` ne sont plus publiés ;
    ⚠️ 25/12/2026 : la note interne ne touche plus à `_meta.confidence`."""
    sans_note = {s: x for s, x in titres.items() if (x.get("note_fond") or {}).get("note") is None}
    muets = [s for s, x in sans_note.items()
             if not (x.get("note_fond") or {}).get("motif")]
    assert not muets, f"note fondamentale absente sans explication publiée : {muets}"
    # Plus de v5.3 depuis le 07/11/2026 : la note fondamentale suffit.
    assert not any("v53" in x for x in titres.values()), "v53 republié"


# ── Le bloc `_meta` : sans lui, le frontend ne peut pas dire ce qu'il sait ──

def test_meta_present_sur_chaque_titre(titres):
    """Anti-pattern documenté : un ticker sans `_meta` masque au frontend le

    fait que sa donnée est périmée. Le frontend suppose alors le pire —
    `stale: true`, `confidence: 0` — mais il vaut mieux que le cas n'arrive pas.
    """
    sans = [s for s, x in titres.items() if not x.get("_meta")]
    assert not sans, f"titres sans _meta : {sans}"


def test_confiance_dans_l_echelle(titres):
    hors = {s: (x.get("_meta") or {}).get("confidence") for s, x in titres.items()
            if not 0 <= ((x.get("_meta") or {}).get("confidence") or 0) <= 5}
    assert not hors, f"scores de confiance hors [0, 5] : {hors}"


def test_source_du_prix_declaree_et_connue(titres):
    """Une source inconnue signale un chemin de repli non documenté."""
    connues = {"cdg", "bourse_officielle", "bmce", "idbourse", "medias24", "candles",
               "idbourse_perime", "historical", "data_json_precedent",
               "financial", "static",
               # ⚠️ Ajoutée le 10/09/2026 avec la référence de prix des titres
               # SUSPENDUS. Ce n'est pas un repli de la chaîne R3 : c'est un
               # choix délibéré. La source rediffuse un cours estampillé du
               # jour sur un titre qui ne cote plus ; on lui préfère la
               # dernière bougie portant un volume, et on le dit.
               #
               # ⚠️ Cette valeur a été livrée à l'auditeur AVANT d'être admise
               # ici : ma suite lisait le data.json du dépôt, daté du 08/09,
               # qui ne la contient pas. Le candidat, lui, la portait. J'ai
               # donc annoncé 361 verts sur un fichier qui n'était pas celui
               # que je livrais — la « seconde famille » du CLAUDE.md, dans
               # laquelle je suis tombé en la documentant.
               "derniere_cotation_avant_suspension"}
    vues = {(x.get("_meta") or {}).get("source_prix") for x in titres.values()}
    assert vues <= connues, f"sources non documentées : {vues - connues}"


def test_masi1_pas_massivement_perime(config, titres):
    """Le produit promet la dernière clôture fiable sur ses valeurs phares.

    Seuil à 5 sur 19 : au-delà, ce n'est plus un titre non coté, c'est une
    collecte défaillante.
    """
    perimes = [t for t in config.TICKERS_ACTIFS
               if (titres.get(t, {}).get("_meta") or {}).get("stale")]
    assert len(perimes) <= 5, f"trop de MASI 1 périmés : {perimes}"


# ── R9 : chg=0 ET vol=0 ⇒ donnée suspecte ──────────────────────────────────

def test_r9_titres_suspects_bornes(titres):
    """⚠️ QUESTION OUVERTE, volontairement bornée plutôt que bloquante.

    R9 dit qu'un titre à `chg=0` ET `vol=0` porte une donnée périmée. Or 8 titres
    dans cet état ne sont PAS marqués `stale` — ils n'ont simplement pas coté de
    la séance, et leur prix est le cours de référence.

    Faut-il les marquer périmés ? La question mérite l'avis de `gardien-donnees`
    et n'est pas tranchée. En attendant, ce test empêche la dérive : si leur
    nombre double, c'est que la collecte se dégrade.
    """
    suspects = [s for s, x in titres.items()
                if not (x.get("chg") or 0) and not (x.get("vol") or 0)
                and not (x.get("_meta") or {}).get("stale")]
    assert len(suspects) <= 16, (
        f"{len(suspects)} titres à chg=0 et vol=0 non marqués périmés "
        f"(référence du 28/08 : 8) — {suspects}")


# ── Le MASI ────────────────────────────────────────────────────────────────

def test_masi_coherent(data):
    masi = data.get("masi") or {}
    assert masi.get("value"), "l'indice ne doit jamais valoir 0 ou être absent"
    assert 5_000 < float(masi["value"]) < 50_000, \
        f"MASI hors de toute plage plausible : {masi.get('value')}"
    # 26/12/2026 : la clé lue était « chg », absente — le contrôle passait toujours.
    assert abs(float(masi.get("change_pct") or 0)) <= LIMITE_VARIATION   # None : séance annulée


def test_masi_se_recoupe_avec_la_veille(data):
    """Avertit sans bloquer (voir `ecarts_masi`) ; l'alerte est au contrôle du soir."""
    from pipeline.recoupements import ecarts_masi
    for e in ecarts_masi(data["masi"]):
        warnings.warn(e)


def test_l_alerte_du_masi_avertit_sans_bloquer(data):
    """27/12/2026 : `import warnings` manquait, et la branche d'alerte n'avait jamais
    été exécutée. Au premier écart, elle aurait planté et bloqué la publication."""
    masi = {"value": 20006.0, "veille": 19900.0, "change_pct": 0.5, "variation_points": 99.5}
    with pytest.warns(UserWarning, match="MASI"):
        test_masi_se_recoupe_avec_la_veille({**data, "masi": masi})


def test_chaque_ratio_publie_se_refait_par_sa_formule(data):
    from pipeline.recoupements import ecarts_ratios
    n, ecarts = ecarts_ratios(data["tickers"])
    assert n >= 150, f"{n} ratios refaits : les formules publiées ont changé de forme"
    assert ecarts == []


@pytest.mark.parametrize("cle", ["updated", "tickers", "masi", "market_status"])
def test_cles_racine_presentes(data, cle):
    assert cle in data, f"clé racine absente de data.json : {cle}"
