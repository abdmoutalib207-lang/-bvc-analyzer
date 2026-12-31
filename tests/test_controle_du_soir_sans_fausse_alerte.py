"""Contrôle du soir : ni fausse alerte, ni silence (31/12/2026).

Le 30/12/2026, deux contrôles sur deux ont échoué alors que les cours publiés
étaient justes : la source de tête refusait la demande du contrôle (HTTP 403),
et la Bourse a servi à 17 h 58 un bulletin coupé en cours de réécriture.
"""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from pipeline import controle_clotures as K
from pipeline import seance_source as S
from pipeline import verifier_seance as V

RACINE = Path(__file__).resolve().parent.parent
CODES = sorted(S._DEPUIS_LA_BOURSE)[:70]


def _bloc(jour_ts=1798653600, heure=(18, 0), dernier=100.0, quantite=10):
    """70 titres échangés. 1798653600 = mercredi 30/12/2026, 18 h."""
    return {"actions": [{"symbol": c, "dernierCours": dernier, "ouverture": 99.0, "plusHaut": 101.0,
                         "plusBas": 98.0, "quantite": quantite, "volume": 1000.0, "variation": 1.0}
                        for c in CODES],
            "session": {"timestamp": jour_ts, "time": {"h": heure[0], "m": heure[1]}}}


def _bougie(jour, quantite=10):
    return lambda t: {"d": jour, "o": 99.0, "h": 101.0, "l": 98.0, "c": 100.0, "v": quantite}


def test_le_refus_de_la_source_de_tete_passe_au_site_officiel(monkeypatch, capsys):
    def refus():
        raise OSError("HTTP Error 403: Forbidden")
    monkeypatch.setattr(S, "_seance_cdg", refus)
    monkeypatch.setattr(S, "_page_officielle", _bloc)
    monkeypatch.setattr(S, "_derniere_bougie", _bougie("2026-12-30"))
    assert S.derniere_seance_source() == "2026-12-30"
    sortie = capsys.readouterr()
    assert "403" in sortie.err and not sortie.out, "la porte de rattrapage lit stdout"


def test_la_source_de_tete_reste_premiere(monkeypatch):
    monkeypatch.setattr(S, "_seance_cdg", lambda: "2026-12-30")
    monkeypatch.setattr(S, "_page_officielle", lambda: pytest.fail("site interrogé sans raison"))
    assert S.derniere_seance_source() == "2026-12-30"


def test_un_moteur_en_retard_est_toujours_vu():
    """Nos bougies s'arrêtent au 29, la page montre autre chose : la séance est le 30."""
    assert S.lire_date_officielle(_bloc(), _bougie("2026-12-29", quantite=77)) == "2026-12-30"


def test_une_page_qui_montre_encore_la_veille_n_invente_pas_de_seance():
    assert S.lire_date_officielle(_bloc(heure=(8, 0)), _bougie("2026-12-29")) == "2026-12-29"


@pytest.mark.parametrize("bloc", [{}, _bloc(quantite=0), _bloc(jour_ts=1798891200)],
                         ids=["page vide", "aucun échange", "samedi"])
def test_une_page_qui_n_etablit_rien_est_une_erreur(bloc):
    with pytest.raises(ValueError):
        S.lire_date_officielle(bloc, _bougie("2026-12-24", quantite=77))


def test_les_deux_sources_muettes_font_toujours_echouer_le_controle(monkeypatch, capsys):
    def muette():
        raise OSError("injoignable")
    monkeypatch.setattr(S, "_seance_cdg", muette)
    monkeypatch.setattr(S, "_page_officielle", muette)
    assert V.main() == 1
    dit = capsys.readouterr().out
    assert "source de tête" in dit and "site de la Bourse" in dit


def test_la_lecture_officielle_garde_la_verification_tls_et_n_installe_rien():
    src = (RACINE / "pipeline" / "seance_source.py").read_text(encoding="utf-8")
    assert "create_default_context()" in src and "load_verify_locations" in src
    assert not re.search(r"CERT_NONE|_create_unverified|check_hostname\s*=\s*False", src)
    assert "import requests" not in src


