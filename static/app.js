"use strict";
const $ = (s) => document.querySelector(s);
let lang = "hing", autoLang = true, sid = null, info = null, last = null, busy = false, playing = 0, prevTurnover = null, seenTurnover = null, tab = "docs";
const t = () => UI[lang];

function el(tag, props = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k in n ? (n[k] = v) : n.setAttribute(k, v);
  n.append(...kids.filter((k) => k != null));
  return n;
}
async function api(path, body, method = "POST") {
  if (window.LOCAL) return LOCAL.api(path, body, method);      // GitHub Pages build: no server
  const raw = body instanceof Blob;
  const r = await fetch(path, { method, headers: raw || !body ? {} : { "Content-Type": "application/json" }, body: raw ? body : body ? JSON.stringify(body) : undefined });
  if (!r.ok) throw Object.assign(new Error(r.status), { status: r.status });
  return r.json();
}

/* ---------- speech out ---------- */
let voices = [];
const synth = window.speechSynthesis;
if (synth) { const load = () => (voices = synth.getVoices()); load(); synth.addEventListener?.("voiceschanged", load); }
const voiceFor = () => (lang === "en" ? voices.find((v) => v.lang === "en-IN") || voices.find((v) => v.lang.startsWith("en")) : voices.find((v) => v.lang.replace("_", "-").startsWith("hi")));
function speakOut(parts, then) {
  if (!synth || !$("#speak").checked) return then?.();
  const v = voiceFor();
  if (!v) { if (lang !== "en") hint(t().novoice); return then?.(); }
  synth.cancel();
  const run = ++speakOut.run;
  const queue = parts.flatMap((p) => p.speech.split(/(?<=[।.?])\s+/)).filter((s) => s.trim());
  const next = () => {
    if (run !== speakOut.run) return;
    const s = queue.shift();
    if (!s) return then?.();
    const u = new SpeechSynthesisUtterance(s.replace(/₹\s?([\d,.]+)(\s*(?:लाख|करोड़|lakh|crore))?/g, (_, n, unit) => `${n.replace(/,/g, "")}${unit || ""} ${lang === "en" ? "rupees" : "रुपये"}`));
    u.voice = v; u.lang = v.lang; u.rate = 1;
    u.onend = next; u.onerror = next;
    synth.speak(u);
  };
  next();
}
speakOut.run = 0;
function hush() { speakOut.run++; synth?.cancel(); }

/* ---------- speech in ---------- */
const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
let rec = null;
const QUICK = new Set(["confirm_turnover", "doc_turnover", "confirm_heard", "confirm_docs", "street_vendor", "address_same", "water_ingredient", "groundwater", "residential", "water", "premises", "hotel_type", "export_type", "health_claim"]);
async function listen() {
  if (!Rec || busy || rec) return;
  hush();
  rec = hearOnce({ lang: lang === "en" ? "en-IN" : "hi-IN", wait: QUICK.has(last?.question) ? 1200 : 1700, onText: (s) => hint(s) });      // short answers need a shorter silence
  micState(true); hint(t().listening);
  const r = await rec.done;
  if (r.aborted) return;
  rec = null; micState(false);
  if (r.alternatives.length) return send(r.alternatives, "voice");
  if (r.error) { hint({ "not-allowed": t().denied, "service-not-allowed": t().denied, "audio-capture": t().denied, network: t().net }[r.error] || t().nospeech, true); $("#hands").checked = false; }
  else hint(t().nospeech, true);
}
function micState(on) { $("#mic").classList.toggle("on", on); $("#mic").setAttribute("aria-pressed", on); $("#miclabel").textContent = on ? t().stop : document.body.dataset.stage === "start" ? t().talkmic : t().speak; }
function hint(s, err) { const h = $("#hint"); h.textContent = s; h.classList.toggle("err", !!err); }

