"""Taux de la page « Marchés mondiaux » (28/12/2026) — aucune requête : réponses copiées des sources ce jour-là."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from pipeline import marches_mondiaux, taux_officiels as T

RACINE = Path(__file__).resolve().parents[1]
SRC = (RACINE / "terminal.src.html").read_text(encoding="utf-8")
MAINTENANT = datetime(2026, 12, 28, 22, 0, tzinfo=timezone.utc)


def _csv_bons(jour, t2035):
    return ('"Taux de référence des bons du Trésor"\n"En millions de dirhams"\n'
            '"Date d\'échéance";Transaction;"Taux moyen pondéré";"Date de la valeur"\n'
            f'14/02/2028;-;"2,470 %";{jour}\n19/04/2032;-;"3,180 %";{jour}\n18/06/2035;-;"{t2035} %";{jour}\n'
            f'18/07/2039;-;"4,170 %";{jour}\nTotal;0,00;;\n')


FED = json.dumps({"refRates": [
    {"effectiveDate": "2026-12-24", "targetRateFrom": 4.0, "targetRateTo": 4.25},
    {"effectiveDate": "2026-12-09", "targetRateFrom": 3.75, "targetRateTo": 4.0},
    {"effectiveDate": "2026-12-10", "targetRateFrom": 4.0, "targetRateTo": 4.25}]})
BCE = "TIME_PERIOD,OBS_VALUE\n2026-12-22,2.5\n2026-12-23,2.75\n2026-12-28,2.75\n"
US = 'Date,"5 Yr","10 Yr"\n12/28/2026,4.87,5.04\n12/24/2026,4.86,5.02\n'
ACCUEIL = "/Communiques/Reunion-du-conseil/2026/Reunion-du-conseil-de-bank-al-maghrib-15-decembre-2026"


def _lire(url, params=None):
    if url == T.CSV_BONS:
        return {"25/12/2026": _csv_bons("25/12/2026", "3,610"),
                "24/12/2026": _csv_bons("24/12/2026", "3,630")}.get(params["date"], "")
    return {T.URL_FED: FED, T.URL_BCE: BCE, T.BAM + "/": ACCUEIL}.get(url, US)


def _lignes(groupes):
    return {x["ticker"]: x for g in groupes for x in g["lignes"]}


def test_releve_complet_maroc_en_tete():
    g = T.relever({}, MAINTENANT, _lire)
    assert [x["titre"] for x in g] == ["Taux au Maroc", "Taux internationaux"]
    li = _lignes(g)
    assert (li["BAM_BON_10A"]["nom"], li["BAM_BON_10A"]["valeur"], li["BAM_BON_10A"]["variation_pts"]) == (
        "Bon du Trésor 06/2035", 3.61, -0.02)
    assert (li["FED_CIBLE"]["bas"], li["FED_CIBLE"]["valeur"]) == (4.0, 4.25)
    assert "depuis le 10/12/2026 (avant : 3,75 à 4,00 %)" in li["FED_CIBLE"]["detail"]
    assert "depuis le 23/12/2026 (avant : 2,50 %)" in li["BCE_DEPOT"]["detail"]
    assert (li["US_10ANS"]["valeur"], li["US_10ANS"]["variation_pts"]) == (5.04, 0.02)
    for x in li.values():
        assert x["date"] and x["source"] and x["lien"].startswith("https://") and x["unite"] == "%", x["ticker"]
        assert "variation_pct" not in x, "un taux ne s'exprime jamais en variation relative"


def test_une_source_muette_garde_sa_ligne_et_sa_date():
    avant = {"groupes": T.relever({}, MAINTENANT, _lire)}

    def panne(url, params=None):
        raise RuntimeError("HTTP 503")
    tard = datetime(2027, 1, 4, 9, 0, tzinfo=timezone.utc)
    li = _lignes(T.relever(avant, tard, panne))
    assert li["FED_CIBLE"] == _lignes(avant["groupes"])["FED_CIBLE"]
    assert li["BAM_BON_5A"]["date"] == "2026-12-25" and li["BAM_BON_5A"]["releve_utc"].startswith("2026-12-28")
    assert li["BAM_TAUX_DIRECTEUR"]["valeur"] == json.loads(T.REGISTRE_BAM.read_text(encoding="utf-8"))["valeur_pct"]


def test_pas_de_nouvelle_requete_avant_trois_heures():
    avant = {"groupes": T.relever({}, MAINTENANT, _lire)}

    def interdit(url, params=None):
        raise AssertionError(url)
    assert _lignes(T.relever(avant, MAINTENANT.replace(hour=23), interdit)) == _lignes(avant["groupes"])


def test_un_jour_servi_pour_un_autre_est_refuse():
    assert T.bons_du_jour(_csv_bons("24/12/2026", "3,630"), "2026-12-25") == {}


def test_une_reunion_non_relevee_se_dit():
    reg = json.loads(T.REGISTRE_BAM.read_text(encoding="utf-8"))
    assert T.derniere_reunion(ACCUEIL) == "2026-12-15"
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
