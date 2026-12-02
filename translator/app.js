const $ = id => document.getElementById(id);
const src = $("src"), dst = $("dst"), input = $("input"), output = $("output"), status = $("status");
const store = { get: k => { try { return localStorage.getItem(k); } catch { return null; } },
                set: (k, v) => { try { localStorage.setItem(k, v); } catch {} } };

// Populate selects
const sorted = Object.entries(LANGS).sort((a, b) => a[1].localeCompare(b[1]));
src.add(new Option("Detect language", "auto"));
for (const [code, name] of sorted) { src.add(new Option(name, code)); dst.add(new Option(name, code)); }
src.value = store.get("src") || "auto";
const nav = navigator.language || "en";
dst.value = store.get("dst") || (LANGS[nav] ? nav : LANGS[nav.split("-")[0]] ? nav.split("-")[0] : "en");

const base = c => c.split("-")[0];

// Language detection: browser API if present, else let MyMemory autodetect
async function detect(text) {
  if ("LanguageDetector" in self) {
    try {
      const d = await LanguageDetector.create();
      const [top] = await d.detect(text);
      if (top && top.detectedLanguage !== "und") return top.detectedLanguage;
    } catch {}
  }
  return null;
}

// Engine 1: on-device browser Translator API (free, offline, private)
async function translateLocal(text, from, to) {
  if (!("Translator" in self)) throw new Error("no local");
  const opts = { sourceLanguage: base(from), targetLanguage: base(to) };
  if ((await Translator.availability(opts)) === "unavailable") throw new Error("pair unavailable");
  const t = await Translator.create({ ...opts, monitor(m) {
    m.addEventListener("downloadprogress", e => status.textContent = `Downloading model ${Math.round(e.loaded * 100)}%`);
  }});
  return t.translate(text);
}

// Split text into sentence-aligned chunks whose URL-encoded size stays under `max`
const encLen = s => encodeURIComponent(s).length;
function chunk(text, max) {
  const parts = text.match(/[^.!?。！？\n]+[.!?。！？]*\s*|\n+/g) || [text];
  const out = []; let cur = "";
  for (let p of parts) {
    if (cur && encLen(cur + p) > max) { out.push(cur); cur = ""; }
    while (encLen(p) > max) {                       // one huge sentence: hard split
      let n = p.length; while (encLen(p.slice(0, n)) > max) n = Math.floor(n * 0.8);
      out.push(p.slice(0, n)); p = p.slice(n);
    }
    cur += p;
  }
  if (cur) out.push(cur);
  return out;
}

// Translate chunks 4 at a time, keeping order and whitespace
async function translateChunks(text, max, fn) {
  const pieces = chunk(text, max), res = new Array(pieces.length);
  for (let i = 0; i < pieces.length; i += 4) {
    if (pieces.length > 4) status.textContent = `Translating… ${Math.round(i / pieces.length * 100)}%`;
    await Promise.all(pieces.slice(i, i + 4).map(async (p, k) => {
      const lead = p.match(/^\s*/)[0], trail = p.match(/\s*$/)[0];
      res[i + k] = p.trim() ? lead + (await fn(p.trim())).trim() + trail : p;
    }));
  }
  return res.join("");
}

// Engine 2: Google Translate public web endpoint (free, no key, no daily word cap)
let detected = null;
async function google(q, from, to) {
  const url = `https://translate.googleapis.com/translate_a/single?client=gtx&dt=t&sl=${from}&tl=${to}&q=${encodeURIComponent(q)}`;
  const r = await fetch(url);
  if (!r.ok) throw new Error(`Google ${r.status}`);
  const j = await r.json();
  if (j[2]) detected = j[2];
  return j[0].map(s => s[0]).join("");
}

// Engine 3: MyMemory (last resort; ~5,000 words/day anonymous)
async function mymemory(q, from, to) {
  const url = `https://api.mymemory.translated.net/get?q=${encodeURIComponent(q)}&langpair=${from === "auto" ? "autodetect" : from}|${to}`;
  const r = await fetch(url);
  if (!r.ok) throw new Error(`MyMemory ${r.status}`);
  const j = await r.json();
  if (j.responseStatus != 200) throw new Error(j.responseDetails || "Translation failed");
  return j.responseData.translatedText;
}

async function translateRemote(text, from, to) {
  try { return [await translateChunks(text, 4000, q => google(q, from, to)), "Google"]; }
  catch { return [await translateChunks(text, 450, q => mymemory(q, from, to)), "MyMemory"]; }
}

let busy = 0;
async function run() {
  const text = input.value;
  if (!text.trim()) { output.value = ""; status.textContent = ""; return; }
  const id = ++busy;
  status.textContent = "Translating…";
  let from = src.value;
  if (from === "auto") from = (await detect(text)) || "auto";
  const to = dst.value;
  if (from !== "auto" && base(from) === base(to)) { output.value = text; status.textContent = "Same language"; return; }
  try {
    let result, engine;
    detected = null;
    try { if (from === "auto") throw 0; result = await translateLocal(text, from, to); engine = "on-device"; }
    catch { [result, engine] = await translateRemote(text, from, to); }
    if (id !== busy) return;
    if (from === "auto" && detected) from = detected;
    output.value = result;
    const fromName = src.value === "auto" && from !== "auto" ? `Detected ${LANGS[from] || LANGS[base(from)] || from} · ` : "";
    status.textContent = fromName + engine;
  } catch (e) {
    if (id === busy) status.textContent = "Error: " + e.message;
  }
}

let timer;
const count = () => $("count").textContent = `${input.value.length.toLocaleString()} chars`;
input.addEventListener("input", () => {
  count();
  clearTimeout(timer);
  if (input.value.length <= 5000) timer = setTimeout(run, 700); // long text: press Translate
});
$("go").onclick = run;
src.onchange = () => { store.set("src", src.value); run(); };
dst.onchange = () => { store.set("dst", dst.value); run(); };
$("swap").onclick = () => {
  if (src.value === "auto") return;
  [src.value, dst.value] = [dst.value, src.value];
  [input.value, output.value] = [output.value, input.value];
  store.set("src", src.value); store.set("dst", dst.value);
  count();
  run();
};
$("clear").onclick = () => { input.value = output.value = status.textContent = ""; count(); input.focus(); };
$("copy").onclick = async () => { try { await navigator.clipboard.writeText(output.value); status.textContent = "Copied"; } catch {} };

function speak(text, lang) {
  if (!text || !("speechSynthesis" in self)) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  if (lang && lang !== "auto") u.lang = lang;
  speechSynthesis.speak(u);
}
$("speakIn").onclick = () => speak(input.value, src.value);
$("speakOut").onclick = () => speak(output.value, dst.value);

const SR = self.SpeechRecognition || self.webkitSpeechRecognition;
if (!SR) $("mic").hidden = true;
else $("mic").onclick = () => {
  const r = new SR();
  if (src.value !== "auto") r.lang = src.value;
  r.onresult = e => { input.value += (input.value ? " " : "") + e.results[0][0].transcript; input.dispatchEvent(new Event("input")); };
  r.onerror = e => status.textContent = "Mic: " + e.error;
  r.start(); status.textContent = "Listening…";
};