/* ---------- conversation ---------- */
function bubble(who, text, kind = "", sources = []) {
  const n = el("div", { className: `msg ${who} ${kind}` }, text);
  if (sources.length) n.append(cites(sources));
  $("#log").append(n);
  const log = $("#log"); log.scrollTop = log.scrollHeight;
  return n;
}
function cites(ids) {
  const one = (i) => el("button", { type: "button", className: "cite", title: info.sources.clauses[i].quote, onclick: () => showSource(i) }, shortCite(i));
  const box = el("div", { className: "cites" }, ...ids.slice(0, 2).map(one));
  if (ids.length > 2) { const rest = el("button", { type: "button", className: "cite", onclick: () => rest.replaceWith(...ids.slice(2).map(one)) }, `+${ids.length - 2} ${t().more}`); box.append(rest); }
  return box;
}
function shortCite(i) {
  const c = info.sources.clauses[i], d = info.sources.documents[c.doc];
  const name = { GAZ: "Gazette 2026", ORD: "Order 13.03.2026", FAQ: "FSSAI FAQ", KOB: "FoSCoS table", DREG: "FoSCoS documents", DLIC: "Document order 2021", REG: "Regulations 2011", WEB: "FoSCoS" }[c.doc] || d.title;
  return `${name}: ${c.locator}`;
}
function showSource(i) {
  const c = info.sources.clauses[i], d = info.sources.documents[c.doc];
  $("#s-title").textContent = d.title; $("#s-loc").textContent = `${c.locator}. ${d.kind}, ${d.date}`; $("#s-quote").textContent = c.quote;
  $("#s-link").textContent = t().source; $("#s-link").href = d.url; $("#s-close").textContent = t().close;
  $("#s-rows").replaceChildren(...(info.table_rows[i] || []).map((r) => el("tr", {}, ...r.map((x) => el("td", {}, x)))));
  $("#source").showModal();
}
function render(r, quiet) {
  last = r; sid = r.session;
  if (r.lang !== lang) { lang = r.lang; labels(); }
  r.parts.forEach((p) => bubble("app", p.text, p.kind, p.sources));
  $("#chips").replaceChildren(...r.chips.map((c) => el("button", { type: "button", onclick: () => { stopDemo(); send([{ text: c.say, confidence: 1 }], "tap", c.label); } }, c.label)));
  caseFile(r.view); steps(r.view, r.question);
  hint(Rec ? t().idle : t().nomic);
  if (!quiet && r.parts.length) speakOut(r.parts, () => { if ($("#hands").checked && !rec && !playing && !r.view.finished) listen(); });
}
async function guarded(fn) {
  if (window.LOCAL && !LOCAL.ok) {                        // the first visit loads Python into the browser
    hint(t().loading);
    try { await LOCAL.ready; } catch { hint(t().loadfail, true); return false; }
    do await pause(20); while (busy);
  }
  if (busy) return false;
  busy = true;
  try { await fn(); return true; } catch (e) { hint(e.status === 404 ? t().lost : e.status === 413 ? t().toobig : t().fail, true); return false; } finally { busy = false; }
}
const send = (alts, mode, shown) => {
  hush();
  stage("work");
  return guarded(async () => {
    const b = bubble("user", shown || alts[0].text);
    $("#chips").replaceChildren();
    const r = await api(`/api/session/${sid}/turn`, { alternatives: alts, mode });

    if (mode === "voice") b.textContent = r.heard;      // show the version that was actually used
    render(r);

  });
};
const upload = (file, name) => {
  hush(); stage("work");
  return guarded(async () => {
    bubble("user", `${t().doc}: ${name}`);
    const w = bubble("app", t().reading, "wait");
    try { render(await api(`/api/session/${sid}/document?name=${encodeURIComponent(name)}`, file)); } finally { w.remove(); }
  });
};
async function start() {
  stopDemo(); hush(); rec?.abort();
  if (sid) api(`/api/session/${sid}`, null, "DELETE").catch(() => {});
  $("#log").replaceChildren(); prevTurnover = seenTurnover = null; tab = "docs"; stage("start"); document.body.dataset.pane = "talk"; labels();
  await guarded(async () => render(await api("/api/session", { lang, auto_lang: autoLang }), true));
}

/* ---------- demo ---------- */
function stage(s) {
  if (document.body.dataset.stage === s) return;
  document.body.dataset.stage = s; scrollTo(0, 0); micState(!!rec);
}
function stopDemo() { playing = 0; $("#demo").value = ""; }
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
async function play(id) {
  const sc = info.scenarios.find((s) => s.id === id);
  while (busy) await pause(50);
  await start();
  const run = (playing = Date.now()); stage("work");
  $("#demo").value = id;
  for (const st of sc.steps) {
    await pause(window.DEMO_DELAY ?? 1500);
    while (synth?.speaking && playing === run) await pause(200);
    if (playing !== run) return;
    const ok = st.upload ? await upload(await (await (window.LOCAL ? LOCAL.sample(st.upload) : fetch(`/samples/${st.upload}`))).blob(), st.upload) : await send([{ text: st.say, confidence: 1 }], "text");
    if (!ok) break;
  }
  if (playing === run) stopDemo();
}

