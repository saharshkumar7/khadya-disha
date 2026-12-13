"""Scores the app and two baselines on the held-out set.   python -X utf8 eval/run_eval.py [--fresh] [--label first_run]

Baselines
  turnover-only : what a simple bot does. Finds a number with lakh/crore and applies the three-row
                  table from the 13 March 2026 order. Ignores the kind of business.
  stale-rules   : the same bot with the limits in force before April 2026 (Rs 12 lakh / Rs 20 crore),
                  standing in for a model that answers from old training data.
Both baselines get the simulated user's full answers, so the comparison favours them.
"""
import importlib
import json
import pathlib
import random
import re
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))
NONE = "kuch nahi"
JOURNEY, UTTER = (lambda m: (m.JOURNEY, m.UTTER))(importlib.import_module("heldout2" if "--fresh" in sys.argv else "heldout"))  # noqa: E402

from app.dialogue import Session  # noqa: E402
from app.speechtest import misses as score_utterance  # noqa: E402

DEFAULTS = {"special": NONE, "constitution": "akele", "address_same": "haan wahi hai", "water_ingredient": "nahi", "groundwater": "nahi", "residential": "nahi", "docs": "sab hai", "water": "haan", "premises": "haan",
            "business_name": "skip", "applicant_name": "skip", "address": "skip", "confirm_turnover": "haan", "confirm_heard": "haan", "activity": "banate hain"}


def noisy(text, rng):
    """Small recogniser-style damage: dropped or doubled letters in longer words, a lost short word, fillers."""
    out = []
    for w in text.split():
        if len(w) > 4 and w.isalpha() and rng.random() < 0.25:
            i = rng.randrange(1, len(w) - 1)
            w = w[:i] + w[i + 1:] if rng.random() < 0.5 and w[i] in "aeiou" else w[:i] + w[i] + w[i:]
        if len(w) <= 2 and w.isalpha() and rng.random() < 0.1:
            continue
        if rng.random() < 0.08:
            out.append(rng.choice(["umm", "matlab", "woh", "haan to"]) if w not in ("haan", "nahi") else "umm")
        out.append(w)
    return " ".join(out)


def journey(opening, answers, noise=None):
    s = Session()
    s.start()
    asked, lat = 0, []
    say = opening
    for _ in range(40):
        r = s.handle([{"text": noise(say) if noise else say}])
        lat.append(r["latency_ms"])
        q = r["question"]
        if q is None:
            break
        if s.announced not in (None, "open") and q in ("business_name", "docs", "constitution", "address_same", "water"):
            break                          # route settled: the rest is checklist
        asked += q != "confirm_turnover"
        # asked the same opening question again, a person repeats themselves; a garbled figure is also repeated
        say = answers.get(q) or (opening if q in ("activity", "product") and not s.facts.get("activities") else DEFAULTS.get(q, "pata nahi"))
    d = s.decision()
    return d.status, d.level, [o["id"] for o in d.open_points], asked, lat


def baseline(opening, answers, limits):
    text = " ".join([opening, *answers.values()]).lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(lakh|crore)", text)
    if not m:
        return None
    v = float(m[1]) * {"lakh": 1e5, "crore": 1e7}[m[2]]
    return "REGISTRATION" if v <= limits[0] else "STATE_LICENCE" if v <= limits[1] else "CENTRAL_LICENCE"


def main():
    label = sys.argv[sys.argv.index("--label") + 1] if "--label" in sys.argv else "current"
    fails = [(t, q, m) for t, q, w in UTTER if (m := score_utterance(t, q, w))]
    res = {"label": label, "at": time.strftime("%Y-%m-%d"), "utterances": {"total": len(UTTER), "correct": len(UTTER) - len(fails), "failed": [{"text": t, "question": q, "got": str(m)} for t, q, m in fails]}}

    jf, asked, lat, b1, b2, wrong_route = [], [], [], 0, 0, 0
    for i, o, a, st, lv, op in JOURNEY:
        got = journey(o, a)
        asked.append(got[3]); lat += got[4]
        if (got[0], got[1], got[2]) != (st, lv, op):
            jf.append({"id": i, "got": str(got[:3]), "expected": str((st, lv, op))})
            wrong_route += got[0] in ("DETERMINED", "CONFIRM_FIRST") and got[1] != lv
        b1 += baseline(o, a, (1.5e7, 5e8)) == lv and not op
        b2 += baseline(o, a, (1.2e6, 2e8)) == lv and not op
    n = len(JOURNEY)
    res["journeys"] = {"total": n, "correct": n - len(jf), "confidently_wrong": wrong_route, "failed": jf, "questions_before_route_median": statistics.median(asked), "baseline_turnover_only": b1, "baseline_stale_rules": b2}

    rng, ok, bad, runs = random.Random(7), 0, 0, 0
    for _ in range(5):
        for i, o, a, st, lv, op in JOURNEY:
            got = journey(o, a, noise=lambda t: noisy(t, rng))
            runs += 1
            ok += (got[0], got[1], got[2]) == (st, lv, op)
            bad += got[0] in ("DETERMINED", "CONFIRM_FIRST") and got[1] != lv
    res["noisy_journeys"] = {"total": runs, "correct": ok, "confidently_wrong": bad}
    lat.sort()
    res["server_latency_ms"] = {"median": round(statistics.median(lat), 2), "p95": round(lat[int(len(lat) * 0.95)], 2), "max": round(lat[-1], 2), "turns": len(lat)}
    (ROOT / "eval" / f"result_{label}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