# ── Bulletin coupé ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("contenu, attendu", [
    (b"%PDF-1.4\n" + b"x" * 5000 + b"\nstartxref\n9\n%%EOF\n", True),
    (b"%PDF-1.4\n" + b"x" * 5000, False),
    (b"<!DOCTYPE html>%%EOF", False), (b"", False)])
def test_un_pdf_coupe_est_reconnu(tmp_path, contenu, attendu):
    f = tmp_path / "b.pdf"
    f.write_bytes(contenu)
    assert K.complet(f) is attendu


def test_un_bulletin_coupe_est_dit_non_lu_puis_alerte(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(K, "dernieres_seances", lambda n=2: ["2026-12-30", "2026-12-29"])
    monkeypatch.setattr(K, "controler", lambda j, f: (True, True))
    entier, coupe = b"%PDF-1.4\n%%EOF\n", b"%PDF-1.4\n" + b"x" * 3000
    (tmp_path / "2026-12-30.pdf").write_bytes(coupe)
    (tmp_path / "2026-12-29.pdf").write_bytes(entier)
    lus = tmp_path / "lus.txt"
    assert K.main(["--dossier", str(tmp_path), "--lus", str(lus)]) == 0
    dit = capsys.readouterr().out
    assert "2026-12-30 NON vérifiée : bulletin de la cote reçu incomplet" in dit
    assert lus.read_text(encoding="utf-8").split() == ["2026-12-29"], "un bulletin coupé n'est pas « lu »"
    # Toujours coupé à la séance suivante : l'alerte part.
    (tmp_path / "2026-12-30.pdf").write_bytes(entier)
    (tmp_path / "2026-12-29.pdf").write_bytes(coupe)
    assert K.main(["--dossier", str(tmp_path)]) == 1


FAUX_NAVIGATEUR = """
const s = JSON.parse(process.env.SCENARIO); let n = 0;
module.exports = { chromium: { launch: async () => ({ close: async () => {}, newPage: async () => ({
  goto: async () => { if (s.accueil === 'coupure') throw new Error('réseau'); return { ok: () => s.accueil === 200, status: () => s.accueil }; },
  waitForTimeout: async () => {},
  evaluate: async () => { const c = s.reponses[n++]; return typeof c === 'number' ? { statut: c }
    : { statut: 200, modifie: 'x', b64: Buffer.from(c).toString('base64') }; } }) }) } };
"""
ENTIER, COUPE = "%PDF-1.4\n%%EOF\n", "%PDF-1.4\nxxxx"


@pytest.mark.parametrize("accueil, reponses, ecrit, code", [
    (200, [ENTIER], True, 0),
    (200, [COUPE, ENTIER], True, 0),
    (200, [COUPE, COUPE, COUPE], False, 0),
    (502, [ENTIER], True, 0),
    (200, [404], False, 0),
    ("coupure", [], False, 1)],
    ids=["entier", "coupé puis entier", "toujours coupé", "accueil en 502", "absent", "réseau coupé"])
def test_le_telechargement_n_ecrit_qu_un_bulletin_entier(tmp_path, accueil, reponses, ecrit, code):
    node = shutil.which("node")
    if not node:                                    # pragma: no cover
        pytest.skip("node absent de cette machine")
    faux = tmp_path / "faux.js"
    faux.write_text(FAUX_NAVIGATEUR, encoding="utf-8")
    p = subprocess.run([node, str(RACINE / "tools" / "telecharger_bulletin_cote.js"), "--seances",
                        str(tmp_path), "2026-12-30"], capture_output=True, text=True, timeout=60,
                       env={**os.environ, "BVC_PLAYWRIGHT": str(faux),
                            "SCENARIO": json.dumps({"accueil": accueil, "reponses": reponses})})
    f = tmp_path / "2026-12-30.pdf"
    assert (f.exists(), p.returncode) == (ecrit, code), p.stdout + p.stderr
    if ecrit:
        assert f.read_text(encoding="utf-8") == ENTIER