/* ---------- case file ---------- */
const L = (v) => v[lang];
const CR = 1e7, LEVELS = { REGISTRATION: 0, CENTRAL_REGISTRATION: 0, STATE_LICENCE: 1, CENTRAL_LICENCE: 2 };
function steps(v, q) {
  const d = v.decision, has = (n) => v.facts.some((f) => f.name === n), routed = d.status !== "INFO_NEEDED";
  const at = v.finished ? 5 : !has("activities") ? 0 : !routed && !has("turnover") && d.needed.some((x) => x.startsWith("turnover")) ? 1 : !routed ? 2 : ["business_name", "applicant_name", "address"].includes(q) || !q ? 4 : 3;
  $("#steps").replaceChildren(...t().steps.map((s, i) => el("li", { className: i < at ? "done" : i === at ? "now" : "", ...(i === at ? { "aria-current": "step" } : {}) }, s)));
}
/* Each jar covers a third of the shelf. Inside a third the position is logarithmic, so small and large businesses both show. */
function pos(x) {
  const [a, b, i] = x <= 1.5 * CR ? [1e5, 1.5 * CR, 0] : x <= 50 * CR ? [1.5 * CR, 50 * CR, 1] : [50 * CR, 1000 * CR, 2];
  return (i + 0.04 + 0.92 * Math.min(1, Math.max(0, Math.log(Math.max(x, 1) / a) / Math.log(b / a)))) * (100 / 3);
}
function shelf(v) {
  const T = t(), d = v.decision, tv = v.turnover, on = d.level ? LEVELS[d.level] : -1, names = [T.reg, T.state, T.central];
  const open = d.status === "UNRESOLVED", special = d.level && tv && !tv.unknown && band(tv.lo) !== on;
  const jars = names.map((n, i) => ({ full: i === on, lines: open ? ["?"] : [n], tag: T.tags[i] }));
  const marker = tv && !tv.unknown && !special ? { at: pos(tv.lo), span: Math.max(0, pos(tv.hi ?? 1000 * CR) - pos(tv.lo)), text: L(v.facts.find((f) => f.name === "turnover").value) } : null;
  const was = marker && prevTurnover && !prevTurnover.unknown ? pos(prevTurnover.mid ?? prevTurnover.lo) : null;
  const box = el("div", { className: "shelf" });
  box.innerHTML = shelfHtml(jars, marker, was);
  const note = special ? T.special : d.level && !tv ? T.norail : marker ? T.railnote + (was != null ? " " + T.prevfig : "") : "";
  if (note) box.append(el("p", { className: "shelfnote" }, note));
  return box;
}
const band = (x) => (x <= 1.5 * CR ? 0 : x <= 50 * CR ? 1 : 2);
function caseFile(v) {
  const box = $("#case"), d = v.decision, T = t(), top = $("#file-pane").scrollTop;
  const cur = JSON.stringify(v.turnover || null);
  if (cur !== JSON.stringify(seenTurnover)) { prevTurnover = seenTurnover; seenTurnover = v.turnover || null; }
  const st = v.readiness.state, tone = { ACTION_NEEDED: "bad", ESCALATE: "ask", CONFIRM_FIRST: "ask", READY_TO_FILE: "good", NO_FILING: "good" }[st] || "";
  const out = [el("div", { className: "result" }, el("h2", {}, v.level_label ? L(v.level_label).replace(/ \(.*\)$/, "") : T.none), d.fee != null ? el("p", { className: "fee" }, T.fee(d.fee.toLocaleString("en-IN"))) : null, d.also_head_office ? el("p", { className: "also" }, T.ho) : null),
    shelf(v), el("p", { className: `state ${tone}` }, d.status === "DEEMED" && st === "ACTION_NEEDED" ? T.deemedfix : T.states[st])];
  const rank = { missing: 0, unmet: 0, check: 1, ready: 2, info: 3 }, order = (a, b) => rank[a.readiness] - rank[b.readiness];
  const open = v.items.filter((i) => i.status === "unresolved"), off = v.items.filter((i) => i.status === "inapplicable");
  const live = v.items.filter((i) => i.status === "applicable" || i.status === "conditional").sort(order);
  const docs = live.filter((i) => i.group === "document"), reqs = live.filter((i) => i.group === "compliance"), fix = live.filter((i) => rank[i.readiness] === 0);
  const pad = el("div", { className: "pad" });
  if (fix.length) pad.append(el("div", { className: "card todo" }, el("h3", {}, T.todo), el("ul", {}, ...fix.map((i) => el("li", {}, el("span", {}, L(i.title)))))));
  if (open.length) pad.append(el("div", { className: "card" }, el("h3", {}, T.open), ...open.map((i) => item(i))));
  const tally = {}; docs.forEach((i) => i.sources.forEach((s) => (tally[s] = (tally[s] || 0) + 1)));
  const common = Object.keys(tally).filter((s) => tally[s] > docs.length / 2);      // cite the shared list once
  const panes = { docs: docs.length && [cites(common), ...docs.map((i) => item(i, true, common))], reqs: reqs.length && [...reqs.map((i) => item(i)), off.length ? el("details", {}, el("summary", {}, T.notyours(off.length)), ...off.map((i) => item(i))) : null], facts: v.facts.length && [facts(v)] };
  const names = { docs: `${T.docs} ${docs.filter((i) => i.readiness === "ready").length}/${docs.length}`, reqs: T.reqs, facts: T.facts }, have = Object.keys(panes).filter((k) => panes[k]);
  if (have.length) {
    const show = have.includes(tab) ? tab : have[0];
    if (have.length > 1) pad.append(el("div", { className: "tabs", role: "tablist" }, ...have.map((k) => el("button", { type: "button", role: "tab", id: `tab-${k}`, "aria-selected": k === show, onclick: () => { tab = k; caseFile(v); $(`#tab-${k}`).focus(); } }, names[k]))));
    pad.append(el("div", { className: "card", ...(have.length > 1 ? { role: "tabpanel", "aria-labelledby": `tab-${show}` } : {}) }, have.length > 1 ? null : el("h3", {}, names[show]), ...panes[show].filter(Boolean)));
  } else pad.append(el("div", { className: "card" }, el("h3", {}, T.emptyhead), el("ol", {}, ...T.steps5.map((s) => el("li", {}, s)))));
  out.push(pad);
  if (d.status !== "INFO_NEEDED") out.push(el("div", { className: "get" }, el("a", { className: "main", href: `/api/session/${sid}/pack`, target: "_blank" }, T.pack), el("a", { href: `/api/session/${sid}/pack.json` }, T.json), el("a", { href: `/api/session/${sid}/audit.json` }, T.audit), el("p", {}, T.packnote)));
  if (window.LOCAL) out.at(-1)?.querySelectorAll?.(".get a, a[href^=\"/api\"]").forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); const p = a.getAttribute("href"); LOCAL.open(p, p.endsWith(".json") ? p.split("/").pop() : ""); }));
  box.replaceChildren(...out.filter(Boolean));
  $("#file-pane").scrollTop = top;
}
function facts(v) {
  const T = t();
  return el("dl", {}, ...v.facts.map((f) => {
    const ev = f.evidence, from = ev && ev.quote ? `${{ document: T.doc, tap: T.tap }[ev.source] || T.you}: “${ev.quote}”` : "";
    return el("div", { className: "fact" }, el("dt", {}, L(f.title)), el("dd", {}, L(f.value), from ? el("small", {}, from) : null), el("button", { type: "button", "aria-label": `${T.change}: ${L(f.title)}`, onclick: () => { stopDemo(); document.body.dataset.pane = "talk"; labels(); guarded(async () => render(await api(`/api/session/${sid}/clear`, { name: f.name }))); } }, T.change));
  }));
}
function item(i, toggle, common = []) {
  const T = t(), extra = i.sources.filter((s) => !common.includes(s));
  const tag = i.status === "unresolved" ? ["unresolved", ""] : i.status === "inapplicable" ? ["off", ""] : { ready: ["ready", T.ready], missing: ["missing", T.missing], unmet: ["unmet", T.unmet], check: ["check", T.check], info: ["off", T.applies] }[i.readiness];
  const set = (s) => () => guarded(async () => render(await api(`/api/session/${sid}/doc-status`, { document: i.id, status: i.readiness === (s === "have" ? "ready" : "missing") ? "unset" : s })));
  const right = toggle ? el("div", { className: "toggle", role: "group", "aria-label": L(i.title) }, el("button", { type: "button", className: "have", "aria-pressed": i.readiness === "ready", onclick: set("have") }, T.have), el("button", { type: "button", className: "missing", "aria-pressed": i.readiness === "missing", onclick: set("missing") }, T.missing)) : el("span", { className: `tag ${tag[0]}` }, tag[1]);
  return el("div", { className: "item" }, el("p", { className: "name" }, L(i.title) + (i.status === "conditional" ? ` (${T.cond})` : "")), right, i.why.en.startsWith("On the official document list") ? null : el("p", { className: "why" }, L(i.why)), extra.length ? cites(extra) : null);
}

