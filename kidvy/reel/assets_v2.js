// Kidvy Pickup reel v2 (human-led): supers on white cards, compact app chip, hand-off pill. FR + EN.
// Run: node kidvy/reel/assets_v2.js -> kidvy/reel/out/assets/<lang>_v2_<key>.png  (panels + end card come from assets.js)
const { chromium } = require(process.env.PW || '/opt/node22/lib/node_modules/playwright');
const path = require('path'), fs = require('fs');
const OUT = path.join(__dirname, 'out', 'assets'); fs.mkdirSync(OUT, { recursive: true });
const LOGO = fs.readFileSync(path.join(__dirname, '..', 'ad30', 'brand', 'kidvy_logo_colour.svg')).toString('base64');

// Supers: <= 6 words, benefit-led (research brief 2026-12-05); app labels = live demo strings (ad30/screens.js).
const T = {
  fr: { c1: 'Fin de journée à l’école.', c2: 'Noms criés. Longue attente.', c3: 'Le parent signale son arrivée.',
        c4: 'La classe est avisée.', c5: 'Retrouvailles, sans la cohue.', c6: 'L’esprit tranquille.', c6b: 'Pour l’école et les parents.',
        cls: 'Maternelle – Les Hiboux', onway: 'En route', handed: 'Remis au parent' },
  en: { c1: 'End of the school day.', c2: 'Shouted names. Long waits.', c3: 'The parent checks in.',
        c4: 'The class is notified.', c5: 'Reunited, minus the crowd.', c6: 'Peace of mind.', c6b: 'For schools and parents.',
        cls: 'Maternelle – Les Hiboux', onway: 'On the way', handed: 'Handed over' },
};
const CSS = `*{margin:0;box-sizing:border-box}body{background:transparent;font-family:Inter,sans-serif;color:#1D1D1F}
.card{display:inline-block;max-width:900px;background:rgba(255,255,255,.95);border-radius:28px;padding:22px 36px;text-align:center}
.t{font-weight:800;font-size:72px;line-height:1.08;letter-spacing:-1px}.b{font-weight:600;font-size:48px;color:#4b5563;margin-top:10px}
.pill{display:inline-block;border-radius:999px;padding:6px 12px;font-weight:600;font-size:14px;white-space:nowrap}.blue{background:#DBEAFE;color:#1E40AF}`;
const sup = (txt, extra = '') => `<div class="card">${extra}<div class="t">${txt}</div></div>`;
const chip = t => `<div style="width:300px;background:#fff;border:1px solid #e5e7eb;border-left:6px solid #3B82F6;border-radius:14px;padding:14px 16px;display:flex;align-items:center;justify-content:space-between;gap:10px">
  <div style="font-weight:700;font-size:23px;color:#1f2937">Léa Roy</div><span class="pill blue" style="font-size:20px;padding:8px 14px">${t.onway}</span></div>`;
// hand-off pill: plain red bar, no glyph, no shadow (claims review: no push-notification look)
const pill = t => `<div style="display:inline-flex;align-items:stretch;background:#fff;border-radius:22px;overflow:hidden;border:2px solid #e5e7eb;white-space:nowrap">
  <div style="width:18px;background:#F9413B"></div><div style="font:700 64px Inter;color:#1f2937;padding:24px 44px">${t.handed}</div></div>`;

(async () => {
  const b = await chromium.launch();
  const shot = async (html, file, scale = 1) => {
    const p = await b.newPage({ viewport: { width: 1000, height: 900 }, deviceScaleFactor: scale });
    await p.setContent(`<style>${CSS}</style><body>${html}</body>`); await p.evaluate(() => document.fonts.ready);
    await (await p.$('body > *')).screenshot({ path: path.join(OUT, file), omitBackground: true }); await p.close();
  };
  for (const lang of ['fr', 'en']) {
    const t = T[lang];
    await shot(sup(t.c1, `<img src="data:image/svg+xml;base64,${LOGO}" style="height:96px;margin:4px 0 10px">`), `${lang}_v2_c1.png`);
    for (const k of ['c2', 'c3', 'c4', 'c5']) await shot(sup(t[k]), `${lang}_v2_${k}.png`);
    await shot(`<div class="card"><div class="t" style="font-size:88px">${t.c6}</div><div class="b">${t.c6b}</div></div>`, `${lang}_v2_c6.png`);
    await shot(chip(t), `${lang}_v2_chip.png`, 2.95);
    await shot(pill(t), `${lang}_v2_pill.png`);
  }
  await b.close(); console.log('ok');
})();
