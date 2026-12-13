"use strict";
/* One spoken answer, start to finish. Chrome's own "single phrase" mode stops at the first pause and loses the
   rest, so this keeps listening and stops only after a real silence. The app, the speech test page and
   tools/chrome_stt.py all use this same file.

   hearOnce({lang, wait, track, onText}) -> {done: Promise<{alternatives, error, ms, segments}>, stop()}
     wait  : silence, in ms, that ends the answer
     track : optional audio track to listen to instead of the microphone */
function hearOnce({ lang, wait = 1700, track = null, onText = () => {}, onStart = () => {} }) {
  const R = window.SpeechRecognition || window.webkitSpeechRecognition, rec = new R();
  rec.lang = lang; rec.interimResults = true; rec.maxAlternatives = 5; rec.continuous = true;
  let finals = [], interim = "", error = null, aborted = false, last = 0, timer = null, ended = false;
  const quiet = (extra = 0) => { clearTimeout(timer); timer = setTimeout(() => rec.stop(), wait + extra); };
  const text = () => [...finals.map((f) => f[0].text), interim].filter(Boolean).join(" ");
  const done = new Promise((resolve) => {
    rec.onstart = onStart;
    rec.onspeechstart = () => { if (last) quiet(2000); };      // talking again, or just noise: wait a little longer, never forever
    rec.onspeechend = () => { if (last) quiet(); };
    rec.onresult = (e) => {
      finals = []; interim = "";
      for (const r of e.results) {
        const alts = [...r].map((a) => ({ text: a.transcript.trim(), confidence: Math.min(1, Math.max(0, a.confidence || 0)) })).filter((a) => a.text);
        if (!alts.length) continue;
        if (!r.isFinal) { interim += (interim ? " " : "") + alts[0].text; continue; }
        const prev = finals[finals.length - 1];
        if (prev && alts[0].text.startsWith(prev[0].text)) finals.pop();      // Android repeats the earlier text in each result
        finals.push(alts);
      }
      last = performance.now(); onText(text());
      quiet(interim ? 2800 : 0);         // an unfinished phrase means Chrome is still working or the person is still talking
    };
    rec.onerror = (e) => { if (!["no-speech", "no-match", "aborted"].includes(e.error)) error = e.error; };
    rec.onend = () => {
      if (ended) return;
      ended = true; clearTimeout(timer);
      if (interim) finals.push([{ text: interim, confidence: 0.4 }]);        // never confirmed by Chrome: the app will double-check it
      resolve({ alternatives: aborted ? [] : merge(finals), error, aborted, ms: last ? Math.round(performance.now() - last) : null, segments: finals.length });
    };
  });
  try { track ? rec.start(track) : rec.start(); } catch (e) { error = String(e); rec.onend(); }
  return { done, stop: () => rec.stop(), abort: () => { aborted = true; rec.abort(); } };
}
/* Join the pieces. The other readings of each piece become alternatives of the whole answer. */
function merge(finals) {
  if (!finals.length) return [];
  const best = finals.map((f) => f[0]), say = (parts) => ({ text: parts.map((p) => p.text).join(" "), confidence: parts.some((p) => !p.confidence) ? 0 : Math.min(...parts.map((p) => p.confidence)) });
  const out = [say(best)];
  for (let n = 1; n < 5; n++) finals.forEach((f, i) => { if (f[n] && out.length < 5) out.push(say(best.map((b, k) => (k === i ? f[n] : b)))); });
  return out;
}