/* ---------- labels and events ---------- */
function labels() {
  const T = t();
  document.documentElement.lang = lang === "hi" ? "hi" : "en";
  document.querySelectorAll("[data-lang]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.lang === lang));
  $("#h-title").textContent = T.h1; $("#h-sub").textContent = T.h2; $("#st-title").textContent = T.stories;
  $("#restart").textContent = T.restart; $("#sendlabel").textContent = T.send; $("#demolabel").textContent = T.demolabel; $("#text").placeholder = T.type; $("#text").setAttribute("aria-label", T.type);
  $("#attachlabel span").textContent = T.attach; $("#speak + span").textContent = T.say; $("#hands + span").textContent = T.hands;
  $("#heroshelf").innerHTML = shelfHtml([T.reg, T.state, T.central].map((n, i) => ({ full: true, lines: [n, T.fees[i]], tag: T.tags[i] })));
  document.querySelectorAll(".panes button").forEach((b) => { b.textContent = T[b.dataset.pane]; b.setAttribute("aria-pressed", document.body.dataset.pane === b.dataset.pane); });
  micState(!!rec);
  const keep = $("#demo").value, split = (s) => L(s.title).split(/:\s*/);
  $("#demo").replaceChildren(el("option", { value: "" }, T.demolabel), ...info.scenarios.map((s) => el("option", { value: s.id }, split(s)[0])));
  $("#demo").value = keep;
  $("#storylist").replaceChildren(...info.scenarios.map((s) => el("button", { type: "button", className: "story", onclick: () => { autoLang = true; play(s.id); } }, el("b", {}, split(s)[0]), split(s)[1])));
}
document.querySelectorAll("[data-lang]").forEach((b) => b.addEventListener("click", () => {
  stopDemo(); lang = b.dataset.lang; autoLang = false; labels();
  if (sid) guarded(async () => render(await api(`/api/session/${sid}/language`, { lang, auto_lang: false })));
}));
document.querySelectorAll(".panes button").forEach((b) => b.addEventListener("click", () => { document.body.dataset.pane = b.dataset.pane; labels(); }));
$("#mic").addEventListener("click", () => { stopDemo(); rec ? rec.stop() : listen(); });
$("#typed").addEventListener("submit", (e) => { e.preventDefault(); const i = $("#text"), s = i.value.trim(); if (!s || busy) return; stopDemo(); i.value = ""; send([{ text: s, confidence: 1 }], "text"); });
$("#file").addEventListener("change", (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) { stopDemo(); upload(f, f.name); } });
$("#restart").addEventListener("click", () => { autoLang = true; start(); });
$("#home").addEventListener("click", () => { autoLang = true; start(); });
$("#demo").addEventListener("change", (e) => { if (e.target.value) { autoLang = true; play(e.target.value); } });
$("#speak").addEventListener("change", (e) => { if (!e.target.checked) hush(); });
$("#hands").addEventListener("change", (e) => { if (e.target.checked && !rec && !synth?.speaking) listen(); });
if (!Rec) { $("#mic").disabled = true; $("#hands").disabled = true; }
(async () => { info = await api("/api/info", null, "GET"); labels(); await start(); })();
