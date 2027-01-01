/* ── FICHE : L'ESSENTIEL GROUPÉ — 25/12/2026, toutes les sociétés ──
   JavaScript sans JSX, chargé AVANT le bloc compilé de terminal.src.html
   (même raison que graphique_masi.js : tests/test_seuil_babel.py). Les outils
   du terminal (px, fmt, explRatio, chargerEtats, ScoreBVC…) ne sont lus qu'au
   rendu : ils sont alors définis.

   Demande d'Abd Moutalib : une fiche mieux organisée, sans copier un autre
   site. Trois questions, chaque chiffre une seule fois, sa source au toucher.
   Aucun chiffre n'est calculé ici, sauf le rendement de la part ordinaire
   (part ordinaire ÷ cours) : tout vient de data.json et des fichiers publiés. Une valeur absente reste « — », avec sa raison. */
"use strict";

/* Les n dernières périodes annuelles d'une grandeur, valeurs publiées seules.
   Fonction pure, exécutée sous node par tests/test_fiche_essentiel.py. */
function feSerie(e, cle, n) {
  const v = e && e.vues && e.vues.annuel, cs = v && v.cellules[cle];
  if (!cs) return [];
  return v.periodes.map((p, i) => {
    const c = cs[i] || {}, d = (e.documents || [])[c.d];
    return { an: p.libelle, norme: p.norme || null, v: typeof c.v === "number" && isFinite(c.v) ? c.v : null,
      url: d ? d.u : null, page: c.p == null ? null : c.p, c: c.c || null };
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

/* Bénéfice : la part du groupe ; à défaut (comptes sociaux), le résultat net de la société. */
function feBenefice(e, n) {
  const g = feSerie(e, "resultat_net_part_groupe", n);
  return g.some(x => x.v != null) ? g : feSerie(e, "resultat_net_ensemble", n);
}
/* Le nom que la société donne à son activité : chiffre d'affaires, produit net bancaire, primes… */
const feNom = (e, cle, defaut) => { const l = ((e && e.lignes) || []).find(x => x.cle === cle); return ((l && (l.graphique || l.libelle)) || defaut).split(/ [/(]/)[0]; };
/* Assureur : la ligne lue dans la pièce change de nom avec IFRS 17 (« Primes émises », puis
   « Produits des activités d'assurance » ou « Chiffre d'affaires »). Deux mesures différentes :
   on ne garde que les années qui portent le nom de la dernière, et on dit l'autre. */
const feLibelle = x => (x.c || "").replace(/^\d+[a-z]?\s+/, "").split(/\s+[-(]?\d/)[0].trim();
function feActivite(e, n) {
  const serie = feSerie(e, "chiffre_affaires", n), nom = feNom(e, "chiffre_affaires", "Chiffre d'affaires");
  if (!/^Primes/.test(nom)) return { nom, serie, avant: null };
  const lus = serie.filter(x => x.v != null), der = lus[lus.length - 1];
  if (!der || !feLibelle(der)) return { nom, serie, avant: null };
  const autre = lus.filter(x => feLibelle(x) !== feLibelle(der)).pop();
  return { nom: feLibelle(der), serie: serie.filter(x => x.v == null || feLibelle(x) === feLibelle(der)),
    avant: autre ? { nom: feLibelle(autre), an: autre.an, v: autre.v } : null };
}
/* La dette publiée la plus récente, avec sa base : Oulmès, Agma, Aluminium du Maroc et Balima
   publient celle de la société seule, SNEP ne précise pas. */
const FE_DETTES = [["dette_nette_publiee", ""], ["dette_nette_societe_seule", ", société seule sans ses filiales"], ["dette_nette_perimetre_nd", ", périmètre non précisé"]];
const feDetteT = t => {   // indicateurs trimestriels : TGCC, 2 100 en juin, 3 831 en septembre
  const s = ((t && t.soldes) || []).find(x => x.cle === "endettement_net" && x.unite === "MDH" && typeof x.valeur === "number");
  if (!s) return null;
  const d = (t.sources || [])[s.source] || {}, p = (t.precisions || []).find(x => x.libelle === "Périmètre");
  return { v: s.valeur, cloture: t.fin_periode, citation: null, page: (d.pages || [])[0] || null, url: d.url || null,
    base: p && p.texte !== "consolidé" ? `, périmètre ${p.texte}` : "" };
};
const feDette = (e, t) => FE_DETTES.map(([k, base]) => { const x = feDerniere(e, k); return x && { ...x, base }; })
  .concat(feDetteT(t)).filter(Boolean).reduce((a, x) => !a || x.cloture > a.cloture ? x : a, null);
const feDate = d => String(d || "").slice(0, 10).split("-").reverse().join("/");

/* Les états financiers d'un titre, ou null tant qu'ils ne sont pas là ; jamais ceux du titre précédent. */
function useEtats(sym) {
  const [e, setE] = React.useState(null);
  React.useEffect(() => { let vivant = true;
    chargerEtats(sym).then(j => { if (vivant) setE(j); }); return () => { vivant = false; }; }, [sym]);
  return e && e.ticker === sym ? e : null;
}

/* POURQUOI UN RATIO N'EST PAS LÀ (28/12/2026). « Terme manquant dans les comptes relevés » s'écrivait
   aussi quand les chiffres figuraient plus bas (31 fiches : Stroc, Cartier Saada, le ROE 12 mois d'Holcim…).
   Un chiffre n'est dit manquant que s'il l'est dans les états financiers, avec la raison du relevé.
   Fonctions pures, essayées sur les 83 titres par tests/test_textes_fiches.py. */
const FE_BENEFICE = ["resultat_net_part_groupe", "resultat_net_ensemble"], FE_FONDS = ["capitaux_propres_part_groupe"];
function feAu(E, vue, cloture, cles) {
  const v = E.vues[vue], i = v ? v.periodes.findIndex(p => p.cloture === cloture) : -1;
  const lues = i < 0 ? [] : cles.map(k => (v.cellules[k] || [])[i] || {});
  const c = lues.find(x => typeof x.v === "number" && isFinite(x.v));
  return c ? { v: c.v } : { v: null, motif: lues.length && lues[0].n != null ? (E.textes || [])[lues[0].n] : null };
}
const feMDH = v => `${efNombre(v, "MDH")} millions de DH`;
function feSansRatio(cle, r, E) {
  const m = r._meta || {}, fusion = (r.ratios_publies || {})[`${cle}_avant_fusion`];
  if (m.comptes_absents) return `Aucun compte récent : dernier dépôt le ${feDate(m.comptes_absents.dernier_depot)}.`;
  if (!E) return "Les comptes de la société ne sont pas affichés pour l'instant : la raison se lira avec eux.";
  const fin = vue => ((E.vues[vue] || {}).periodes || []).map(p => p.cloture).slice(-1)[0] || "";
  const an = fin("annuel"), s = fin("semestriel"), avant = s && `${s.slice(0, 4) - 1}${s.slice(4)}`;
  const T = (nom, vue, au, cles) => ({ nom, au, ...feAu(E, vue, au, cles) });
  const termes = cle === "roe_2025" ? [T("bénéfice", "annuel", an, FE_BENEFICE), T("fonds propres", "annuel", an, FE_FONDS)]
    : cle === "roe_12m" ? [T("bénéfice", "annuel", an, FE_BENEFICE), T("bénéfice", "semestriel", s, FE_BENEFICE),
      T("bénéfice", "semestriel", avant, FE_BENEFICE), T("fonds propres", "semestriel", s, FE_FONDS)]
    : [T("bénéfice", "semestriel", s, FE_BENEFICE), T(feNom(E, "chiffre_affaires", "Chiffre d'affaires").toLowerCase(), "semestriel", s, ["chiffre_affaires"])];
  const lu = x => x.nom === "bénéfice" && x.v < 0 ? `perte de ${feMDH(-x.v)}` : `${x.nom} de ${feMDH(x.v)}`;
  const chiffres = cle === "roe_2025" && termes.every(x => x.v != null) ? `\nExercice clos le ${feDate(an)} : ${termes.map(lu).join(", ")}.` : "";
  const fp = termes.find(x => x.nom === "fonds propres"), manque = termes.filter(x => x.v == null);
  if (fp && fp.v != null && fp.v <= 0) return `Fonds propres négatifs (${feMDH(fp.v)} au ${feDate(fp.au)}) : ce ratio n'aurait pas de sens.${chiffres}`;
  if (fusion) return `Ces comptes sont d'avant la fusion (${String(fusion.etiquette || "").split(" — ").pop()}) : ils ne décrivent pas la société cotée aujourd'hui.${chiffres}`;
  const entree = fp && /^introduite en bourse le (\d\d\/\d\d\/\d{4})/.exec(m.pb_motif || "");
  if (entree) return `Entrée en bourse le ${entree[1]}, après ces comptes : les fonds propres d'avant ne décrivent pas la société d'aujourd'hui.${chiffres}`;
  if (cle === "roe_2025" && !/-12-31$/.test(an)) return `Exercice décalé : il ne suit pas l'année civile, il n'y a donc pas de ROE 2025.${chiffres}`;
  if (manque.length) return `Chiffre absent des comptes relevés : ${manque.map(x => `${x.nom} au ${feDate(x.au)}`).join(", ")}.${manque[0].motif && !/introuvable/.test(manque[0].motif) ? `\n${manque[0].motif}` : ""}`;
  return `Les chiffres nécessaires sont relevés (voir « États financiers »), mais ce ratio n'en est pas encore tiré.${chiffres}`;
}
/* « Dernier semestre » sans tableau : relevé ailleurs sur la fiche, pas de semestre à cette date, ou
   vraiment non relevé (null). La fiabilité écrivait « dernier semestre relevé » à côté de « non relevé ». */
function feSemestre(r, E) {
  const c = r.comptes_s1, D = r.ratios_devise;
  if (!c || c.etat === "releve") return null;
  if (/^exercice décalé/.test(c.motif || "")) return { court: "exercice décalé", titre: "Pas de semestre à cette date" };
  if (E && feAu(E, "semestriel", c.fin_periode, FE_BENEFICE).v != null)
    return { court: "voir « États financiers »", titre: "Chiffres dans « États financiers », plus bas", x: "Ce semestre est relevé, mais ce tableau ne le reprend pas." };
  if (D && D.ratios && D.ratios.per_12m) return { court: `comptes en ${D.devise}`, titre: `Relevé en ${D.devise}`, x: "Ce semestre sert aux ratios de la fiche ; il n'est pas converti en dirhams ici." };
  return null;
}
/* Deux jeux de comptes sur une même fiche (Dari Couspate) : états financiers de la société seule,
   ratios sur les comptes consolidés. Chaque chiffre dit alors le sien. */
function fePerimetres(r, E) {
  const b = ((r.comptes_s1 || {}).precisions || []).find(x => x.champ === "base");
  return E && E.perimetre === "social" && b && /^résultat net consolidé/.test(b.texte || "") ? { etats: "social", ratios: "consolidé" } : null;
}

/* Ce que le lecteur doit savoir avant les chiffres : des faits établis, chacun avec sa source. */
function feAvis(r) {
  const m = r._meta || {}, l = [];
  (r.a_savoir || []).filter(f => f.en_tete).forEach(f => l.push({ cle: "situation", t: f.titre, x: f.texte, url: f.url, page: (f.pages || [])[0] }));
  if (m.comptes_absents) l.push({ cle: "absents", t: "Aucun compte récent", x: `dernier dépôt le ${feDate(m.comptes_absents.dernier_depot)} : ${m.comptes_absents.motif}.` });
  (m.rupture_methode || []).forEach(x => l.push({ cle: "methode", t: "Changement de méthode comptable", x: `au ${feDate(x.date_effet)} (comptes ${x.premier_exercice}) — ${x.nature}. Non comparable : ${x.non_comparable}.`, s: x.source, page: (x.pages || [])[0] }));
  if (m.comptes_plus_recents) l.push({ cle: "recents", t: `Publication du ${feDate(m.comptes_plus_recents.date)} à lire`, x: `${m.comptes_plus_recents.titre}. Parue après le relevé de nos fondamentaux : les ratios peuvent ne pas en tenir compte.`, url: m.comptes_plus_recents.url });
  const cac = (r.ratios_publies || {}).reserve_cac;
  if (cac) l.push({ cle: "cac", t: "Réserve des commissaires aux comptes", x: cac.texte, s: cac.source });
  return l;
}
/* La place dans le secteur, dite dans la note du ratio : position et médiane, sans jugement. */
const feRang = (r, cle) => { const e = (r.rang_secteur || {})[cle];
  return !e || (cle === "pe" && perNSr(r)) || (cle === "div" && +r.div === 0) ? "" : `\nSecteur ${e.secteur} : ${e.rang}ᵉ sur ${e.pairs}, médiane ${String(e.mediane_secteur).replace(".", ",")}.`; };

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
      feH("b", null, x.v == null ? "—" : efNombre(Math.round(x.v), "actions")), feH("span", null, x.an.replace(/^20(\d\d\/\d\d)$/, "$1"))))));
}

