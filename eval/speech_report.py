"""Summarise the recorded-speech runs.   python -X utf8 eval/speech_report.py

Real people   : fleurs (Hindi sentences), hinglish (code-mixed software tutorials). Word errors only,
                because their sentences are not about food licences.
Synthetic     : domain (our 24 sentences in computer voices). Scored on whether the app understood.
Two word-error rates are given. "strict" compares exact words. "fair" treats 90 and नब्बे, or
"turnover" and टर्नओवर, as the same word, because Chrome may write either.
"""
import json
import pathlib
import random
import re
import sys
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.dialogue import Session  # noqa: E402
from app.speechtest import PROMPTS, outcome, wilson, word_errors  # noqa: E402

DIR = ROOT / "eval" / "speech"
NAMES = {"fleurs": "Real speakers, Hindi", "hinglish": "Real speakers, Hindi-English mixed", "domain": "Synthetic voices, our 24 sentences"}
COND = {"clean": "Clean", "noise_10db": "Kitchen noise (10 dB)", "noise_5db": "Loud kitchen noise (5 dB)"}


def strict(said, heard):
    clean = lambda s: re.sub(r"[^\w\sऀ-ॿ]|[।]", " ", unicodedata.normalize("NFC", s).lower()).split()
    a, b = clean(said), clean(heard)
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1], len(a)


def rate(rows, f):
    pairs = [f(r.get("spoken", r["text"]) if f is strict else r["text"], r["heard"]) for r in rows]      # compare script with script
    wer = lambda p: 100 * sum(e for e, _ in p) / max(1, sum(n for _, n in p))
    rng = random.Random(1)
    boot = sorted(wer(rng.choices(pairs, k=len(pairs))) for _ in range(2000))
    return round(wer(pairs), 1), [round(boot[50], 1), round(boot[1949], 1)]


def load(name):
    p = DIR / f"{name}_heard.jsonl"
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []
    return list({(r["file"], r["condition"]): r for r in rows}.values())


def understand(r):
    p, s = PROMPTS[r["prompt"]], Session()
    s.pending = {"q": p["question"]}
    parts = r["alternatives"]
    alts = [{"text": t, "confidence": r["confidence"]} for t in parts[0]] if len(parts) == 1 else [{"text": r["heard"], "confidence": r["confidence"]}] if parts else []
    picked, conf = s._best([(a["text"], a["confidence"]) for a in alts])[:2] if alts else ("", 0)
    o = outcome(picked, p["question"], p["want"])
    return {"outcome": o[0], "picked": picked, "got": str(o[1]), "checked": bool(alts) and 0 < conf < 0.5}


def main():
    out = {"recogniser": "Google Chrome speech recognition, hi-IN (en-IN for English)", "sets": {}}
    for name in NAMES:
        rows = load(name)
        if not rows:
            continue
        s = {"title": NAMES[name], "clips": len({r["file"] for r in rows}), "conditions": {}}
        for c in COND:
            part = [r for r in rows if r["condition"] == c]
            ok = [r for r in part if not r["fault"]]
            if not ok:
                continue
            fair, fr = rate(ok, word_errors)
            st, sr = rate(ok, strict)
            ms = sorted(r["ms"] for r in ok if r["ms"])
            d = {"title": COND[c], "n": len(ok), "service_faults": len(part) - len(ok), "nothing_heard": sum(not r["heard"] for r in ok), "word_error_fair": fair, "range_fair": fr, "word_error_strict": st, "range_strict": sr, "median_wait_ms": ms[len(ms) // 2] if ms else None}
            if name == "fleurs":
                d["by_gender"] = {g: rate([r for r in ok if r["gender"] == g], word_errors)[0] for g in ("female", "male")}
            if name == "domain":
                u = [{**r, **understand(r)} for r in ok]
                k = sum(x["outcome"] == "correct" for x in u)
                d.update(understood=k, understood_pct=round(100 * k / len(u), 1), range_95=wilson(k, len(u)), asked_again=sum(x["outcome"] == "asked_again" for x in u), wrong=sum(x["outcome"] == "wrong" for x in u),
                         failures=[{"voice": x["voice"], "said": x["text"], "heard": x["picked"] or "(nothing)", "outcome": x["outcome"], "got": x["got"]} for x in u if x["outcome"] != "correct"])
            s["conditions"][c] = d
        out["sets"][name] = s
    (DIR / "summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for s in out["sets"].values():
        print(f"\n{s['title']} ({s['clips']} clips)")
        for d in s["conditions"].values():
            print(f"  {d['title']:27} n={d['n']:<3} word errors fair {d['word_error_fair']}% {d['range_fair']}  strict {d['word_error_strict']}% {d['range_strict']}  nothing heard {d['nothing_heard']}  faults {d['service_faults']}  wait {d['median_wait_ms']} ms"
                  + (f"  {d['by_gender']}" if "by_gender" in d else "") + (f"\n{'':30}UNDERSTOOD {d['understood']}/{d['n']} {d['range_95']}  asked again {d['asked_again']}  wrong {d['wrong']}" if "understood" in d else ""))
            for f in d.get("failures", []):
                print("       ", f["voice"], "|", f["said"], "->", f["heard"], "|", f["outcome"], f["got"])


if __name__ == "__main__":
    main()
