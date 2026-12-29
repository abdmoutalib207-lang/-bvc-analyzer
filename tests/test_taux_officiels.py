"""Taux de la page « Marchés mondiaux » (28/12/2026) — aucune requête : réponses copiées des sources ce jour-là."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from pipeline import marches_mondiaux, taux_officiels as T

RACINE = Path(__file__).resolve().parents[1]
SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
MAINTENANT = datetime(2026, 12, 28, 22, 0, tzinfo=timezone.utc)


FED = json.dumps({"refRates": [
    {"effectiveDate": "2026-12-24", "targetRateFrom": 4.0, "targetRateTo": 4.25},
    {"effectiveDate": "2026-12-09", "targetRateFrom": 3.75, "targetRateTo": 4.0},
    {"effectiveDate": "2026-12-10", "targetRateFrom": 4.0, "targetRateTo": 4.25}]})
BCE = "TIME_PERIOD,OBS_VALUE\n2026-12-22,2.5\n2026-12-23,2.75\n2026-12-28,2.75\n"
US = 'Date,"5 Yr","10 Yr"\n12/28/2026,4.87,5.04\n12/24/2026,4.86,5.02\n'


def _lire(url, params=None, delai=20, brut=False):
    if "finances.gov.ma" in url:            # la page, sans communiqué nouveau (tests/test_bons_tresor.py fait le reste)
        return "<a href='http://www.finances.gov.ma/a.pdf'>Résultat de l’adjudication du 22/12/2026</a>".encode()
    assert "bkam.ma" not in url, "Bank Al-Maghrib refuse GitHub : on ne l'interroge pas"
    return {T.URL_FED: FED, T.URL_BCE: BCE}.get(url, US)


def _lignes(groupes):
    return {x["ticker"]: x for g in groupes for x in g["lignes"]}


def test_releve_complet_maroc_en_tete():
    g = T.relever({}, MAINTENANT, _lire)
    assert [x["titre"] for x in g] == ["Taux au Maroc", "Taux internationaux"]
    li = _lignes(g)
    assert [x["ticker"] for x in g[0]["lignes"]] == ["BAM_TAUX_DIRECTEUR", "MEF_BON_52_SEMAINES", "MEF_BON_2_ANS", "MEF_BON_5_ANS"]
    assert (li["MEF_BON_52_SEMAINES"]["valeur"], li["MEF_BON_52_SEMAINES"]["variation_pts"]) == (2.291, -0.07)
    assert (li["FED_CIBLE"]["bas"], li["FED_CIBLE"]["valeur"]) == (4.0, 4.25)
    assert "depuis le 10/12/2026 (avant : 3,75 à 4,00 %)" in li["FED_CIBLE"]["detail"]
    assert "depuis le 23/12/2026 (avant : 2,50 %)" in li["BCE_DEPOT"]["detail"]
    assert (li["US_10ANS"]["valeur"], li["US_10ANS"]["variation_pts"]) == (5.04, 0.02)
    for x in li.values():
        assert x["date"] and x["source"] and x["lien"].startswith("https://") and x["unite"] == "%", x["ticker"]
        assert "variation_pct" not in x, "un taux ne s'exprime jamais en variation relative"


def test_une_source_muette_garde_sa_ligne_et_sa_date():
    avant = {"groupes": T.relever({}, MAINTENANT, _lire)}

    def panne(url, *_, **__):
        raise RuntimeError("HTTP 503")
    tard = datetime(2027, 1, 4, 9, 0, tzinfo=timezone.utc)
    li = _lignes(T.relever(avant, tard, panne))
    assert li["FED_CIBLE"] == _lignes(avant["groupes"])["FED_CIBLE"]
    assert li["MEF_BON_5_ANS"]["date"] == "2026-11-10" and li["MEF_BON_5_ANS"]["releve_utc"].startswith("2026-12-28")
    assert li["BAM_TAUX_DIRECTEUR"]["valeur"] == json.loads(T.REGISTRE_BAM.read_text(encoding="utf-8"))["valeur_pct"]


def test_pas_de_nouvelle_requete_avant_trois_heures():
    avant = {"groupes": T.relever({}, MAINTENANT, _lire)}

    def interdit(url, *_, **__):
        raise AssertionError(url)
    assert _lignes(T.relever(avant, MAINTENANT.replace(hour=23), interdit)) == _lignes(avant["groupes"])


def test_une_reunion_non_relevee_se_dit():
    reg = json.loads(T.REGISTRE_BAM.read_text(encoding="utf-8"))
    assert T.reunion_passee(reg, "2026-12-28") == "2026-12-15" and T.reunion_passee({}, "2026-12-28") is None
    assert reg["derniere_reunion"] in reg["reunions_connues"]
    for jour, dit in ((23, False), (24, True)):      # le communiqué paraît le jour même : le lendemain, on le dit
        g = T.relever({}, datetime(2027, 3, jour, 10, tzinfo=timezone.utc), _lire)
        assert _lignes(g)["BAM_TAUX_DIRECTEUR"]["a_relever"] is dit
    assert not T.ligne_bam(reg, reg["derniere_reunion"])["a_relever"]
    x = T.ligne_bam(reg, "2099-03-16")
    assert x["a_relever"] and "réunion du 16/03/2099 pas encore relevée" in x["detail"]


def test_le_registre_du_taux_directeur_porte_sa_piece():
    reg = json.loads(T.REGISTRE_BAM.read_text(encoding="utf-8"))
    assert len(reg["piece"]["sha256"]) == 64 and reg["piece"]["url"].startswith("https://www.bkam.ma/")
    assert T._fr(reg["valeur_pct"]) in reg["piece"]["citation"]


@pytest.mark.parametrize("tv", [lambda d: {"data": []}, lambda d: (_ for _ in ()).throw(RuntimeError("HTTP 500"))])
def test_tradingview_muet_laisse_ses_valeurs_et_releve_les_taux(tmp_path, tv):
    f = tmp_path / "m.json"
    ancien = {"releve_utc": "2026-12-27T10:00:00Z", "groupes": [{"titre": "Indices actions", "lignes": [{"ticker": "SP:SPX"}]}]}
    f.write_text(json.dumps(ancien), encoding="utf-8")
    marches_mondiaux.mettre_a_jour(f, tv, lambda p: T.relever(p, MAINTENANT, _lire))
    d = json.loads(f.read_text(encoding="utf-8"))
    assert [g["titre"] for g in d["groupes"]] == ["Taux au Maroc", "Taux internationaux", "Indices actions"]
    assert d["releve_utc"] == "2026-12-27T10:00:00Z", "une vieille valeur ne prend pas une date neuve"


def test_mentions_exigees_par_les_fournisseurs():
    """Charte de Bank Al-Maghrib § V (fournisseur et date de copie) ; conditions de la Fed de New York."""
    maroc, monde = T.relever({}, MAINTENANT, _lire)
    assert "Bank Al-Maghrib, copie du 28/12/2026" in maroc["mention"]
    assert T.NOTICE_NYFED in monde["mention"] and "g.mention&&" in SRC


def test_l_ecran_dit_les_ecarts_en_points():
    corps = SRC[SRC.index("const LigneTaux="):SRC.index("const MarchesMondiaux=")]
    assert " pt`" in corps and "variation_pct" not in corps


def test_bitcoin_en_dernier_hors_des_taux():
    titre, lignes = marches_mondiaux.GROUPES[-1]
    assert lignes == (("BITSTAMP:BTCUSD", "Bitcoin"),) and "et Bitcoin : TradingView" in SRC


@pytest.mark.parametrize("jour, reg, statut", [
    ("2027-03-23", {}, "à jour"), ("2027-03-24", {}, "décision du 23/03 à inscrire"),
    ("2026-12-28", {"reunions_connues": ["2026-12-15"]}, "dates des prochaines réunions à inscrire"),
    ("2026-12-28", None, "état inconnu")])
def test_taux_directeur_dans_l_etat_du_service(tmp_path, jour, reg, statut):
    """Inscrit à la main : ce sont les réunions connues, pas l'âge du fichier, qui disent s'il a vieilli."""
    from pipeline.etat_service import tache_taux_directeur
    (tmp_path / "datasets").mkdir()
    if reg is not None:
        base = {"derniere_reunion": "2026-12-15", "reunions_connues": ["2026-12-15", "2027-03-23"], **reg}
        (tmp_path / "datasets" / "taux_directeur_bam.json").write_text(json.dumps(base))
    t = tache_taux_directeur(tmp_path, datetime.fromisoformat(jour).date())
    assert t["statut"] == statut and t["en_retard"] is (statut != "à jour")