/* ── DIVIDENDES VERSÉS — 31/12/2026 ── docs/NOTES_TERMINAL.md § 21.
   datasets/dividendes_publies.json : le calendrier de la Bourse, déjà recoupé
   avec les pièces de l'AMMC. Fichier illisible : la ligne « Dividende » reste
   ce qu'elle était, le reste n'apparaît pas. */
let FE_DIV_P = null;
const feChargerDividendes = () => FE_DIV_P || (FE_DIV_P = fetch("datasets/dividendes_publies.json?t=" + vpub())
  .then(x => x.ok ? x.json() : null).catch(() => null).then(j => { if (!j) FE_DIV_P = null; return j; }));
function useDividendes(sym) {
  const [j, setJ] = React.useState(null);
  React.useEffect(() => { let vivant = true; feChargerDividendes().then(x => { if (vivant) setJ(x); }); return () => { vivant = false; }; }, [sym]);
  return j && j.titres && j.titres[sym] ? { ...j.titres[sym], source: j.source, releve: j.releve, annees: j.annees } : null;
}
const fePart = n => `dont ${feDH(n)} exceptionnel${n >= 2 ? "s" : ""}`;
const feDH = n => fmt(n).replace(".", ",").replace(",00", "");
/* Les lignes du tableau : l'année la plus récente d'abord, une année vide est dite,
   un total seulement quand l'année a plusieurs lignes. Fonction pure (test_dividendes_fiche.py). */
