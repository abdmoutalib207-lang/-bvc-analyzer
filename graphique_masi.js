/* ── GRAPHIQUE DU MASI — 03/10/2026, refondu et sorti du terminal le 18/12/2026 ──
   JavaScript sans JSX, chargé AVANT le bloc compilé de terminal.src.html :
   le bloc JSX touchait le seuil de 500 000 caractères où Babel passe en
   sortie compacte (tests/test_seuil_babel.py). Les outils communs du
   terminal (optionsTV, vueEntiere, PleinEcran, dateFR, fmtPrixFR) ne sont
   lus qu'au rendu : ils sont alors définis.

   Des CLÔTURES quotidiennes seulement (`pipeline/masi_history.json`) : pas
   d'ouverture, pas d'extrêmes, pas de volume. On trace donc une aire —
   dessiner des bougies inventerait trois prix sur quatre.

   18/12/2026, demande d'Abd Moutalib (capture de l'application TradingView) :
   grand chiffre en tête, variation de la période choisie, boutons de période
   en bas, bulle au survol, couleur selon le sens de la période.

   ⚠️ Même jour : la courbe montrait 16 087,06 (passage de 15h01) quand
   l'en-tête montrait la clôture de 16h01, 16 153,36 — l'historique n'était
   lu qu'à l'ouverture de la page. Il se relit désormais à chaque nouvelle
   valeur de l'en-tête, et le dernier point prend la valeur de l'en-tête quand
   les deux portent la même séance : la courbe ne peut plus le contredire. */
"use strict";

const MASI_PERIODES = [["5J", "5 J"], ["1M", "1 M"], ["3M", "3 M"], ["YTD", "YTD"], ["1A", "1 A"], ["3A", "3 A"], ["TOUT", "Tout"]];

// Séance de RÉFÉRENCE d'une période : la dernière clôture antérieure ou égale
// à la date de départ. La variation affichée se recalcule ainsi à la main,
// clôture contre clôture.
function debutPeriodeMASI(serie, k) {
  const n = serie.length;
  if (n < 2 || k === "TOUT") return 0;
  if (k === "5J") return Math.max(0, n - 1 - 5);
  const [a, m, j] = serie[n - 1].time.split("-").map(Number);
  let cible;
  if (k === "YTD") cible = `${a - 1}-12-31`;
  else {
    const mois = { "1M": 1, "3M": 3, "1A": 12, "3A": 36 }[k] || 3;
    cible = new Date(Date.UTC(a, m - 1 - mois, j)).toISOString().slice(0, 10);
  }
  let i = 0;
  for (let x = 0; x < n; x++) { if (serie[x].time <= cible) i = x; else break; }
  return i;
}

// La valeur de l'en-tête (data.json) fait foi pour sa séance.
function alignerSurEnTete(serie, masi) {
  if (!serie || !serie.length || !masi || !(masi.value > 0) || !masi.asof) return serie;
  const d = String(masi.asof).slice(0, 10), der = serie[serie.length - 1];
  if (d === der.time) return [...serie.slice(0, -1), { time: d, value: +masi.value }];
  if (d > der.time && !masi.stale) return [...serie, { time: d, value: +masi.value }];
  return serie;
}

const MASI_HAUSSE = "#00e5a0", MASI_BAISSE = "#ff4f5a", MASI_FOND = "#000";
// Police sans empattement du système, comme les applications de cotation.
const MASI_POLICE = "-apple-system,BlinkMacSystemFont,\"SF Pro Text\",\"Segoe UI\",Roboto,system-ui,sans-serif";
const signeMASI = v => v > 0 ? "+" : v < 0 ? "−" : "";
const nb2MASI = v => Math.abs(v).toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });


/* ── Onglets sous le graphique — 18/12/2026, demande d'Abd Moutalib ──
   « Aperçu » : la séance telle que le moteur l'a publiée (data.json → masi)
   et les extrêmes de CLÔTURE de la période affichée, calculés sur la série.
   « Actualités » : les derniers articles de la catégorie « bvc » de
   news.json, avec leur source et leur heure — des titres de presse, pas
   une lecture du terminal. ⚠️ « bvc » porte aussi des articles de la
   bourse de Tunis (Ilboursa, relevé le 18/12/2026) : ils sont écartés. */
