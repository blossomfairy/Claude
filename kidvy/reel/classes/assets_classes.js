// Kidvy live online classes reel (kidvy.com home page): supers on white cards, subject pills, check rows, end card. FR + EN.
// Run: node kidvy/reel/classes/assets_classes.js -> kidvy/reel/classes/out/assets/<lang>_<key>.png
// Every line is copied from kidvy.com (EN /, FR /fr/accueil, read 2026-12-08); qc_copy.py checks them against the saved pages.
let pw; try { pw = require(process.env.PW || '/opt/node22/lib/node_modules/playwright'); } catch { pw = require('playwright'); }
const path = require('path'), fs = require('fs');
const OUT = path.join(__dirname, 'out', 'assets'); fs.mkdirSync(OUT, { recursive: true });
const LOGO = fs.readFileSync(path.join(__dirname, '..', '..', 'ad30', 'brand', 'kidvy_logo_colour.svg')).toString('base64');

const T = {
  en: { c1: 'Live online classes.', c2: 'Any subject, taught live.', music: 'Music', art: 'Art',
        c3: 'One-on-one or in small groups.', c4: 'Verified instructors', checks: ['Identity-checked', 'Background-screened', 'Demo lesson'],
        c5: 'Real-time classes,', c5b: 'not recorded videos.', c6: 'Book and pay in one place.', c6b: 'Around your schedule.',
        c7: 'For ages 5 to 17.', tag: 'Live online classes your kids will actually look forward to.', cta: 'Join the waitlist',
        url: 'kidvy.com', launch: 'Launching in Canada, Spring 2027' },
  fr: { c1: 'Des cours en ligne en direct.', c2: 'Toutes les matières, enseignées en direct.', music: 'Musique', art: 'Arts',
        c3: 'En privé ou en petit groupe.', c4: 'Instructeurs vérifiés', checks: ['Identité vérifiée', 'Antécédents vérifiés', 'Leçon de démonstration'],
        c5: 'Des cours en temps réel,', c5b: 'pas des vidéos préenregistrées.', c6: 'Réservez et payez au même endroit.', c6b: 'Selon votre horaire.',
        c7: 'Pour les 5 à 17 ans.', tag: 'Des cours en ligne en direct que vos enfants auront vraiment hâte de suivre.', cta: 'Rejoindre la liste d’attente',
        url: 'kidvy.com', launch: 'Lancement au Canada au printemps 2027' },
};
const CSS = `*{margin:0;box-sizing:border-box}body{background:transparent;font-family:Inter,sans-serif;color:#1D1D1F}
.card{display:inline-block;max-width:900px;background:rgba(255,255,255,.95);border-radius:28px;padding:22px 36px;text-align:center}
.t{font-weight:800;font-size:72px;line-height:1.08;letter-spacing:-1px;text-wrap:balance}.b{font-weight:600;font-size:48px;color:#4b5563;margin-top:10px}
.pill{display:inline-block;background:#F9413B;color:#fff;font-weight:700;font-size:56px;border-radius:999px;padding:12px 40px}
.row{display:flex;align-items:center;gap:22px;font-weight:600;font-size:52px;color:#363232;margin-top:18px;text-align:left}
.ck{width:58px;height:58px;border-radius:50%;background:#F9413B;flex:none;display:flex;align-items:center;justify-content:center}`;
const CK = '<div class="ck"><svg width="34" height="34" viewBox="0 0 24 24"><path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></svg></div>';
const card = (t, b = '', extra = '') => `<div class="card">${extra}<div class="t">${t}</div>${b ? `<div class="b">${b}</div>` : ''}</div>`;
const checks = (t, k) => `<div class="card" style="text-align:left;padding:26px 44px 30px"><div class="t" style="text-align:center">${t.c4}</div>
  ${t.checks.map((c, i) => `<div class="row" style="visibility:${i < k ? 'visible' : 'hidden'}">${CK}<span>${c}</span></div>`).join('')}</div>`;
// end cards per ratio: content kept inside each ratio's safe box by the padding; build_classes.py measures it
// 9x16 = Meta Reels box (y 269-1248); 1x1 and 16x9 = 5 % title-safe margins
const L = {
  '9x16': { w: 1080, h: 1920, pad: '269px 105px 672px', gap: 40, logo: 430, tag: 68, tagw: 870, cta: 50, url: 60, launch: 40 },
  '1x1': { w: 1080, h: 1080, pad: '54px 90px', gap: 28, logo: 330, tag: 58, tagw: 880, cta: 44, url: 50, launch: 34 },
  '16x9': { w: 1920, h: 1080, pad: '54px 96px', gap: 30, logo: 360, tag: 64, tagw: 1250, cta: 46, url: 54, launch: 36 },
};
const endcard = (t, l) => `<div id="c" style="width:${l.w}px;height:${l.h}px;background:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:${l.gap}px;padding:${l.pad};text-align:center">
  <img src="data:image/svg+xml;base64,${LOGO}" style="width:${l.logo}px">
  <div style="font:800 ${l.tag}px/1.1 Inter;color:#1D1D1F;letter-spacing:-1px;text-wrap:balance;max-width:${l.tagw}px">${t.tag}</div>
  <div style="background:#F9413B;color:#fff;font:700 ${l.cta}px Inter;border-radius:24px;padding:${Math.round(l.cta * .52)}px ${l.cta + 2}px;white-space:nowrap">${t.cta}</div>
  <div style="font:700 ${l.url}px Inter;color:#1f2937">${t.url}</div>
  <div style="font:600 ${l.launch}px Inter;color:#7E7E80">${t.launch}</div></div>`;

(async () => {
  const b = await pw.chromium.launch();
  const shot = async (html, file, full) => {  // full = an L entry (end card)
    const p = await b.newPage({ viewport: full ? { width: full.w, height: full.h } : { width: 1000, height: 1000 }, deviceScaleFactor: 1 });
    await p.setContent(`<style>${CSS}</style><body>${html}</body>`); await p.evaluate(() => document.fonts.ready);
    await (await p.$(full ? '#c' : 'body > *')).screenshot({ path: path.join(OUT, file), omitBackground: !full }); await p.close();
  };
  for (const lang of ['fr', 'en']) {
    const t = T[lang];
    await shot(card(t.c1, '', `<img src="data:image/svg+xml;base64,${LOGO}" style="height:96px;margin:4px 0 10px">`), `${lang}_c1.png`);
    for (const k of ['c2', 'c3', 'c7']) await shot(card(t[k]), `${lang}_${k}.png`);
    for (const k of ['c5', 'c6']) await shot(card(t[k], t[k + 'b']), `${lang}_${k}.png`);
    for (const k of [1, 2, 3]) await shot(checks(t, k), `${lang}_c4_${k}.png`);
    for (const k of ['music', 'art']) await shot(`<div class="pill">${t[k]}</div>`, `${lang}_pill_${k}.png`);
    for (const [r, l] of Object.entries(L)) await shot(endcard(t, l), `${lang}_endcard${r === '9x16' ? '' : '_' + r}.png`, l);
  }
  fs.writeFileSync(path.join(OUT, 'copy.json'), JSON.stringify(T, null, 1));
  await b.close(); console.log('ok', fs.readdirSync(OUT).length, 'files');
})();
