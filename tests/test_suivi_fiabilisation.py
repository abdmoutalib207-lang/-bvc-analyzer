"""Le tableau de suivi ne déclare jamais « conforme » une case que personne n'a lue."""
import pytest

from tools.suivi_fiabilisation import a_reprendre, bilan_titre, ecart_dette


@pytest.mark.parametrize("raison", [
    None, "", "non relevé dans ce lot", "image sans texte : page non lue",
    "non lu : la seconde colonne porte l'exercice", "total non imprimé : non reconstitué dans ce lot",
    "pages image sans couche texte : non relus dans ce lot", "non publié (non recherché dans la pièce, à confirmer)"])
def test_nous_n_avons_pas_lu_n_est_pas_une_raison(raison):
    assert a_reprendre(raison)


@pytest.mark.parametrize("raison", [
    "sans objet pour une banque (dette nette non définie ; non calculée)",
    "document introuvable : société introduite en bourse en juillet 2025",
    "tableau des flux au 30/06 non publié", "aucun intérêt minoritaire : ligne vide dans les états consolidés"])
def test_la_societe_n_a_pas_publie_est_une_raison(raison):
    assert not a_reprendre(raison)


def _d(cloture, **c):
    return {"periodes": {"FY2025": {"cloture": cloture, "donnees": c}}}


def test_les_periodes_d_avant_2020_ne_comptent_pas():
    assert bilan_titre(_d("2019-12-31")) == {"remplies": 0, "definitives": 0, "reprendre": []}


def test_une_cle_absente_est_a_reprendre():
    b = bilan_titre(_d("2025-12-31", chiffre_affaires={"valeur_mdh": 1.0},
                       dette_nette_publiee={"raison_null": "sans objet pour une banque"}))
    assert (b["remplies"], b["definitives"], len(b["reprendre"])) == (1, 1, 7)


def test_ecart_de_dette_vu_et_arrondi_tolere():
    f = lambda v: {"ratios_publies": {"dette_nette": {"valeur": v, "date": "2025-12-31"}}}  # noqa: E731
    d = _d("2025-12-31", dette_nette_publiee={"valeur_mdh": 100.04})
    assert ecart_dette(d, f(100.0)) is None
    assert ecart_dette(d, f(80.0)) == (80.0, 100.04)