function feVersements(V, jour) {
  return [...V.annees].reverse().flatMap(an => {
    const l = V.l.filter(x => x.d.slice(0, 4) === an);
    if (!l.length) return [{ an, vide: true }];
    const lignes = l.map(x => ({ ...x, an, annonce: x.d > jour }));
    return l.length > 1 ? [...lignes, { an, total: Math.round(l.reduce((s, x) => s + x.m, 0) * 1e4) / 1e4 }] : lignes;
  });
}
function FeVersements({ V }) {
  const bornes = `${V.annees[0]} à ${V.annees[V.annees.length - 1]}`;
  if (!V.l.length) return feH("p", { className: "fe-s", "data-versements": "aucun" }, `Aucun versement de ${bornes} au calendrier de la Bourse.`);
  const lignes = feVersements(V, new Date().toISOString().slice(0, 10));
  return feH("details", { className: "fe-versements", "data-versements": V.l.length },
    feH("summary", null, `Versements de ${bornes}`),
    feH("table", null,
      feH("thead", null, feH("tr", null, ["Détaché le", "Payé le", "DH par action"].map(t => feH("th", { key: t, scope: "col" }, t)))),
      feH("tbody", null, lignes.map((x, i) => x.vide ? feH("tr", { key: i }, feH("td", null, x.an), feH("td", { colSpan: 2 }, "rien au calendrier de la Bourse"))
        : x.total != null ? feH("tr", { key: i, className: "fe-total" }, feH("td", { colSpan: 2 }, `Total ${x.an}`), feH("td", null, feDH(x.total)))
        : feH("tr", { key: i }, feH("td", null, jjmmaaaa(x.d), x.annonce && feH("small", null, "annoncé")), feH("td", null, jjmmaaaa(x.p)),
          feH("td", null, feDH(x.m), x.e && feH("small", null, "exceptionnel"), x.v != null && feH("small", null, `${feDH(x.v)} à l'époque`)))))),
    V.l.some(x => x.v != null) && feH("p", null, "Montants ramenés à une action d'aujourd'hui : le nombre d'actions a changé depuis."),
    feH("p", null, "Qui achète l'action à partir du jour du détachement ne reçoit pas ce dividende."),
    V.note && feH("p", null, V.note.texte, " ", V.note.url && feLien(V.note.url, V.note.page, "Document de la société")),
    feH("p", null, `Source : ${V.source}, relevé le ${jjmmaaaa(V.releve)}. Un dividende annoncé depuis n'y figure pas.`));
}

