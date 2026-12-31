// Télécharge des bulletins de la cote de la Bourse de Casablanca avec Playwright
// (le site se lit avec un navigateur, TLS strict, jamais avec `curl -k`).
//
//   node tools/telecharger_bulletin_cote.js <url> <fichier.pdf>
//   node tools/telecharger_bulletin_cote.js --seances <dossier> AAAA-MM-JJ [AAAA-MM-JJ…]
//
// puis : python3 -I pipeline/bulletin_cote.py <fichier.pdf>
//        python3 pipeline/controle_clotures.py --dossier <dossier>
//
// Le fichier est lu par fetch DANS la page, donc avec la vérification TLS du
// navigateur : la chaîne de certificats du site est incomplète, et un client
// Node la refuse (27/12/2026). Un bulletin absent (404) est dit, pas inventé.
//
// La Bourse réécrit le bulletin du soir plusieurs fois : lu au mauvais moment,
// il arrive coupé (30/12/2026, 17 h 58). Un fichier sans sa fin (%%EOF) n'est pas
// écrit ; on le redemande une minute plus tard, trois essais en tout.
const fs = require('fs');
const path = require('path');
const { chromium } = require(process.env.BVC_PLAYWRIGHT || 'playwright');
const SITE = 'https://www.casablanca-bourse.com';
const urlDe = (d) => {
  const [a, m, j] = d.split('-');
  return `${SITE}/sites/default/files/bulletins/${a}-${m}/fr/BCFR_${a}${m}${j}.pdf`;
};
const entier = (pdf) => pdf.subarray(0, 5).toString() === '%PDF-'
  && pdf.subarray(-1024).toString('latin1').includes('%%EOF');
(async () => {
  const args = process.argv.slice(2);
  const lot = args[0] === '--seances'
    ? args.slice(2).map((d) => [urlDe(d), path.join(args[1], `${d}.pdf`)])
    : [[args[0], args[1]]];
  const b = await chromium.launch();
  try {
    const p = await b.newPage();
    // Trois essais : une coupure de quelques secondes n'est pas une soirée sans bulletin.
    // L'accueil ne sert qu'à se placer sur le domaine : s'il répond par une erreur
    // (502 le 30/12/2026 au soir), les bulletins se demandent quand même.
    for (let essai = 1; ; essai++) {
      let repond = false;
      try {
        const r0 = await p.goto(`${SITE}/`, { waitUntil: 'domcontentloaded', timeout: 60000 });
        repond = Boolean(r0);
        if (r0 && r0.ok()) break;
        throw new Error(`accueil : HTTP ${r0 && r0.status()}`);
      } catch (e) {
        console.error(`essai ${essai} : ${e.message}`);
        if (essai === 3 && repond) break;
        if (essai === 3) throw e;
        await p.waitForTimeout(20000);
      }
    }
    for (const [url, out] of lot) {
      const lire = () => p.evaluate(async (u) => {
        const r = await fetch(u);
        if (!r.ok) return { statut: r.status };
        const t = new Uint8Array(await r.arrayBuffer());
        let s = '';
        for (let i = 0; i < t.length; i += 8192) s += String.fromCharCode.apply(null, t.subarray(i, i + 8192));
        return { statut: r.status, modifie: r.headers.get('last-modified'), b64: btoa(s) };
      }, url);
      for (let essai = 1; ; essai++) {
        const x = await lire().catch((e) => ({ statut: `échec : ${e.message}` }));
        const pdf = x.b64 ? Buffer.from(x.b64, 'base64') : null;
        const bon = Boolean(pdf && entier(pdf));
        if (bon) fs.writeFileSync(out, pdf);
        console.log(x.statut, path.basename(out), pdf && !bon ? 'INCOMPLET' : (x.modifie || 'absent'));
        if (bon || x.statut === 404 || essai === 3) break;
        await p.waitForTimeout(60000);
      }
    }
  } finally {
    await b.close();
  }
})().catch((e) => { console.error('ÉCHEC du téléchargement :', e.message); process.exit(1); });