const heureMASI = iso => { try { return maroc(iso).toLocaleString("fr-FR", { timeZone: "UTC", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }); } catch { return ""; } };

function ApercuMASI({ masi, serie, i0 }) {
  const h = React.createElement;
  const ligne = (lib, val, coul, note, coulNote) => h("div", { key: lib, style: { display: "flex", justifyContent: "space-between", gap: 12,
      padding: "10px 0", borderBottom: "1px solid #1c2230", fontSize: 14 } },
    h("span", { style: { color: "#8892a4" } }, lib),
    h("span", { style: { color: coul || "#e8eef8", fontWeight: 600, fontVariantNumeric: "tabular-nums", textAlign: "right" } }, val,
      note ? h("span", { style: { color: coulNote || "#8892a4", fontWeight: coulNote ? 600 : 400, fontSize: 12 } }, ` ${note}`) : null));
  const lignes = [];
  const m = masi || {};
  if (m.veille != null) lignes.push(ligne("Clôture précédente", fmtPrixFR(m.veille), null, m.veille_asof ? `(${dateFR(m.veille_asof)})` : ""));
  // L'en-tête s'efface quand le graphique est ouvert (25/12/2026) : ce qu'il était seul à dire vient ici.
  const pctMASI = v => `${signeMASI(v)}${nb2MASI(v)} %`, teinteMASI = v => v >= 0 ? MASI_HAUSSE : MASI_BAISSE;
  if (m.ytd_pct != null) lignes.push(ligne("Depuis janvier", pctMASI(m.ytd_pct), teinteMASI(m.ytd_pct)));
  const tot = (m.hausses || 0) + (m.baisses || 0) + (m.inchanges || 0);
  const barre = tot > 0 && h("div", { key: "barre", style: { padding: "10px 0", borderBottom: "1px solid #1c2230" } },
    h("div", { style: { display: "flex", justifyContent: "space-between", fontSize: 14, marginBottom: 6 } },
      h("span", { style: { color: "#8892a4" } }, "Largeur du marché"),
      h("span", { style: { fontSize: 13 } },
        h("span", { style: { color: MASI_HAUSSE } }, `${m.hausses} ▲`), "  ",
        h("span", { style: { color: MASI_BAISSE } }, `${m.baisses} ▼`), "  ",
        h("span", { style: { color: "#8892a4" } }, `${m.inchanges || 0} =`))),
    h("div", { style: { display: "flex", height: 6, borderRadius: 3, overflow: "hidden", background: "#1c2230" } },
      h("div", { style: { width: `${100 * m.hausses / tot}%`, background: MASI_HAUSSE } }),
      h("div", { style: { width: `${100 * (m.inchanges || 0) / tot}%`, background: "#5a6478" } }),
      h("div", { style: { width: `${100 * m.baisses / tot}%`, background: MASI_BAISSE } })));
  if (barre) lignes.push(barre);
  if (m.volume_mad != null) lignes.push(ligne("Volume (marché central)", montantEntier(m.volume_mad)));
  if (m.transactions != null) lignes.push(ligne("Transactions", m.transactions.toLocaleString("fr-FR")));
  const m20 = m.masi20;
  if (m20 && m20.value != null) {
    const c = m20.change_pct;
    lignes.push(ligne("MASI 20", fmtPrixFR(m20.value), null,
      `${c == null ? "" : `${signeMASI(c)}${nb2MASI(c)} %`}${m20.asof && m.asof && m20.asof !== m.asof ? ` ⚠ ${dateFR(m20.asof)}` : ""}`,
      c == null ? null : c >= 0 ? MASI_HAUSSE : MASI_BAISSE));
    if (m20.ytd_pct != null) lignes.push(ligne("MASI 20 depuis janvier", pctMASI(m20.ytd_pct), teinteMASI(m20.ytd_pct)));
  }
  if (serie && serie.length > 1) {
    const vue = serie.slice(i0);
    let hi = vue[0], lo = vue[0];
    for (const p of vue) { if (p.value > hi.value) hi = p; if (p.value < lo.value) lo = p; }
    lignes.push(ligne("Plus haute clôture de la période", fmtPrixFR(hi.value), null, `(${dateFR(hi.time)})`));
    lignes.push(ligne("Plus basse clôture de la période", fmtPrixFR(lo.value), null, `(${dateFR(lo.time)})`));
  }
  if (m.synthese_partielle) lignes.push(h("div", { key: "partiel", style: { fontSize: 12, color: "#ffd740", paddingTop: 8 } },
    "Synthèse de séance pas encore consolidée — volume et largeur à venir."));
  return h("div", null, ...lignes);
}