function FicheEssentiel({ r, price, seance, favori, basculer, graphique }) {
  const sym = r.symbol || r.ticker, m = meta(r);
  const [score, setScore] = React.useState(false), [al, setAl] = React.useState(false);
  const V = useDividendes(sym), exc = V && V.dernier && Math.abs(V.dernier.o + V.dernier.e - r.div_dh) < 0.006 ? V.dernier : null;
  const E = useEtats(sym), deux = fePerimetres(r, E), cons = deux ? ` · ${deux.ratios}` : "", soc = deux ? ` · ${deux.etats}` : "";
  const act = feActivite(E, 3), ca = act.serie, rn = feBenefice(E, 3);
  const src = [...rn].reverse().find(x => x.url), barres = ca.some(x => x.v != null) && rn.some(x => x.v != null), rupture = feRupture(rn), detteLue = feDette(E, r.trimestre);
  /* Une dette d'avant le dernier exercice ne décrit plus la société : elle passe dans la note. */
  const an = E ? E.vues.annuel.periodes.slice(-1)[0].cloture : "", dette = detteLue && detteLue.cloture >= an ? detteLue : null, ancienne = dette ? null : detteLue;
  const roe = (r.ratios_publies || {}).roe_2025, sansObjet = roeSansObjet(r);
  /* Comptes en devise étrangère (Ennakl, dinars tunisiens) : les ratios du moteur dans cette monnaie. */
  const D = r.ratios_devise, dv = D && D.ratios ? D.ratios : {}, financiere = estFinanciere(r), avis = feAvis(r);
  const txtDevise = x => `${x.formule.replace(/\./g, ",")}.\nComptes publiés en ${D.devise}.\nSources : ${x.sources.map(k => `${k.document} p. ${k.page}`).join(" ; ")}.`;
  const lc = coursDe(r), ancien = m.stale || (!!m.asof && !!seance && m.asof < seance), v = varSeance(r);
  const reserve = reserveEnTete(r), alertes = (r.alertes || {}).liste || [];
  const marque = cle => reserve && reserve.sur === (cle === "pb" ? "le P/B" : "le BPA") ? " · ⚠ avec réserve" : "";
  const L = (cle, lib, val, sous, texte) => feH(FeLigne, { key: cle, cle, lib, val, sous, texte: texte || (explRatio(cle, r, price) || "") + feRang(r, cle) });
  const bas = r.l52w, haut = r.h52w, pos = bas && haut && haut > bas ? Math.min(100, Math.max(0, (price - bas) / (haut - bas) * 100)) : null;
  const vBVC = valeurBVC(r);
  return feH("div", { className: "fe" },
    feH("div", { className: "fe-tete" },
      feH(CompanyLogo, { sym: tk(r), logo: r.symbol, sector: r.sector, size: 42 }),
      feH("div", { className: "fe-nom" }, feH("h2", null, r.name || tk(r)), feH("span", null, `${tk(r)}${r.sector ? ` · ${r.sector}` : ""}`)),
      feH("div", { className: "fe-prix" }, feH("b", null, `${px(price)} DH`),
        feH("span", { style: { color: VC(v) } }, v == null ? "—" : v === 0 ? "0,00 %" : `${v > 0 ? "▲" : "▼"} ${fmt(Math.abs(v)).replace(".", ",")} %`, r.chg_alert && feH(Terme, { id: "eclair", nu: true }, " ⚡"))),
      feH("button", { type: "button", className: "etoile", "aria-pressed": favori, title: favori ? "Retirer des favoris" : "Ajouter aux favoris", onClick: basculer, style: { color: favori ? "#ffd740" : "#8892a4" } }, favori ? "★" : "☆")),
    feH("div", { className: "fe-date", "data-date": "cours" },
      ancien ? feH(Perime, { r, force: true, prefixe: !m.asof ? "cours " : lc.etat === "cloture" ? "clôture du " : "cours du ", sz: 12, ml: 0 }) : feH("span", null, lc.complet),
      feH("span", null, r.echange_dh > 0 ? `${montantEntier(r.echange_dh)} échangés` : r.vol > 0 ? `${volumeCourt(r)} échangés` : "non échangé à cette séance")),
    reserve && !reserve.sur && feH("div", { className: "fe-reserve", style: { color: reserve.c } }, "⚠ ", feH(Terme, { id: m.susp ? "suspendu" : m.conf <= 1 ? (m.reprise_recente ? "reprise" : "donnees_insuffisantes") : "confiance", nu: true }, reserve.texte),
      m.susp && feH("span", null, `${m.suspDepuis ? ` depuis le ${feDate(m.suspDepuis)}` : ""}${m.statut_juridique ? ` · ${m.statut_juridique}` : ""}${m.suspMotif && !m.statut_juridique ? ` — ${sansNom(m.suspMotif)}` : ""}`)),
    avis.length > 0 && feH("div", { className: "fe-avis" }, avis.map((a, k) => { const u = a.url || (/https?:\/\/\S+?\.pdf/.exec(a.s || "") || [])[0];
      return feH("details", { key: k, "data-avis": a.cle }, feH("summary", null, `⚠ ${a.t}`),
        feH("p", null, a.x), u ? feH("p", null, feLien(u, a.page, "Document officiel")) : a.s && feH("p", null, `Source : ${a.s}`)); })),
    graphique && feH("div", { className: "fe-graphique" }, graphique),
    pos != null && feH("div", { className: "fe-an" }, feH("div", null, feH("i", { style: { left: `calc(${pos}% - ${pos * 0.12}px)` } })),
      feH("span", null, `plus bas 1 an ${px(bas)}`), feH("span", null, `plus haut ${px(haut)}`)),

    feH("section", { className: "fe-bloc fe-vert" }, feH("h3", null, "Combien paie-t-on la société ?"),
      L("pe", libPER(r), perTxtR(r), r.pe == null || perNSr(r) ? "voir pourquoi" : surCapital(r) ? `sur les ${surCapital(r).actions.toLocaleString("fr-FR")} actions actuelles${marque("pe")}` : r.pe_devise ? `comptes en ${D.devise}` : `${px(price)} DH ÷ ${fmt(bpaPER(r)).replace(".", ",")} DH de bénéfice par action${cons}${marque("pe")}`),
      per12(r) && L("pe12", "PER TTM", per12(r), r.pe_exception ? `exception : ${r.pe_exception.base}` : /\d{4}-\d\d-\d\d$/.test(r.pe_12m_base || "") ? `12 mois au ${jjmmaaaa(r.pe_12m_base.slice(-10))}${cons}` : `12 derniers mois${cons}`),
      r.pb == null && dv.pb ? L("pb", "P/B", fmt(dv.pb.valeur).replace(".", ","), `comptes en ${D.devise}`, `P/B = ${txtDevise(dv.pb)}`)
        : L("pb", "P/B", pbNSr(r) ? "n.s." : r.pb == null ? "—" : fmt(r.pb).replace(".", ","), r.pb != null && m.pb_fonds_propres_au ? `fonds propres au ${jjmmaaaa(m.pb_fonds_propres_au)}${cons}${marque("pb")}` : "voir pourquoi"),
      L("cap", "Capitalisation", r.cap ? `${fmtM(r.cap).replace(".", ",")} DH` : "—", "cours × nombre d'actions"),
      D && D.capitalisation && feH("p", { className: "fe-s" }, `Comptes en ${D.devise}. Cours converti au taux de la Banque centrale de Tunisie du ${dateFait(D.capitalisation.date_taux)} : ${String(D.capitalisation.taux).replace(".", ",")} ${D.devise} pour 1 DH${D.capitalisation.ecart_jours ? ` (dernier taux publié ; cours du ${dateFait(D.capitalisation.date_cours)})` : ""}.`)),

    feH("section", { className: "fe-bloc fe-bleu" }, feH("h3", null, "Que gagne-t-elle ?", barres && feH("small", null, " en millions de DH")),
      barres && feH("div", { className: "fe-deux" }, feH(FeBarres, { titre: act.nom + soc, serie: ca }), feH(FeBarres, { titre: `Bénéfice net${soc}`, serie: rn })),
      barres && deux && feH("p", { className: "fe-s" }, "La société publie deux comptes : « social », elle seule ; « consolidé », avec ses filiales. Les barres montrent le premier, les ratios utilisent le second."),
      barres && rupture && feH("p", { className: "fe-s" }, `Règles comptables changées en ${rupture} : ne pas comparer aux années d'avant.${act.avant ? ` Avant, la société publiait « ${act.avant.nom} » (${efNombre(Math.round(act.avant.v), "actions")} en ${act.avant.an}), une autre mesure.` : ""}`),
      src && src.url && feH("p", null, feLien(src.url, src.page, `Rapport ${src.an}`)),
      roe == null && !sansObjet && dv.roe_2025
        ? L("roe", "ROE 2025", `${fmt(dv.roe_2025.valeur, 1).replace(".", ",")} %`, `comptes en ${D.devise}`, `ROE = ${txtDevise(dv.roe_2025)}`)
        : feH(FeLigne, { cle: "roe", lib: "ROE 2025", val: sansObjet ? "sans objet" : roe ? `${fmt(roe.valeur, 1).replace(".", ",")} %` : "—",
          sous: sansObjet ? "voir pourquoi" : roe ? `bénéfice 2025 ÷ fonds propres${cons}` : "voir pourquoi",
          texte: sansObjet || (roe ? `Bénéfice net ÷ fonds propres.\n${roe.formule.replace(/\./g, ",").replace("MMAD", "millions de DH")}, comptes au ${jjmmaaaa(roe.date)}.\nCalculé par BVC Analyzer sur les comptes déposés à l'AMMC.` : feSansRatio("roe_2025", r, E)),
          lien: src && feLien(src.url, src.page, `Rapport ${src.an}`) })),

    feH("section", { className: "fe-bloc fe-jaune" }, feH("h3", null, E && !financiere ? "Que verse-t-elle, que doit-elle ?" : "Que verse-t-elle ?"),
      L("div", "Dividende", divFiche(r.div), !r.div_dh ? "voir pourquoi" : `${feDH(r.div_dh)} DH par action, ${exc ? fePart(exc.e) : V && V.note && V.note.court || "dernier dividende"}`,
        exc && `${explRatio("div", r, price)}\nCe rendement compte la part exceptionnelle, que la société peut ne pas renouveler.${feRang(r, "div")}`),
      exc && price > 0 && feH(FeLigne, { cle: "div_ordinaire", lib: "Sans l'exceptionnel", val: divFiche(exc.o / price * 100), sous: `${feDH(exc.o)} DH par action, part ordinaire`,
        texte: `Rendement de la seule part ordinaire.\n${feDH(exc.o)} DH ÷ ${px(price)} DH.`, lien: feLien(exc.url, exc.page, "Document de la société") }),
      V && feH(FeVersements, { V }),
      E && !financiere && feH(FeLigne, { cle: "dette", lib: "Dette nette publiée", val: dette ? `${efNombre(Math.round(dette.v), "actions")} M DH` : "—",
        sous: dette ? `au ${jjmmaaaa(dette.cloture)}, chiffre de la société${dette.base}` : ancienne ? `rien de lu après le ${jjmmaaaa(ancienne.cloture)}` : "non publiée par la société",
        texte: dette ? (dette.citation ? `« ${dette.citation} »` : "Chiffre publié par la société.") : ancienne ? `Dernier chiffre lu : ${efNombre(Math.round(ancienne.v), "actions")} millions de DH au ${jjmmaaaa(ancienne.cloture)}, trop ancien pour dire sa dette d'aujourd'hui.` : "La société ne publie pas ce chiffre dans les documents lus.",
        lien: detteLue && feLien(detteLue.url, detteLue.page, "Document de la société") })),

    alertes.length > 0 && feH("div", { className: "fe-alerte" },
      feH("button", { type: "button", "aria-expanded": al, onClick: () => setAl(x => !x) }, alertes.map((x, i) => feH("span", { key: i }, `⚠ ${x.raison}`)), feH("u", null, al ? "fermer" : "voir le calcul")),
      al && feH(ResumeNote, { r })),
    feH("div", { className: "fe-score" },
      feH("button", { type: "button", "aria-expanded": score, onClick: () => setScore(x => !x) },
        feH("b", { style: { color: couleurChiffre(r) } }, exactBVC(vBVC)),
        feH("span", null, feH("strong", null, "Score BVC sur 100"), feH("small", null, vBVC == null ? `${etatBVC(r)}${r.score_bvc && r.score_bvc.motif ? ` : ${r.score_bvc.motif}` : ""}` : "décrit la situation, ne prédit pas"), feH(DateScore, { s: r.score_bvc })),
        feH("span", { className: "fe-fiab" }, feH(Confiance, { r, sz: 13 }), feH("small", null, `données ${m.conf}/5`)),
        feH("u", { "aria-hidden": true }, score ? "⌄" : "›")),
      score && feH("div", { className: "fe-score-detail" }, feH(ScoreBVC, { s: r.score_bvc, conf: m.conf, muet: techniqueMuette(r), sansValeur: true }), feH(DetailConfiance, { r }))));
}

/* « Sources et méthode » : ce que la fiche classique répétait sous chaque carte. */
function FicheSources({ r }) {
  const m = meta(r), dh = m.echange_median_dh;
  return feH("div", { className: "carte fe-sources" },
    feH(SourcesRatios, { r }),
    m.fond_asof && feH("p", null, `Fondamentaux relevés le ${jjmmaaaa(m.fond_asof)}.`),
    dh != null && feH("p", null, feH(Terme, { id: "liquidite" }, "Échangé par séance"), ` (médiane 20 séances) : ${montantEntier(dh)}.${dh < 100000 ? " Fiabilité plafonnée : un ordre courant déplacerait le cours." : ""}`),
    feH(RedFlags, { alertes: r.alertes }));
}
