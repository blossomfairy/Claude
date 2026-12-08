// Kidvy Pickup reel 9:16: renders every graphic as an RGBA PNG (FR + EN) for build.py.
// Run: node kidvy/reel/assets.js  -> kidvy/reel/out/assets/<lang>_<key>.png
// App labels = the same strings as kidvy/ad30/screens.js (live demo labels). App bar dropped (no school/city name on screen).
const { chromium } = require(process.env.PW || '/opt/node22/lib/node_modules/playwright');
const path = require('path'), fs = require('fs');
const OUT = path.join(__dirname, 'out', 'assets'); fs.mkdirSync(OUT, { recursive: true });
const LOGO = fs.readFileSync(path.join(__dirname, '..', 'ad30', 'brand', 'kidvy_logo_colour.svg')).toString('base64');
const NB = ' ', NNB = ' ';

const T = {
  fr: { mine: 'Mes enfants', here: 'Je suis là', notified: 'L’école est avisée. Merci de patienter.', cls: 'Maternelle – Les Hiboux',
        waiting: 'En attente', onway: 'En route', handed: 'Remis au parent', handedPill: 'Remis', recent: 'Remis récemment',
        c1: ['Fin de journée', 'à l’école.'], c2: ['Appeler.', 'Répéter.', 'Attendre.'],
        c3: 'Le parent signale son arrivée.', c4: 'La classe prépare l’enfant.', c5: 'L’enfant est remis au parent.',
        c6: 'L’esprit tranquille.', c6b: 'Pour l’école et les parents.',
        tag: 'Le ramassage, plus simple et plus calme.', cta: 'Demandez une démo', url: 'kidvy.com/pickup' },
  en: { mine: 'My children', here: 'I’m here', notified: 'The school has been notified. Please wait.', cls: 'Maternelle – Les Hiboux',
        waiting: 'Waiting', onway: 'On the way', handed: 'Handed over', handedPill: 'Handed over', recent: 'Recently handed over',
        c1: ['End of the', 'school day.'], c2: ['Calling.', 'Repeating.', 'Waiting.'],
        c3: 'The parent checks in.', c4: 'The class gets the child ready.', c5: 'The child is handed over.',
        c6: 'Peace of mind.', c6b: 'For schools and parents.',
        tag: 'Pickup, simpler and calmer.', cta: 'Request a demo', url: 'kidvy.com/pickup' },
};

