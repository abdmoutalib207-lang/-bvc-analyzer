"""Physionomie des transactions du bulletin de la cote de la Bourse de Casablanca.

Ajouté le 20/12/2026, à la demande de Noureddine : le briefing doit séparer
le marché de blocs, les transferts et les apports de la liquidité ordinaire
du marché central. Nos sources de séance (synthèse d'une société de bourse,
fiches par titre) ne donnent que le marché central (audit du 12/11/2026,
`tests/test_marche_central.py`). Le bulletin de la cote, publié par la
Bourse elle-même, donne tout : une ligne par marché, une ligne par catégorie
(ACTIONS, DROITS…), une ligne par prix et par instrument, puis le TOTAL
GÉNÉRAL.

⚠️ LES COLONNES SE LISENT PAR LEUR POSITION, PAS PAR LE TEXTE. Le bulletin
groupe les milliers par des espaces, quantité comprise : « 1 594 479
429 139 549,53 5 072 » ne se découpe pas sans ambiguïté. Les mots sont
rangés dans la colonne dont ils touchent le bord droit (`COLONNES`), mesurée
sur les bulletins n° 209 (11/11/2026) et n° 235 (18/12/2026).

⚠️ L'EN-TÊTE DE PAGE RÉPÈTE « MARCHE CENTRAL ». Chaque page de la
physionomie recommence par la ligne du marché central. Une ligne de marché
déjà vue avec les mêmes chiffres est un en-tête répété : elle ne change pas
de section, sinon les blocs qui débordent sur la page suivante seraient
comptés au marché central.

Contrôles écrits dans le résultat : la somme des marchés égale le total
général, et chaque marché égale la somme de ses instruments.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
HISTORIQUE = RACINE / "pipeline" / "physionomie_history.json"

# Bord droit (x1, en points) de chaque colonne : label < 230 ; cours ≤ 300 ;
# quantité ≤ 370 ; montant ≤ 480 ; contrats au-delà.
COLONNES = ((230, "label"), (300, "cours"), (370, "quantite"),
            (480, "montant"), (10_000, "contrats"))
CATEGORIES = {"ACTIONS", "DROITS", "OBLIGATIONS", "BONS", "TITRES DE CREANCES",
              "WARRANTS", "CERTIFICATS", "OPCVM", "FONDS"}
URL_MODELE = ("https://www.casablanca-bourse.com/sites/default/files/bulletins/"
              "{a}-{m}/fr/BCFR_{a}{m}{j}.pdf")


def url_du_bulletin(seance: str) -> str:
    a, m, j = seance[:10].split("-")
    return URL_MODELE.format(a=a, m=m, j=j)


def _nombre(mots):
    s = "".join(mots).replace("\u202f", "").replace(" ", "")
    if not s:
        return None
    try:
        return float(s.replace(",", ".")) if "," in s else int(s)
    except ValueError:
        return None


def _lignes(page):
    """Les lignes d'une page, chacune {label, cours, quantite, montant, contrats}."""
    rangs = {}
    for w in page.extract_words(keep_blank_chars=False):
        rangs.setdefault(round(w["top"]), []).append(w)
    out = []
    for top in sorted(rangs):
        cols = {nom: [] for _, nom in COLONNES}
        for w in sorted(rangs[top], key=lambda w: w["x0"]):
            if w["x0"] < 230:
                cols["label"].append(w["text"])
                continue
            for bord, nom in COLONNES[1:]:
                if w["x1"] <= bord:
                    cols[nom].append(w["text"])
                    break
        out.append({"label": " ".join(cols["label"]).strip(),
                    "cours": _nombre(cols["cours"]),
                    "quantite": _nombre(cols["quantite"]),
                    "montant": _nombre(cols["montant"]),
                    "contrats": _nombre(cols["contrats"])})
    return out


def _cle(label: str) -> str:
    return re.sub(r"[^a-z]+", "_", label.lower()).strip("_")


