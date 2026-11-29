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

// Engine 2: MyMemory free API (max ~500 bytes per request → chunk by sentence)
function chunk(text, max = 450) {
  const parts = text.match(/[^.!?。！？\n]+[.!?。！？]*\s*|\n+/g) || [text];
  const out = []; let cur = "";
  for (const p of parts) {
    if (new Blob([cur + p]).size > max && cur) { out.push(cur); cur = ""; }
    if (new Blob([p]).size > max) { for (let i = 0; i < p.length; i += 150) out.push(p.slice(i, i + 150)); }
    else cur += p;
  }
  if (cur) out.push(cur);
  return out;
}

async function translateRemote(text, from, to) {
  const pieces = chunk(text);
  const res = [];
  for (const piece of pieces) {
    if (!piece.trim()) { res.push(piece); continue; }
    const url = `https://api.mymemory.translated.net/get?q=${encodeURIComponent(piece)}&langpair=${from === "auto" ? "autodetect" : from}|${to}`;
    const r = await fetch(url);
    if (!r.ok) throw new Error(`Service error ${r.status}`);
    const j = await r.json();
    if (j.responseStatus != 200) throw new Error(j.responseDetails || "Translation failed");
    const lead = piece.match(/^\s*/)[0], trail = piece.match(/\s*$/)[0];
    res.push(lead + j.responseData.translatedText.trim() + trail);
  }
  return res.join("");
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
    try { if (from === "auto") throw 0; result = await translateLocal(text, from, to); engine = "on-device"; }
    catch { result = await translateRemote(text, from, to); engine = "MyMemory"; }
    if (id !== busy) return;
    output.value = result;
    const fromName = src.value === "auto" && from !== "auto" ? `Detected ${LANGS[from] || LANGS[base(from)] || from} · ` : "";
    status.textContent = fromName + engine;
  } catch (e) {
    if (id === busy) status.textContent = "Error: " + e.message;
  }
}

let timer;
input.addEventListener("input", () => {
  $("count").textContent = `${input.value.length} / 5000`;
  clearTimeout(timer); timer = setTimeout(run, 700);
});
$("go").onclick = run;
src.onchange = () => { store.set("src", src.value); run(); };
dst.onchange = () => { store.set("dst", dst.value); run(); };
$("swap").onclick = () => {
  if (src.value === "auto") return;
  [src.value, dst.value] = [dst.value, src.value];
  [input.value, output.value] = [output.value, input.value];
  store.set("src", src.value); store.set("dst", dst.value);
  $("count").textContent = `${input.value.length} / 5000`;
  run();
};
$("clear").onclick = () => { input.value = output.value = status.textContent = ""; $("count").textContent = "0 / 5000"; input.focus(); };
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