const APP = `*{box-sizing:border-box;margin:0}body{font-family:Inter,sans-serif;color:#1f2937;background:transparent}
.panel{width:320px;background:#F3F7FA;border-radius:22px;padding:14px;border:1px solid #e5e7eb}
.h{font-weight:700;font-size:18px;margin:2px 2px 10px}.card{background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:16px;margin-bottom:10px}
.btn{background:#F9413B;color:#fff;font-weight:700;font-size:19px;border-radius:10px;text-align:center;padding:16px;white-space:nowrap}
.name{font-weight:700;font-size:17px}.sub{color:#6b7280;font-size:14px;margin:2px 0 12px}
.pill{display:inline-block;border-radius:999px;padding:6px 12px;font-weight:600;font-size:14px;white-space:nowrap}
.amber{background:#FEF3C7;color:#92400E}.blue{background:#DBEAFE;color:#1E40AF}.green{background:#DCFCE7;color:#166534}
.row{display:flex;align-items:center;justify-content:space-between;gap:10px}.bl{border-left:5px solid}.bA{border-left-color:#F59E0B}.bB{border-left-color:#3B82F6}.bG{border-left-color:#22C55E}
.note{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:12px 14px;font-weight:600}`;
const child = (t, right, b) => `<div class="card bl ${b}"><div class="row"><div><div class="name">Léa Roy</div><div class="sub" style="margin:2px 0 0">${t.cls}</div></div>${right}</div></div>`;
const panels = {
  p_here: t => `<div class="h">${t.mine}</div><div class="card"><div class="name">Léa Roy</div><div class="sub">${t.cls}</div><div class="btn">${t.here}</div></div>`,
  p_notified: t => `<div class="h">${t.mine}</div><div class="card"><div class="name">Léa Roy</div><div class="sub">${t.cls}</div><div class="note">${t.notified}</div></div>`,
  p_waiting: t => `<div class="h">${t.cls}</div>${child(t, `<div class="btn" style="font-size:15px;padding:11px 14px">${t.onway}</div>`, 'bA')}<div><span class="pill amber">${t.waiting}</span></div>`,
  p_onway: t => `<div class="h">${t.cls}</div>${child(t, `<span class="pill blue">${t.onway}</span>`, 'bB')}<div style="height:34px"></div>`,
  p_handed: t => `${child(t, `<div class="btn" style="font-size:14px;padding:11px 12px">${t.handed}</div>`, 'bB')}<div class="h" style="font-size:15px;color:#6b7280">${t.recent}</div>${child(t, `<span class="pill green">${t.handedPill}</span>`, 'bG')}`,
};
// supers: >= 72 px font at 1080 wide (house rule), dark on white, centred, max width 870 (Meta 9:16 box x 65-1015)
const TXT = `*{margin:0}body{background:transparent;font-family:Inter,sans-serif;color:#1D1D1F}
.s{width:870px;text-align:center;font-weight:800;letter-spacing:-1px;line-height:1.08}`;
const supers = {
  c3: t => `<div class="s" style="font-size:80px">${t.c3}</div>`,
  c4: t => `<div class="s" style="font-size:80px">${t.c4}</div>`,
  c5: t => `<div class="s" style="font-size:80px">${t.c5}</div>`,
  c6: t => `<div class="s" style="font-size:112px">${t.c6}</div>`,
  c6b: t => `<div class="s" style="font-size:64px;font-weight:600;color:#4b5563;letter-spacing:0">${t.c6b}</div>`,
};
const word = (w, fs) => `<div class="s" style="font-size:${fs}px">${w}</div>`;
const endcard = t => `<div id="c" style="width:1080px;height:1920px;background:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:56px;padding:269px 105px 672px;text-align:center">
  <img src="data:image/svg+xml;base64,${LOGO}" style="width:560px">
  <div style="font:800 80px/1.1 Inter;color:#1D1D1F;letter-spacing:-1px">${t.tag}</div>
  <div style="background:#F9413B;color:#fff;font:700 72px Inter;border-radius:28px;padding:34px 64px;white-space:nowrap">${t.cta}</div>
  <div style="font:600 64px Inter;color:#1f2937">${t.url}</div></div>`;

(async () => {
  const b = await chromium.launch();
  const shot = async (html, css, file, scale, full) => {
    const p = await b.newPage({ viewport: full ? { width: 1080, height: 1920 } : { width: 1000, height: 1000 }, deviceScaleFactor: scale });
    await p.setContent(`<style>${css}</style><body>${html}</body>`); await p.evaluate(() => document.fonts.ready);
    const el = await p.$(full ? '#c' : 'body > *'); await el.screenshot({ path: path.join(OUT, file), omitBackground: !full }); await p.close();
  };
  for (const lang of ['fr', 'en']) {
    const t = T[lang];
    for (const [k, f] of Object.entries(panels)) await shot(`<div class="panel">${f(t)}</div>`, APP, `${lang}_${k}.png`, 2.95);
    for (const [k, f] of Object.entries(supers)) await shot(f(t), TXT, `${lang}_${k}.png`, 1);
    for (const [i, w] of t.c1.entries()) await shot(word(w, 112), TXT, `${lang}_c1_${i}.png`, 1);
    for (const [i, w] of t.c2.entries()) await shot(word(w, 128), TXT, `${lang}_c2_${i}.png`, 1);
    await shot(endcard(t), '*{margin:0;box-sizing:border-box}', `${lang}_endcard.png`, 1, true);
  }
  await b.close(); console.log('ok', fs.readdirSync(OUT).length, 'files');
})();
