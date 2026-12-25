/* ── FICHE : L'ESSENTIEL GROUPÉ — 25/12/2026, essai sur Alliances seule ──
   JavaScript sans JSX, chargé AVANT le bloc compilé de terminal.src.html
   (même raison que graphique_masi.js : tests/test_seuil_babel.py). Les outils
   du terminal (px, fmt, explRatio, chargerEtats, ScoreBVC…) ne sont lus qu'au
   rendu : ils sont alors définis.

   Demande d'Abd Moutalib : une fiche mieux organisée, sans copier un autre
   site. Trois questions, chaque chiffre une seule fois, sa source au toucher.
   Aucun chiffre n'est calculé ici : tout vient de data.json et des états
   financiers publiés. Une valeur absente reste « — », avec sa raison. */
"use strict";

const FICHE_PILOTE = ["ADI"];

/* Les n dernières périodes annuelles d'une grandeur, valeurs publiées seules.
   Fonction pure, exécutée sous node par tests/test_fiche_essentiel.py. */
function feSerie(e, cle, n) {
  const v = e && e.vues && e.vues.annuel, cs = v && v.cellules[cle];
  if (!cs) return [];
  return v.periodes.map((p, i) => {
    const c = cs[i] || {}, d = (e.documents || [])[c.d];
    return { an: p.libelle, norme: p.norme || null, v: typeof c.v === "number" && isFinite(c.v) ? c.v : null,
      url: d ? d.u : null, page: c.p == null ? null : c.p };
  }).slice(-n);
}
/* Première période dont les règles comptables diffèrent de la précédente. */
function feRupture(serie) {
  for (let i = serie.length - 1; i > 0; i--)
    if (serie[i].norme && serie[i - 1].norme && serie[i].norme !== serie[i - 1].norme) return serie[i].an;
  return null;
}
/* La dernière valeur publiée d'une grandeur, annuelle ou semestrielle. */
function feDerniere(e, cle) {
  let x = null;
  Object.values((e && e.vues) || {}).forEach(v => (v.cellules[cle] || []).forEach((c, i) => {
    const p = v.periodes[i];
    if (c && typeof c.v === "number" && isFinite(c.v) && (!x || p.cloture > x.cloture)) {
      const d = (e.documents || [])[c.d];
      x = { v: c.v, cloture: p.cloture, citation: c.c || null, page: c.p == null ? null : c.p, url: d ? d.u : null };
    }
  }));
  return x;
}

const feH = (...a) => React.createElement(...a);
const feLien = (url, page, quoi) => url && feH("a", { href: page ? `${url}#page=${page}` : url, target: "_blank", rel: "noopener noreferrer", className: "fe-src" },
  `${quoi}${page ? `, p. ${page}` : ""}`);

/* Une ligne : libellé, valeur, précision. Un toucher ouvre le calcul et la source. */
function FeLigne({ cle, lib, val, sous, texte, lien }) {
  const [o, setO] = React.useState(false);
  return feH("div", { className: "fe-ligne", "data-chiffre": cle },
    feH("button", { type: "button", "aria-expanded": o, onClick: () => setO(x => !x) },
      feH("span", { className: "fe-l" }, lib), feH("i", { "aria-hidden": true }), feH("b", null, val),
      feH("span", { className: "fe-s" }, sous, feH("u", { "aria-hidden": true }, o ? "fermer" : "source"))),
    o && feH("div", { role: "note", className: "fe-note" }, texte || "Source non précisée.", lien && feH("div", null, lien)));
}

function FeBarres({ titre, serie }) {
  const max = Math.max(...serie.map(x => Math.abs(x.v || 0)), 1);
  return feH("div", null, feH("span", { className: "fe-l" }, titre),
    feH("div", { className: "fe-barres" }, serie.map((x, i) => feH("div", { key: x.an },
      feH("i", { className: x.v != null && x.v < 0 ? "neg" : i === serie.length - 1 ? "der" : "", style: { height: x.v == null ? 0 : 6 + 28 * Math.abs(x.v) / max } }),
      feH("b", null, x.v == null ? "—" : efNombre(Math.round(x.v), "actions")), feH("span", null, x.an)))));
}

