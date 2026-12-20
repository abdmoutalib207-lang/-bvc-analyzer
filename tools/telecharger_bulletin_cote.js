// Télécharge un bulletin de la cote de la Bourse de Casablanca avec Playwright
// (le site se lit avec un navigateur, jamais avec `curl -k`).
// Usage : node tools/telecharger_bulletin_cote.js <url> <fichier.pdf>
// puis : python3 -I pipeline/bulletin_cote.py <fichier.pdf>
const { chromium } = require('playwright');
(async () => {
  const [url, out] = process.argv.slice(2);
  const b = await chromium.launch();
  const ctx = await b.newContext({ ignoreHTTPSErrors: false });
  const r = await ctx.request.get(url, { timeout: 60000 });
  console.log(r.status(), r.headers()['content-type']);
  if (r.ok()) require('fs').writeFileSync(out, await r.body());
  await b.close();
})();