function ActualitesMASI() {
  const { useState, useEffect } = React, h = React.createElement;
  const [arts, setArts] = useState(null);
  useEffect(() => {
    let vivant = true;
    fetch("news.json?t=" + vpub()).then(r => r.ok ? r.json() : null)
      .then(d => { if (!vivant) return;
        const a = (d && d.articles || []).filter(x => x.category === "bvc" && x.scope !== "INTL" && x.source !== "Ilboursa" && x.title && x.url)
          .sort((x, y) => (y.date || "").localeCompare(x.date || "")).slice(0, 8);
        setArts(a); })
      .catch(() => { if (vivant) setArts([]); });
    return () => { vivant = false; };
  }, []);
  if (arts == null) return h("div", { style: { color: "#8892a4", fontSize: 13, padding: "12px 0" } }, "Chargement…");
  if (!arts.length) return h("div", { style: { color: "#8892a4", fontSize: 13, padding: "12px 0" } }, "Aucune actualité de la Bourse pour l'instant.");
  return h("div", null,
    ...arts.map(a => h("a", { key: a.id || a.url, href: a.url, target: "_blank", rel: "noopener noreferrer",
        style: { display: "block", padding: "12px 0", borderBottom: "1px solid #1c2230", textDecoration: "none" } },
      h("div", { style: { fontSize: 12, color: "#8892a4", marginBottom: 4 } }, `${a.source || ""} · ${heureMASI(a.date)}`),
      h("div", { style: { fontSize: 15, color: "#e8eef8", lineHeight: 1.35, fontWeight: 500 } }, a.title))),
    h("div", { style: { fontSize: 12, color: "#8892a4", paddingTop: 10 } }, "Titres de presse et communiqués, tels que publiés par leur source. Toutes les actualités : onglet « Actualités » du terminal."));
}

