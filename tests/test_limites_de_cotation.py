"""Les limites de cotation d'une séance ne s'effacent pas après la clôture.

28/12/2026 : 68 titres cotés sur 68 avaient leurs limites au passage de 17h48,
8 sur 68 à 18h56. La source les sert ou les laisse vides d'un passage à l'autre.
Ce que ces tests gardent : on reprend celles de la MÊME séance, relevées APRÈS la
clôture ; jamais celles de la veille, jamais une borne de réservation (±3 %)
relevée en séance, et l'absence porte sa raison. Chiffres repris des data.json
publiés ce jour-là (e1bb42653 à 17h48, a6b013490 à 18h56).
"""
import logging
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
logging.disable(logging.CRITICAL)

import update_data as ud  # noqa: E402

J, VEILLE = "2026-12-28", "2026-12-25"
APRES = "2026-12-28T17:48:43+0000"


def _publie(updated=APRES, seance=J, src="cdg", ref=663.0, bas=596.7, haut=729.3, **meta):
    return {"updated": updated, "tickers": [{
        "symbol": "ATW", "reference": ref, "seuil_bas": bas, "seuil_haut": haut,
        "_meta": {"prix_asof": seance, "source_prix": src, **meta}}]}


def _live(**k):
    return {"ATW": {"asof": J, "src": "cdg", "reference": 663.0, "seuil_bas": None, "seuil_haut": None, **k}}


def test_les_limites_de_la_seance_survivent_au_passage_suivant():
    live = _live()
    assert ud._conserver_limites(live, _publie()) == ["ATW"]
    assert (live["ATW"]["seuil_bas"], live["ATW"]["seuil_haut"]) == (596.7, 729.3)
    assert live["ATW"]["seuils_du"] == APRES


def test_l_heure_du_releve_d_origine_traverse_plusieurs_passages():
    live = _live()
    ud._conserver_limites(live, _publie(updated="2026-12-28T21:00:00+0000", seuils_conserves_du=APRES))
    assert live["ATW"]["seuils_du"] == APRES


@pytest.mark.parametrize("cas, publie", [
    ("séance de la veille", _publie(seance=VEILLE, updated="2026-12-25T17:48:00+0000")),
    ("référence différente", _publie(ref=660.0)),
    ("autre source", _publie(src="bmce")),
    ("relevé en séance", _publie(updated="2026-12-28T15:03:00+0000")),
    ("borne de réservation ±3 %", _publie(bas=643.1, haut=682.9)),
    ("rien de connu", _publie(bas=None, haut=None)),
    ("horodatage illisible", _publie(updated="")),
    ("aucun fichier publié", {}),
])
def test_sinon_rien_n_est_repris(cas, publie):
    live = _live()
    assert ud._conserver_limites(live, publie) == [], cas
    assert live["ATW"]["seuil_haut"] is None and "seuils_du" not in live["ATW"]


def test_une_limite_servie_prime_toujours():
    live = _live(seuil_bas=600.0, seuil_haut=730.0)
    assert ud._conserver_limites(live, _publie()) == []
    assert live["ATW"]["seuil_haut"] == 730.0


def test_au_fixing_la_limite_de_six_pour_cent_est_une_limite_de_seance():
    """Rebab : ±6 %, une bande de 12 %, la plus étroite relevée après la clôture."""
    assert ud._limites_de_seance({"reference": 100.0, "seuil_bas": 94.0, "seuil_haut": 106.0}, APRES, J)
    assert not ud._limites_de_seance({"reference": 100.0, "seuil_bas": 97.0, "seuil_haut": 103.0}, APRES, J)


def test_l_absence_porte_sa_raison():
    m = ud.motif_limites
    assert m(596.7, 729.3, "cdg", J, J, J) is None
    assert "à ce passage" in m(None, None, "cdg", J, J, J)
    assert m(None, None, "candles", VEILLE, VEILLE, J) == "pas d'échange à la séance du 28/12"
    assert "source" in m(None, None, "idbourse", J, J, J)


def test_les_deux_champs_sont_publies():
    kw = {"seuils_conserves_du": APRES, "seuils_motif": None}
    bloc = ud._meta_ticker("ATW", "cdg", J, None, **kw)
    assert {k: bloc[k] for k in kw} == kw


def test_le_moteur_appelle_la_reprise_apres_le_cliquet_de_volume():
    """Le cliquet peut remettre une ligne entière : les limites se jugent après lui."""
    src = (RACINE / "update_data.py").read_text(encoding="utf-8")
    assert 0 < src.index("\n    _cliquet_volume(live_prices)") < src.index("\n    _conserver_limites(live_prices)")
