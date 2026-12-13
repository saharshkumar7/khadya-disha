"""Cut synthetic-voice recordings of the 24 business sentences into clips, using their character timings.

    python -X utf8 tools/split_tts.py Vandana=result1.txt Tanvi=result2.txt
Each result file is the JSON a text-to-speech call returned (audio_url, original_characters).
"""
import json
import pathlib
import re
import sys
import urllib.request
import wave

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.speechtest import PROMPTS  # noqa: E402

OUT = ROOT / "eval" / "speech" / "domain"
OUT.mkdir(parents=True, exist_ok=True)
index = []
for arg in sys.argv[1:]:
    voice, path = arg.split("=", 1)
    raw = pathlib.Path(path).read_text(encoding="utf-8")
    d = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
    whole = OUT / f"_{voice}.wav"
    url = d["audio_url"]
    assert url.startswith("https://resource2.heygen.ai/"), url
    whole.write_bytes(urllib.request.urlopen(url, timeout=60).read())
    chars = d["original_characters"]
    text = "".join(c["text"] for c in chars)
    assert len(text) == len(chars)
    spans, at = [], 0
    for m in re.finditer(r"\s*\[pause\]\s*|$", text):
        if m.start() > at:
            spans.append((at, m.start()))
        at = m.end()
    assert len(spans) == len(PROMPTS), len(spans)
    with wave.open(str(whole)) as w:
        rate = w.getframerate()
        for p, (a, b) in zip(PROMPTS.values(), spans):
            # cut in the middle of the pause on each side
            prev_end = chars[spans[spans.index((a, b)) - 1][1] - 1]["end_time"] if a else 0
            nxt = spans.index((a, b)) + 1
            t0 = (prev_end + chars[a]["start_time"]) / 2
            t1 = (chars[b - 1]["end_time"] + (chars[spans[nxt][0]]["start_time"] if nxt < len(spans) else d["duration"])) / 2
            w.setpos(int(t0 * rate))
            data = w.readframes(int((t1 - t0) * rate))
            name = f"{voice}_{p['id']}.wav"
            with wave.open(str(OUT / name), "wb") as o:
                o.setparams(w.getparams())
                o.writeframes(data)
            index.append({"file": name, "voice": voice, "prompt": p["id"], "text": p["text"], "spoken": text[a:b], "seconds": round(t1 - t0, 2), "lang": "en-IN" if p["group"] == "en" else "hi-IN"})
    whole.unlink()
(OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(index), "clips;", min(index, key=lambda i: i["seconds"])["seconds"], "to", max(index, key=lambda i: i["seconds"])["seconds"], "seconds")
