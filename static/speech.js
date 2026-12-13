"use strict";
const $ = (s) => document.querySelector(s);
function el(tag, props = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k in n ? (n[k] = v) : n.setAttribute(k, v);
  n.append(...kids.filter((k) => k != null));
  return n;
}
async function api(path, body) {
  if (window.LOCAL) return LOCAL.api(path, body, body ? "POST" : "GET");
  const r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  if (!r.ok) throw new Error(r.status);
  return r.json();
}
const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
const KIND = { business: "Describing the business", amount: "Money amounts", answer: "Yes/no answers", documents: "Documents", special: "Special situations", question: "Questions", safety: "Requests to refuse" };
const GROUP = { hi: "Hindi", mixed: "Hinglish", en: "English" };
let setup, queue = [], at = 0, rec = null, lastId = null, roomDb = null, round = null;

/* ---------- round ---------- */
function show() {
  const p = queue[at];
  $("#run").hidden = !p; $("#setup").hidden = !!p;
  if (!p) return finish();
  $("#progress").textContent = `${round.speaker}, ${setup.conditions[round.condition].toLowerCase()}. Sentence ${at + 1} of ${queue.length}.`;
  $("#prompt").textContent = p.text; $("#prompt").lang = p.group === "hi" ? "hi" : "en";
  $("#heard").replaceChildren(); $("#next").hidden = $("#misread").hidden = true; $("#mic").disabled = false;
}
function finish() { round = null; refresh(); nextSpeaker(); }
async function listen() {
  if (rec) return rec.stop();
  const p = queue[at];
  rec = hearOnce({ lang: p.group === "en" ? "en-IN" : "hi-IN", wait: p.kind === "answer" ? 1200 : 1700, onText: (s) => $("#heard").replaceChildren(el("p", { className: "sub" }, s)) });      // same as the app
  $("#mic").classList.add("on"); $("#mic span").textContent = "Listening"; $("#heard").replaceChildren();
  const h = await rec.done;
  rec = null; $("#mic").classList.remove("on"); $("#mic span").textContent = "Speak";
  if (h.error) {                                         // a service or permission problem is not a recognition result
    const why = { "not-allowed": "The microphone is blocked. Allow it in the address bar.", "audio-capture": "No microphone was found.", network: "Chrome's speech service can't be reached. Check the internet connection." }[h.error] || `Speech input stopped (${h.error}).`;
    return $("#heard").replaceChildren(el("p", { className: "verdict wrong" }, why), el("p", {}, "Nothing was recorded. Fix this and tap Speak again."));
  }
  if (h.aborted || queue[at] !== p) return;                           // the round was ended meanwhile
  $("#mic").disabled = true;
  try {
    const r = await api("/api/speech/attempt", { ...round, prompt: p.id, alternatives: h.alternatives, ms: h.ms, room_db: roomDb, browser: navigator.userAgentData?.brands?.map((b) => `${b.brand} ${b.version}`).join(", ") || navigator.userAgent.slice(-60) });
    lastId = r.id; verdict(r);
  } catch { $("#heard").replaceChildren(el("p", { className: "verdict wrong" }, "Couldn't save this attempt. Try again.")); $("#mic").disabled = false; }
}
function verdict(r) {
  const word = { correct: "Understood", asked_again: "Not understood. The app would ask again.", wrong: r.would_double_check ? "Wrong meaning, but the app would double-check it." : "Wrong meaning taken" }[r.outcome];
  $("#heard").replaceChildren(el("p", {}, `Heard: ${r.picked || "nothing"}`), el("p", { className: `verdict ${r.outcome}` }, word));
  $("#next").hidden = $("#misread").hidden = false; $("#next").focus(); refresh();
}

/* ---------- room level ---------- */
async function measure() {
  $("#roomout").textContent = "Measuring…";
  try {
    const s = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } });
    const ctx = new AudioContext(), an = ctx.createAnalyser(); an.fftSize = 2048;
    ctx.createMediaStreamSource(s).connect(an);
    const buf = new Float32Array(an.fftSize); let sum = 0, n = 0;
    const until = performance.now() + 3000;
    while (performance.now() < until) { await new Promise((r) => setTimeout(r, 50)); an.getFloatTimeDomainData(buf); for (const v of buf) { sum += v * v; n++; } }
    s.getTracks().forEach((t) => t.stop()); ctx.close();
    roomDb = Math.round(10 * Math.log10(sum / n + 1e-10));
    $("#roomout").textContent = `${roomDb} dB on this microphone. Closer to 0 is louder. Compare rounds on the same laptop only.`;
  } catch { $("#roomout").textContent = "Couldn't use the microphone."; }
}

