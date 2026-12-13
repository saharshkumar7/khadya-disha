"""Transcribe audio files with the same Chrome speech recogniser the app uses. No microphone is opened.

Starts a separate Chrome with an empty temporary profile, feeds each clip to
SpeechRecognition.start(track), and reads back the text. Chrome sends the audio to Google's speech
service, so use it only for recordings you are allowed to share. Needs: Chrome 135+, `websockets`.
"""
from __future__ import annotations

import asyncio
import contextlib
import functools
import http.server
import json
import os
import pathlib
import subprocess
import tempfile
import threading
import urllib.request

PAGE_JS = r"""
window.load = async (u) => { const c = window.ctx ||= new AudioContext(); return c.decodeAudioData(await (await fetch(u)).arrayBuffer()); };
window.rms = (b) => { const d = b.getChannelData(0); let s = 0; for (const v of d) s += v * v; return Math.sqrt(s / d.length); };
window.hear = async (url, lang, snr, wait) => {
  const clip = await load(url), c = ctx, out = c.createMediaStreamDestination();
  await c.resume();
  const src = c.createBufferSource(); src.buffer = clip;
  const level = c.createGain(); level.gain.value = Math.min(20, 0.08 / Math.max(1e-5, rms(clip)));      // same loudness for every clip
  src.connect(level).connect(out);
  let noise = null;
  if (snr !== null) {
    const nb = window.noiseBuf ||= await load("/noise.wav"), g = c.createGain();
    g.gain.value = 0.08 / rms(nb) / 10 ** (snr / 20);
    noise = c.createBufferSource(); noise.buffer = nb; noise.loop = true; noise.connect(g).connect(out); noise.start();
  }
  const quiet = c.createConstantSource(); quiet.offset.value = 0; quiet.connect(out); quiet.start();     // keeps the track alive
  const h = hearOnce({ lang, wait, track: out.stream.getAudioTracks()[0], onStart: () => src.start(c.currentTime + 0.3) });
  let late = false;
  const cap = setTimeout(() => { late = true; h.stop(); }, clip.duration * 1000 + 12000), dead = new Promise((r) => setTimeout(() => r({ alternatives: [], error: "timeout", ms: null, segments: 0 }), clip.duration * 1000 + 45000));
  const r = await Promise.race([h.done, dead]);
  clearTimeout(cap); try { src.stop(); } catch {} noise?.stop(); quiet.stop();
  return { ...r, late };
};
true
"""


def find_chrome():
    for p in (os.environ.get("CHROME", ""), r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe", "/usr/bin/google-chrome", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if p and pathlib.Path(p).exists():
            return p
    raise SystemExit("Google Chrome not found. Set CHROME to its path.")


class Chrome:
    """async with Chrome(folder, noise) as c: await c.hear('clip.wav', 'hi-IN')"""

    def __init__(self, folder, noise, headless=True):
        self.folder, self.noise, self.headless = pathlib.Path(folder), pathlib.Path(noise), headless

    async def __aenter__(self):
        import websockets
        folder, noise = self.folder, self.noise

        class H(http.server.SimpleHTTPRequestHandler):
            def do_GET(self):
                if self.path in ("/", "/noise.wav"):
                    body, kind = (b"<!doctype html><title>stt</title>", "text/html") if self.path == "/" else (noise.read_bytes(), "audio/wav")
                    self.send_response(200); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
                else:
                    super().do_GET()

            def log_message(self, *a):
                pass

        self.web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(folder)))
        threading.Thread(target=self.web.serve_forever, daemon=True).start()
        self.tmp = tempfile.TemporaryDirectory(prefix="khadya_chrome_", ignore_cleanup_errors=True)
        args = [find_chrome(), f"--user-data-dir={self.tmp.name}", "--remote-debugging-port=0", "--no-first-run", "--no-default-browser-check", "--autoplay-policy=no-user-gesture-required", "--mute-audio", "--window-size=500,300",
                *(["--headless=new"] if self.headless else []), f"http://localhost:{self.web.server_port}/"]
        self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        port_file = pathlib.Path(self.tmp.name) / "DevToolsActivePort"
        port = None
        for _ in range(150):
            with contextlib.suppress(OSError, IndexError):        # Chrome may still be writing the file
                port = port_file.read_text().split()[0]
                break
            await asyncio.sleep(0.2)
        if port is None:
            raise RuntimeError("Chrome did not start")
        for _ in range(50):
            tabs = [t for t in json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json")) if t["type"] == "page" and "localhost" in t["url"]]
            if tabs:
                break
            await asyncio.sleep(0.2)
        self.ws = await websockets.connect(tabs[0]["webSocketDebuggerUrl"], max_size=20_000_000)
        self.n = 0
        await self.js((pathlib.Path(__file__).resolve().parents[1] / "static" / "listen.js").read_text(encoding="utf-8").replace('"use strict";', "") + "; window.hearOnce = hearOnce;" + PAGE_JS)
        return self

    async def js(self, expr, timeout=120):
        self.n += 1
        await self.ws.send(json.dumps({"id": self.n, "method": "Runtime.evaluate", "params": {"expression": expr, "awaitPromise": True, "returnByValue": True, "userGesture": True}}))
        while True:
            m = json.loads(await asyncio.wait_for(self.ws.recv(), timeout))
            if m.get("id") == self.n:
                r = m["result"]
                if "exceptionDetails" in r:
                    raise RuntimeError(r["exceptionDetails"].get("exception", {}).get("description", "script error"))
                return r["result"].get("value")

    async def hear(self, file, lang="hi-IN", snr=None, wait=1700):
        return await self.js(f"hear({json.dumps('/' + file)}, {json.dumps(lang)}, {json.dumps(snr)}, {json.dumps(wait)})")

    async def __aexit__(self, *a):
        with contextlib.suppress(Exception):
            self.n += 1
            await self.ws.send(json.dumps({"id": self.n, "method": "Browser.close"}))
            await self.ws.close()
        with contextlib.suppress(Exception):
            self.proc.wait(10)
        if self.proc.poll() is None:
            self.proc.terminate()                      # only the Chrome started here
        self.web.shutdown()
        self.tmp.cleanup()


if __name__ == "__main__":
    import sys
    root = pathlib.Path(__file__).resolve().parents[1]

    async def demo():
        folder = root / "eval" / "speech" / "fleurs"
        index = json.loads((folder / "index.json").read_text(encoding="utf-8"))
        async with Chrome(folder, root / "static" / "kitchen_noise.wav", headless="--show" not in sys.argv) as c:
            print(await c.js("navigator.userAgent.match(/Chrome\\/[\\d.]+/)[0]"))
            for r in index[:2]:
                print("SAID ", r["text"]); print("HEARD", await c.hear(r["file"]))
    asyncio.run(demo())
