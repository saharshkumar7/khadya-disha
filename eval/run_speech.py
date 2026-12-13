"""Measure Chrome's recogniser on recorded speech, clean and with kitchen noise mixed in.

    python -X utf8 eval/run_speech.py <set> [workers] [clean,noise_10db,...]     set = a folder in eval/speech/ holding index.json and wav files
Finished clips are skipped, so an interrupted run can simply be started again.
Writes eval/speech/<set>_heard.jsonl: transcripts and scores, no audio.
"""
import asyncio
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from chrome_stt import Chrome  # noqa: E402

from app.speechtest import word_errors  # noqa: E402

QUICK = {"h07", "h08", "m10"}                       # yes/no answers use the shorter silence, as in the app
CONDITIONS = {"clean": None, "noise_10db": 10, "noise_5db": 5}


async def main():
    name, workers = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 3
    folder, out = ROOT / "eval" / "speech" / name, ROOT / "eval" / "speech" / f"{name}_heard.jsonl"
    index = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    done = {(r["file"], r["condition"]) for r in map(json.loads, out.read_text(encoding="utf-8").splitlines()) if not r["fault"]} if out.exists() else set()
    jobs = asyncio.Queue()
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else list(CONDITIONS)
    for c in only:
        for r in index:
            if (r["file"], c) not in done:
                jobs.put_nowait((r, c, 0))
    print(jobs.qsize(), "to do", flush=True)

    async def work():
        while not jobs.empty():
            async with Chrome(folder, ROOT / "static" / "kitchen_noise.wav") as chrome:
                for _ in range(25):                    # a fresh browser now and then keeps long runs stable
                    if jobs.empty():
                        return
                    r, c, tries = jobs.get_nowait()
                    try:
                        h = await chrome.hear(r["file"], r.get("lang", "hi-IN"), CONDITIONS[c], 1200 if r.get("prompt") in QUICK else 1700)
                    except Exception as e:
                        h = {"alternatives": [], "segments": 0, "error": f"driver: {type(e).__name__}", "ms": None}
                    # a service fault is not a recognition result: try again, then record it as a fault
                    if h["error"] not in (None, "no-speech") and tries < 2:
                        jobs.put_nowait((r, c, tries + 1))
                        await asyncio.sleep(2)
                        if h["error"].startswith("driver"):
                            break
                        continue
                    heard = h["alternatives"][0]["text"] if h["alternatives"] else ""
                    e, n = word_errors(r["text"], heard)
                    row = {**r, "condition": c, "heard": heard, "alternatives": [[a["text"] for a in h["alternatives"]]] if heard else [], "segments": h["segments"], "confidence": round(h["alternatives"][0]["confidence"], 3) if heard else 0, "edits": e, "words": n, "ms": h["ms"],
                           "fault": h["error"] if h["error"] not in (None, "no-speech") else None}
                    with out.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(row, ensure_ascii=False) + "\n")

    async def steady():
        for _ in range(5):                             # a browser that fails to start must not end the whole run
            try:
                return await work()
            except (OSError, RuntimeError) as e:
                print("browser restarted:", type(e).__name__, flush=True)

    await asyncio.gather(*(steady() for _ in range(workers)))
    print("finished", flush=True)


asyncio.run(main())