function GraphiqueMASI({ masi }) {
  const { useState, useEffect, useMemo, useRef } = React, h = React.createElement;
  const ref = useRef(null), refBulle = useRef(null), chart = useRef(null), aire = useRef(null);
  const [brute, setBrute] = useState(null);
  const [fenetre, setFenetre] = useState(() => { try { return localStorage.getItem("bvc_masi_periode") || "1A"; } catch { return "1A"; } });
  useEffect(() => { try { localStorage.setItem("bvc_masi_periode", fenetre); } catch {} }, [fenetre]);
  const fenetreRef = useRef(fenetre); fenetreRef.current = fenetre;
  const [plein, setPlein] = useState(false);
  const [onglet, setOnglet] = useState(() => { try { return localStorage.getItem("bvc_masi_onglet") || "apercu"; } catch { return "apercu"; } });
  useEffect(() => { try { localStorage.setItem("bvc_masi_onglet", onglet); } catch {} }, [onglet]);

  // Relue à chaque nouvelle valeur de l'en-tête, pas seulement au montage.
  const cle = masi ? `${masi.asof || ""}|${masi.value || ""}` : "";
  useEffect(() => {
    let vivant = true;
    fetch("pipeline/masi_history.json", { cache: "no-cache" }).then(x => x.json())
      .then(j => { if (vivant) setBrute(Object.entries(j.seances || {}).filter(([, v]) => v > 0)
        .sort(([a], [b]) => a < b ? -1 : 1).map(([d, v]) => ({ time: d, value: +v }))); })
      .catch(() => { if (vivant) setBrute(b => b || []); });
    return () => { vivant = false; };
  }, [cle]);
  const serie = useMemo(() => alignerSurEnTete(brute, masi), [brute, cle]);

  const n = serie ? serie.length : 0;
  const i0 = n > 1 ? debutPeriodeMASI(serie, fenetre) : 0;
  const ref0 = n > 1 ? serie[i0] : null, der = n > 0 ? serie[n - 1] : null, veille = n > 1 ? serie[n - 2] : null;
  const perf = ref0 && der ? der.value - ref0.value : null;
  const perfPct = perf != null && ref0.value ? perf / ref0.value * 100 : null;
  const sens = perf == null || perf >= 0 ? MASI_HAUSSE : MASI_BAISSE;
  const jour = der && veille ? der.value - veille.value : null;
  const jourPct = jour != null && veille.value ? jour / veille.value * 100 : null;

  // Création : une fois par série et par taille. Changer de période ne
  // reconstruit plus le graphique — on déplace seulement la vue.
  useEffect(() => {
    if (chart.current) { chart.current.remove(); chart.current = null; aire.current = null; }
    if (!ref.current || !serie || serie.length < 2) return;
    ref.current.innerHTML = "";
    const LW = window.LightweightCharts;
    const haut = plein ? Math.max(360, (window.innerHeight || 800) - 230) : ((window.innerWidth || 1000) < 640 ? 260 : 300);
    const base = optionsTV(LW, ref.current.offsetWidth || 600, haut);
    // 18/12/2026, deuxième passe : fond noir, échelle des prix à GAUCHE en
    // gris discret, sans cadre — comme la capture TradingView d'Abd Moutalib.
    const ch = LW.createChart(ref.current, { ...base,
      layout: { ...base.layout, background: { color: MASI_FOND }, textColor: "#6b7385", fontFamily: MASI_POLICE },
      grid: { vertLines: { visible: false }, horzLines: { visible: false } },
      crosshair: { ...base.crosshair,
        horzLine: { ...base.crosshair.horzLine, visible: false, labelVisible: false },
        vertLine: { ...base.crosshair.vertLine, style: LW.LineStyle.Solid, color: "#8892a4aa" } },
      leftPriceScale: { visible: true, borderVisible: false, scaleMargins: { top: 0.12, bottom: 0.06 } },
      rightPriceScale: { visible: false },
      timeScale: { ...base.timeScale, borderVisible: false } });
    chart.current = ch;
    const s = ch.addAreaSeries({ priceScaleId: "left", lineWidth: 2, priceLineVisible: true, priceLineStyle: LW.LineStyle.Dotted,
      lastValueVisible: true, crosshairMarkerRadius: 5, crosshairMarkerBorderColor: MASI_FOND });
    s.setData(serie); aire.current = s;
    const nn = serie.length;
    const bulle = prm => {
      const el = refBulle.current; if (!el) return;
      if (!prm || prm.logical == null || !prm.point) { el.style.opacity = "0"; return; }
      const k = Math.max(0, Math.min(nn - 1, Math.round(prm.logical)));
      const d = serie[k], p = k > 0 ? serie[k - 1].value : null;
      const dv = p != null ? d.value - p : null, dp = p ? dv / p * 100 : null;
      const c = dv == null ? "#8892a4" : dv >= 0 ? MASI_HAUSSE : MASI_BAISSE;
      el.innerHTML = `<div style="color:#8892a4;font-size:11px">${dateFR(d.time)}</div>` +
        `<div style="color:#fff;font-weight:700;font-size:14px">${fmtPrixFR(d.value)}</div>` +
        (dv != null ? `<div style="color:${c};font-size:12px">${signeMASI(dv)}${nb2MASI(dv)} (${signeMASI(dv)}${nb2MASI(dp)} %)</div>` : "");
      const W = ref.current ? ref.current.offsetWidth : 300, bw = el.offsetWidth || 120;
      el.style.left = `${Math.max(4, Math.min(W - bw - 60, prm.point.x - bw / 2))}px`;
      el.style.opacity = "1";
    };
    ch.subscribeCrosshairMove(bulle);
    const el = ref.current;
    // Double-clic, ou nouveau toucher sur la période active : vue de départ.
    const retour = () => vueEntiere(ch, nn, debutPeriodeMASI(serie, fenetreRef.current));
    el.addEventListener("dblclick", retour);
    const ro = new ResizeObserver(([e]) => { const w = Math.floor(e.contentRect.width); if (w > 50) { ch.applyOptions({ width: w }); vueEntiere(ch, nn, debutPeriodeMASI(serie, fenetreRef.current)); } });
    ro.observe(el);
    return () => { ro.disconnect(); el.removeEventListener("dblclick", retour);
      if (chart.current) { chart.current.remove(); chart.current = null; aire.current = null; } };
  }, [serie, plein]);

  // Période : la vue et la couleur suivent, sans reconstruire.
  useEffect(() => {
    if (!chart.current || !aire.current || n < 2) return;
    aire.current.applyOptions({ lineColor: sens, bottomColor: "rgba(0,0,0,0)",
      topColor: sens === MASI_HAUSSE ? "rgba(0,229,160,.28)" : "rgba(255,79,90,.28)" });
    vueEntiere(chart.current, n, i0);
  }, [serie, fenetre, plein, i0, n, sens]);

  const depuis = !ref0 ? "" : fenetre === "YTD" ? `depuis le 1er janvier (clôture du ${dateFR(ref0.time)})`
    : fenetre === "5J" ? `sur 5 séances, depuis le ${dateFR(ref0.time)}` : `depuis le ${dateFR(ref0.time)}`;
  const pilule = on => ({ flex: "1 1 0", minWidth: 0, maxWidth: 64, minHeight: 36, padding: "0 4px", borderRadius: 18,
    whiteSpace: "nowrap", border: "none", cursor: "pointer", fontFamily: MASI_POLICE, fontSize: 14,
    fontWeight: on ? 700 : 500, background: on ? "#2a3550" : "transparent", color: on ? "#fff" : "#8892a4",
    transition: "background .15s,color .15s" });
  const chiffres = { fontVariantNumeric: "tabular-nums" };

  // En-tête : pastille, nom de l'indice et sa place, puis le chiffre.
  const identite = h("div", { style: { display: "flex", alignItems: "center", gap: 12, marginBottom: 10 } },
    h("span", { "aria-hidden": true, style: { width: 40, height: 40, borderRadius: "50%", flex: "0 0 auto",
      display: "inline-flex", alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: 13,
      color: "#fff", background: "linear-gradient(135deg,#1e6fd9,#4db8ff)" } }, "MASI"),
    h("div", { style: { minWidth: 0 } },
      h("div", { style: { fontSize: 20, fontWeight: 700, color: "#fff", lineHeight: 1.2 } }, "MASI"),
      h("div", { style: { fontSize: 12, color: "#8892a4" } }, "Indice · Bourse de Casablanca")));
  const tete = der && h("div", { style: { padding: "2px 2px 6px" } },
    h("div", { style: { display: "flex", alignItems: "baseline", gap: 8, flexWrap: "wrap" } },
      h("span", { style: { ...chiffres, fontSize: "clamp(26px,7vw,34px)", fontWeight: 800, color: "#fff", letterSpacing: -.5 } }, fmtPrixFR(der.value)),
      h("span", { style: { fontSize: 12, color: "#8892a4", letterSpacing: 1 } }, "POINTS")),
    jour != null && h("div", { style: { ...chiffres, fontSize: 15, fontWeight: 700, color: jour >= 0 ? MASI_HAUSSE : MASI_BAISSE } },
      `${signeMASI(jour)}${nb2MASI(jour)} ${signeMASI(jour)}${nb2MASI(jourPct)} %`,
      h("span", { style: { fontWeight: 400, color: "#8892a4", fontSize: 12 } },
        ` · séance du ${dateFR(der.time)}${masi && masi.stale ? " ⚠" : ""}`)),
    perf != null && h("div", { style: { ...chiffres, fontSize: 13, marginTop: 2, color: sens } },
      `${signeMASI(perf)}${nb2MASI(perf)} ${signeMASI(perf)}${nb2MASI(perfPct)} % `,
      h("span", { style: { color: "#8892a4" } }, depuis)));

  const boutons = n > 1 && h("div", { className: "barre-graphe", role: "tablist", "aria-label": "Période du graphique",
      style: { display: "flex", alignItems: "center", gap: 4, marginTop: 8, maxWidth: 560 } },
    ...MASI_PERIODES.map(([k, lib]) => h("button", { key: k, role: "tab", "aria-selected": fenetre === k, className: "btn-graphe",
      title: k === fenetre ? "Revenir à la vue de départ" : undefined, style: pilule(fenetre === k),
      onClick: () => { if (k === fenetre && chart.current) vueEntiere(chart.current, n, i0); else setFenetre(k); } }, lib)),
    h("button", { key: "plein", className: "btn-graphe", onClick: () => setPlein(v => !v),
      title: plein ? "Réduire" : "Plein écran", "aria-label": plein ? "Réduire" : "Plein écran",
      style: { ...pilule(false), fontSize: 17 } }, plein ? "⤡" : "⤢"));

  const ongletBtn = (k, lib) => h("button", { key: k, role: "tab", "aria-selected": onglet === k, onClick: () => setOnglet(k),
    style: { minHeight: 40, padding: "0 18px", borderRadius: 20, cursor: "pointer", fontFamily: MASI_POLICE, fontSize: 15,
      fontWeight: onglet === k ? 700 : 500, border: "none", background: onglet === k ? "#fff" : "transparent",
      color: onglet === k ? "#000" : "#8892a4", transition: "background .15s,color .15s" } }, lib);
  const onglets = !plein && n > 1 && h("div", { style: { marginTop: 16 } },
    h("div", { role: "tablist", "aria-label": "Sous le graphique", style: { display: "flex", gap: 8, marginBottom: 4 } },
      ongletBtn("apercu", "Aperçu"), ongletBtn("actus", "Actualités")),
    onglet === "actus" ? h(ActualitesMASI) : h(ApercuMASI, { masi, serie, i0 }));

  const corps = h("div", { className: "graphique-masi", style: { background: MASI_FOND, borderRadius: 12, padding: "12px 10px", fontFamily: MASI_POLICE } },
    identite, tete,
    h("div", { style: { position: "relative" } },
      h("div", { ref }),
      h("div", { ref: refBulle, style: { ...chiffres, position: "absolute", top: 4, left: 8, zIndex: 3, pointerEvents: "none",
        opacity: 0, transition: "opacity .12s", background: "rgba(0,0,0,.92)", border: "1px solid #3a4256",
        borderRadius: 8, padding: "6px 10px", lineHeight: 1.4, whiteSpace: "nowrap" } })),
    serie && serie.length < 2 && h("div", { style: { fontSize: 11, color: "#8892a4", padding: 8 } }, "Historique du MASI indisponible."),
    boutons,
    n > 1 && h("div", { title: "Toucher ou survoler : valeur du jour · pincer ou molette : zoom · double-clic : vue de départ", style: { fontSize: 11, color: "#8892a4", marginTop: 8 } },
      `Clôtures quotidiennes · ${n} séances depuis le ${dateFR(serie[0].time)}`),
    onglets);

  return plein ? h(PleinEcran, { titre: "MASI — clôtures quotidiennes", fermer: () => setPlein(false) }, corps) : corps;
}
