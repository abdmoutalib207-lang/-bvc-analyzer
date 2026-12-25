/* Petites courbes du classement (25/12/2026) : trois mois de clôtures, entre
   le nom et le cours. Lues dans courbes.json (pipeline/courbes.py), un seul
   petit fichier chargé une fois. Une seule couleur, neutre : la courbe montre
   le chemin du cours, la variation du jour garde son vert ou son rouge.
   Fichier absent ou titre sans assez de clôtures : rien, jamais un faux trait. */
let COURBES = null, COURBES_PROMESSE = null;
function chargerCourbes() {
  if (!COURBES_PROMESSE) COURBES_PROMESSE = fetch(`./courbes.json?t=${Math.floor(Date.now() / 900000)}`)
    .then(r => r.ok ? r.json() : null).then(j => (COURBES = (j && j.titres) || {})).catch(() => (COURBES = {}));
  return COURBES_PROMESSE;
}
/* Points du tracé, dans une boîte de 100 × 28. */
function pointsCourbe(c) {
  const lo = Math.min(...c), hi = Math.max(...c), amp = hi - lo;
  return c.map((v, i) => `${(i * 100 / (c.length - 1)).toFixed(1)},${(amp ? 26 - (v - lo) / amp * 24 : 14).toFixed(1)}`).join(" ");
}
function CourbeTitre({ sym }) {
  const [t, setT] = React.useState(COURBES);
  React.useEffect(() => { let vivant = true;
    if (!t) chargerCourbes().then(x => { if (vivant) setT(x); });
    return () => { vivant = false; }; }, []);
  const s = t && t[sym];
  if (!s) return null;
  const j = d => d.split("-").reverse().join("/"), n = v => v.toLocaleString("fr-FR", { maximumFractionDigits: 2 });
  const dit = `Clôtures du ${j(s.du)} au ${j(s.au)} : de ${n(Math.min(...s.c))} à ${n(Math.max(...s.c))} DH`;
  return React.createElement("svg", { className: "courbe-titre", viewBox: "0 0 100 28", preserveAspectRatio: "none", role: "img", "aria-label": dit },
    React.createElement("title", null, dit),
    React.createElement("polyline", { points: pointsCourbe(s.c), fill: "none", stroke: "#4db8ff", strokeWidth: 1.5, strokeLinejoin: "round", vectorEffect: "non-scaling-stroke" }));
}