/* Clôtures des trois derniers mois : une ligne, sans indicateur. */
function FeCourbe({ sym }) {
  const [p, setP] = React.useState(null);
  React.useEffect(() => { let vivant = true; setP(null);
    fetchChart(sym, "3mo").then(c => { if (vivant) setP((c || []).map(x => x.y[3])); }).catch(() => {});
    return () => { vivant = false; }; }, [sym]);
  if (!p || p.length < 5) return feH("div", { className: "fe-courbe" });
  const lo = Math.min(...p), hi = Math.max(...p), amp = hi - lo || 1;
  return feH("svg", { className: "fe-courbe", viewBox: "0 0 100 60", preserveAspectRatio: "none", role: "img", "aria-label": `Clôtures des trois derniers mois, de ${px(lo)} à ${px(hi)} DH` },
    feH("polyline", { points: p.map((v, i) => `${(i * 100 / (p.length - 1)).toFixed(2)},${(56 - (v - lo) / amp * 52).toFixed(1)}`).join(" "),
      fill: "none", stroke: "#4db8ff", strokeWidth: 1.8, vectorEffect: "non-scaling-stroke" }));
}

function FicheEssentiel({ r, price, seance, favori, basculer }) {
  const sym = r.symbol || r.ticker, m = meta(r);
  const [e, setE] = React.useState(null), [score, setScore] = React.useState(false), [al, setAl] = React.useState(false);
  React.useEffect(() => { let vivant = true;
    chargerEtats(sym).then(j => { if (vivant) setE(j); }); return () => { vivant = false; }; }, [sym]);
  const E = e && e.ticker === sym ? e : null;   // jamais les chiffres du titre précédent
  const ca = feSerie(E, "chiffre_affaires", 3), rn = feSerie(E, "resultat_net_part_groupe", 3);
  const src = rn[rn.length - 1], rupture = feRupture(rn), dette = feDerniere(E, "dette_nette_publiee");
  const roe = (r.ratios_publies || {}).roe_2025, sansObjet = roeSansObjet(r);
  const lc = coursDe(r), ancien = m.stale || (!!m.asof && !!seance && m.asof < seance), v = varSeance(r);
  const reserve = reserveEnTete(r), alertes = (r.alertes || {}).liste || [];
  const L = (cle, lib, val, sous) => feH(FeLigne, { key: cle, cle, lib, val, sous, texte: explRatio(cle, r, price) });
  const bas = r.l52w, haut = r.h52w, pos = bas && haut && haut > bas ? Math.min(100, Math.max(0, (price - bas) / (haut - bas) * 100)) : null;
  const vBVC = valeurBVC(r);
  return feH("div", { className: "fe" },
    feH("div", { className: "fe-tete" },
      feH(CompanyLogo, { sym: tk(r), logo: r.symbol, sector: r.sector, size: 42 }),
      feH("div", { className: "fe-nom" }, feH("h2", null, r.name || tk(r)), feH("span", null, `${tk(r)}${r.sector ? ` · ${r.sector}` : ""}`)),
      feH("div", { className: "fe-prix" }, feH("b", null, `${px(price)} DH`),
        feH("span", { style: { color: VC(v) } }, v == null ? "—" : v === 0 ? "0,00 %" : `${v > 0 ? "▲" : "▼"} ${fmt(Math.abs(v)).replace(".", ",")} %`)),
      feH("button", { type: "button", className: "etoile", "aria-pressed": favori, title: favori ? "Retirer des favoris" : "Ajouter aux favoris", onClick: basculer, style: { color: favori ? "#ffd740" : "#8892a4" } }, favori ? "★" : "☆")),
    feH("div", { className: "fe-date", "data-date": "cours" },
      ancien ? feH(Perime, { r, force: true, prefixe: lc.etat === "cloture" ? "clôture du " : "cours du ", sz: 12, ml: 0 }) : feH("span", null, lc.complet),
      feH("span", null, r.echange_dh > 0 ? `${montantEntier(r.echange_dh)} échangés` : "non échangé ce jour")),
    reserve && feH("div", { className: "fe-reserve", style: { color: reserve.c } }, `⚠ ${reserve.texte}`),
    feH(FeCourbe, { sym }),
    pos != null && feH("div", { className: "fe-an" }, feH("div", null, feH("i", { style: { left: `calc(${pos}% - ${pos * 0.12}px)` } })),
      feH("span", null, `plus bas 1 an ${px(bas)}`), feH("span", null, `plus haut ${px(haut)}`)),

    feH("section", { className: "fe-bloc fe-vert" }, feH("h3", null, "Combien paie-t-on la société ?"),
      L("pe", libPER(r), perTxtR(r), r.pe == null || perNSr(r) ? "voir pourquoi" : `${px(price)} DH ÷ ${fmt(bpaPER(r)).replace(".", ",")} DH de bénéfice par action`),
      per12(r) && L("pe12", "PER TTM", per12(r), `12 mois au ${jjmmaaaa(r.pe_12m_base.slice(-10))}`),
      L("pb", "P/B", pbNSr(r) ? "n.s." : r.pb == null ? "—" : fmt(r.pb).replace(".", ","), m.pb_fonds_propres_au ? `fonds propres au ${jjmmaaaa(m.pb_fonds_propres_au)}` : "voir pourquoi"),
      L("cap", "Capitalisation", r.cap ? `${fmtM(r.cap)} DH` : "—", "cours × nombre d'actions")),

    feH("section", { className: "fe-bloc fe-bleu" }, feH("h3", null, "Que gagne-t-elle ?", feH("small", null, " en millions de DH")),
      E && ca.length > 0 && rn.length > 0 && feH("div", { className: "fe-deux" }, feH(FeBarres, { titre: "Chiffre d'affaires", serie: ca }), feH(FeBarres, { titre: "Bénéfice net", serie: rn })),
      rupture && feH("p", { className: "fe-s" }, `Règles comptables changées en ${rupture} : ne pas comparer aux années d'avant.`),
      src && src.url && feH("p", null, feLien(src.url, src.page, `Rapport ${src.an}`)),
      feH(FeLigne, { cle: "roe", lib: "ROE 2025", val: sansObjet ? "sans objet" : roe ? `${fmt(roe.valeur, 1).replace(".", ",")} %` : "—", sous: "bénéfice 2025 ÷ fonds propres",
        texte: sansObjet || (roe ? `Bénéfice net part du groupe ÷ fonds propres part du groupe.\n${roe.formule.replace(/\./g, ",").replace("MMAD", "millions de DH")}, comptes au ${jjmmaaaa(roe.date)}.\nCalculé par BVC Analyzer sur les comptes déposés à l'AMMC.` : "Terme manquant dans les comptes relevés : non calculé."),
        lien: src && feLien(src.url, src.page, `Rapport ${src.an}`) })),

    feH("section", { className: "fe-bloc fe-jaune" }, feH("h3", null, "Que verse-t-elle, que doit-elle ?"),
      L("div", "Dividende", divFiche(r.div), r.div_dh ? `${fmt(r.div_dh).replace(".", ",").replace(",00", "")} DH par action, dernier dividende` : "voir pourquoi"),
      E && !estFinanciere(r) && feH(FeLigne, { cle: "dette", lib: "Dette nette publiée", val: dette ? `${efNombre(Math.round(dette.v), "actions")} M DH` : "—",
        sous: dette ? `au ${jjmmaaaa(dette.cloture)}, chiffre de la société` : "non publiée par la société",
        texte: dette ? (dette.citation ? `« ${dette.citation} »` : "Chiffre publié par la société.") : "La société ne publie pas ce chiffre dans les documents lus.",
        lien: dette && feLien(dette.url, dette.page, "Document de la société") })),

    alertes.length > 0 && feH("div", { className: "fe-alerte" },
      feH("button", { type: "button", "aria-expanded": al, onClick: () => setAl(x => !x) }, alertes.map((x, i) => feH("span", { key: i }, `⚠ ${x.raison}`)), feH("u", null, al ? "fermer" : "voir le calcul")),
      al && feH(ResumeNote, { r })),
    feH("div", { className: "fe-score" },
      feH("button", { type: "button", "aria-expanded": score, onClick: () => setScore(x => !x) },
        feH("b", { style: { color: couleurChiffre(r) } }, exactBVC(vBVC)),
        feH("span", null, feH("strong", null, "Score BVC sur 100"), feH("small", null, "décrit la situation, ne prédit pas"), feH(DateScore, { s: r.score_bvc })),
        feH("span", { className: "fe-fiab" }, feH(Confiance, { r, sz: 13 }), feH("small", null, `données ${m.conf}/5`)),
        feH("u", { "aria-hidden": true }, score ? "⌄" : "›")),
      score && feH("div", { className: "fe-score-detail" }, feH(ScoreBVC, { s: r.score_bvc, conf: m.conf, sansValeur: true }), feH(DetailConfiance, { r }))));
}

/* « Sources et méthode » : ce que la fiche classique répétait sous chaque carte. */
function FicheSources({ r }) {
  const m = meta(r), dh = m.echange_median_dh;
  return feH("div", { className: "carte fe-sources" },
    feH(SourcesRatios, { r }),
    m.fond_asof && feH("p", null, `Fondamentaux relevés le ${jjmmaaaa(m.fond_asof)}.`),
    dh != null && feH("p", null, `Échangé par séance (médiane 20 séances) : ${montantEntier(dh)}.${dh < 100000 ? " Fiabilité plafonnée : un ordre courant déplacerait le cours." : ""}`),
    feH(RedFlags, { alertes: r.alertes }));
}