/* ---------- report ---------- */
const pct = (s) => (s.attempts ? `${s.understood_pct}%` : "");
function table(r) {
  const rows = [], add = (title, data, names) => { rows.push(el("tr", { className: "group" }, el("td", { colSpan: 6 }, title))); for (const [k, s] of Object.entries(data)) rows.push(el("tr", {}, ...[names?.[k] || k, s.attempts, pct(s), `${s.range_95[0]} to ${s.range_95[1]}%`, s.asked_again, s.wrong].map((x) => el("td", {}, String(x))))); };
  add("Condition", r.by_condition, setup.conditions); add("Language", r.by_language, GROUP); add("What was said", r.by_kind, KIND); add("Speaker", r.by_speaker);
  return el("div", { className: "scroll" }, el("table", {}, el("tr", {}, ...["", "Sentences", "Understood", "95% range", "Asked again", "Wrong meaning"].map((x) => el("th", {}, x))), ...rows));
}
async function refresh() {
  const r = await api("/api/speech/report"), o = r.overall, out = $("#out");
  if (!o.attempts) return out.replaceChildren(el("p", { className: "sub" }, "No recordings yet. Scores appear here as people speak."));
  out.replaceChildren(
    el("p", { className: "big" }, `${o.understood_pct}% understood`),
    el("p", { className: "sub" }, `${o.understood} of ${o.attempts} sentences, ${r.speakers} speaker${r.speakers === 1 ? "" : "s"}. First attempts only.`),
    el("p", {}, `Wrong meaning taken: ${o.wrong}${o.wrong ? `, of which ${o.wrong_caught_by_double_check} would be double-checked for low confidence` : ""}. Word error rate ${o.word_error_pct}%.${o.median_ms ? ` Typical wait after speaking ${(o.median_ms / 1000).toFixed(1)} s.` : ""}`),
    ...r.warnings.map((w) => el("p", { className: "warn" }, w)), table(r),
    r.failures.length ? el("details", {}, el("summary", {}, `Sentences not understood (${r.failures.length})`), el("div", { className: "scroll" }, el("table", { className: "fails" }, el("tr", {}, el("th", {}, "Said"), el("th", {}, "Heard"), el("th", {}, "Who")), ...r.failures.map((f) => el("tr", {}, el("td", {}, f.said), el("td", {}, f.heard), el("td", {}, `${f.speaker}, ${setup.conditions[f.condition].toLowerCase()}`)))))) : null,
    el("p", { className: "sub" }, `${r.retries_not_counted} retries not counted, ${r.misread_discarded} misread. `, el("a", { href: "/api/speech/report", download: "speech-report.json" }, "Download the report")));
  return r;
}
async function nextSpeaker() {
  const r = await api("/api/speech/report"), used = Object.keys(r.by_speaker).map((s) => +s.slice(1)), top = Math.max(0, ...used), keep = $("#speaker").value;
  $("#speaker").replaceChildren(...Array.from({ length: top + 1 }, (_, i) => el("option", { value: `S${i + 1}` }, `S${i + 1}${used.includes(i + 1) ? "" : " (new)"}`)));
  $("#speaker").value = keep || `S${top + 1}`;
}

/* ---------- recorded results ---------- */
async function recorded() {
  const r = await api("/api/speech/recorded"), sets = r.sets || {};
  if (!Object.keys(sets).length) return;
  const row = (label, pctv, range, note) => {
    const track = el("div", { className: "track" }), fill = el("i"), whisk = el("u");
    fill.style.width = `${pctv}%`; whisk.style.left = `${range[0]}%`; whisk.style.width = `${range[1] - range[0]}%`;
    track.append(fill, whisk);
    return el("div", { className: "bar" }, el("span", {}, label), track, el("b", {}, `${Math.round(pctv)}%`), note ? el("small", {}, note) : null);
  };
  const flip = (w, g) => [100 - w, [Math.max(0, 100 - g[1]), 100 - g[0]]];
  $("#r-sets").replaceChildren(...Object.entries(sets).map(([k, s]) => el("div", { className: `set ${k}` }, el("h2", {}, s.title), el("p", {}, `${s.clips} recordings`),
    ...Object.values(s.conditions).map((c) => (k === "domain" ? row(c.title, c.understood_pct, c.range_95, `asked again ${c.asked_again}, wrong meaning ${c.wrong}`) : row(c.title, ...flip(c.word_error_fair, c.range_fair)))),
    el("p", { className: "unit" }, k === "domain" ? "Sentences understood fully" : "Words heard correctly"))));
  const f = sets.fleurs?.conditions.clean, d = sets.domain?.conditions.clean;
  $("#r-lead").textContent = [f && `On recordings of real Hindi speakers, Chrome got ${Math.round(100 - f.word_error_fair)} of 100 words right.`, d && `On our own business sentences in computer voices, the app understood ${d.understood} of ${d.n}.`].filter(Boolean).join(" ");
  $("#recorded").hidden = false;
}

/* ---------- start ---------- */
$("#condition").addEventListener("change", (e) => { $("#noisehelp").hidden = e.target.value !== "noise_file"; roomDb = null; $("#roomout").textContent = ""; });
$("#room").addEventListener("click", measure);
$("#begin").addEventListener("click", () => {
  if (!Rec) return ($("#setuperr").textContent = "This browser has no speech input. Open this page in Chrome or Edge.");
  round = { speaker: $("#speaker").value, home: $("#home").value, condition: $("#condition").value };
  queue = setup.prompts; at = 0; show(); $("#mic").focus();
});
$("#mic").addEventListener("click", listen);
$("#next").addEventListener("click", () => { at++; show(); if (queue[at]) $("#mic").focus(); });
$("#misread").addEventListener("click", async () => { await api("/api/speech/misread", { id: lastId }); refresh(); show(); $("#mic").focus(); });
$("#stop").addEventListener("click", () => { rec?.abort(); queue = []; show(); });
(async () => {
  if (window.LOCAL) { $(".cols").hidden = true; return recorded(); }      // live scoring needs the installed version
  setup = await api("/api/speech/setup");
  $("#home").replaceChildren(...setup.home_languages.map((h) => el("option", {}, h)));
  $("#condition").replaceChildren(...Object.entries(setup.conditions).map(([k, v]) => el("option", { value: k }, v)));
  await nextSpeaker(); refresh(); recorded();
})();