def lire_physionomie(pdf) -> dict:
    """`pdf` : objet pdfplumber ouvert. Renvoie la physionomie de la séance."""
    seance = numero = None
    sections, vus, pages = {}, set(), []
    courante = categorie = None
    total = None
    for i, page in enumerate(pdf.pages, 1):
        texte = page.extract_text() or ""
        if "PHYSIONOMIE DES TRANSACTIONS" not in texte:
            continue
        pages.append(i)
        m = re.search(r"Séance du (\d{2})/(\d{2})/(\d{4}).*?N°\s*(\d+)", texte)
        if m and not seance:
            seance = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
            numero = int(m.group(4))
        for ln in _lignes(page):
            lab = ln["label"]
            if not lab or ln["montant"] is None or ln["quantite"] is None:
                continue
            if lab == "TOTAL GENERAL":
                total = {"quantite": ln["quantite"], "montant_dh": ln["montant"],
                         "contrats": ln["contrats"]}
                continue
            if ln["cours"] is None:
                if lab in CATEGORIES:
                    categorie = lab
                    continue
                sig = (lab, ln["quantite"], ln["montant"])
                if sig in vus:          # en-tête de page répété
                    continue
                vus.add(sig)
                courante, categorie = _cle(lab), None
                sections[courante] = {"libelle": lab, "quantite": ln["quantite"],
                                      "montant_dh": ln["montant"],
                                      "contrats": ln["contrats"], "instruments": []}
                continue
            if courante:
                sections[courante]["instruments"].append({
                    "nom": lab, "categorie": categorie, "cours": ln["cours"],
                    "quantite": ln["quantite"], "montant_dh": ln["montant"],
                    "contrats": ln["contrats"]})
    controles = {}
    if total and sections:
        s = round(sum(x["montant_dh"] for x in sections.values()), 2)
        controles["somme_des_marches_egale_total"] = abs(s - total["montant_dh"]) < 0.01
    for k, x in sections.items():
        s = round(sum(i["montant_dh"] for i in x["instruments"]), 2)
        controles[f"{k}_egale_ses_instruments"] = abs(s - x["montant_dh"]) < 0.01
        if k == "marche_central":
            x["n_lignes"] = len(x["instruments"])
            x["instruments"] = []      # des milliers de lignes de prix : non gardées
    return {"seance": seance, "numero": numero, "pages": pages,
            "marches": sections, "total_general": total, "controles": controles}


def enregistrer(phys: dict, url: str, sha256: str, chemin=HISTORIQUE) -> bool:
    """Ajoute la séance à l'historique. Refuse une lecture dont un contrôle échoue."""
    if not phys.get("seance") or not all(phys.get("controles", {}).values()):
        return False
    try:
        h = json.loads(Path(chemin).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        h = {"_note": "Physionomie des transactions, bulletin de la cote de la "
                      "Bourse de Casablanca. Écrit par pipeline/bulletin_cote.py.",
             "seances": {}}
    h["seances"][phys["seance"]] = {**phys, "source": {
        "document": f"Bourse de Casablanca, bulletin de la cote n° {phys['numero']}",
        "url": url, "sha256": sha256, "pages": phys["pages"]}}
    h["seances"] = dict(sorted(h["seances"].items()))
    Path(chemin).write_text(json.dumps(h, ensure_ascii=False, indent=1) + "\n",
                            encoding="utf-8")
    return True


def main(argv):
    """python3 -I pipeline/bulletin_cote.py <pdf> [url]"""
    import pdfplumber
    chemin = Path(argv[0])
    sha = hashlib.sha256(chemin.read_bytes()).hexdigest()
    with pdfplumber.open(chemin) as pdf:
        phys = lire_physionomie(pdf)
    url = argv[1] if len(argv) > 1 else url_du_bulletin(phys["seance"] or "")
    ok = enregistrer(phys, url, sha)
    print(json.dumps({"seance": phys["seance"], "controles": phys["controles"],
                      "marches": {k: v["montant_dh"] for k, v in phys["marches"].items()},
                      "enregistre": ok}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
