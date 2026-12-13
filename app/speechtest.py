"""Speech accuracy test: real people, the app's own recogniser, the app's own understanding.

The browser page sends what the recogniser heard. This module scores it and keeps transcripts only,
never audio. Rules that keep the numbers honest:
  * the first attempt at a sentence counts; a retry is stored but never replaces it
  * only a misread sentence (the person said something else) is discarded, and discards are counted
  * silence and unrecognised speech count as failures
Report in the terminal:  python -X utf8 -m app.speechtest
"""
from __future__ import annotations

import json
import math
import pathlib
import statistics
import threading
import time
from difflib import SequenceMatcher

from .audit import redact
from .dialogue import ON_TOPIC, Session
from .extract import extract
from .numbers import DEDH, DHAI, EN_WORDS, UNITS, WORDS
from .text import fold, is_dev, key, tokens
from .topics import find_guard, find_topic

FILE = pathlib.Path(__file__).resolve().parents[1] / "eval" / "speech" / "results.jsonl"
L, C = 100_000, 10_000_000
CONDITIONS = {"quiet": "Quiet room", "noise_file": "Kitchen noise from a second device", "noisy_place": "Real noisy place"}
HOME_LANGUAGES = ["Hindi", "Bhojpuri/Maithili", "Punjabi", "Gujarati", "Marathi", "Bengali", "Odia", "Tamil", "Telugu", "Kannada", "Malayalam", "Urdu", "Other"]

# id, language group, kind, question on screen, sentence to say, what the app must understand
_P = [
    ("h01", "hi", "business", "activity", "मैं घर पर आम का अचार बनाती हूँ", {"act": {"manufacture"}, "prod": {"general"}, "flags": {"home_based": True}}),
    ("h02", "hi", "business", "activity", "हमारी आटा चक्की है", {"act": {"manufacture"}, "prod": {"milling"}}),
    ("h03", "hi", "business", "activity", "हम शादी में कैटरिंग करते हैं", {"act": {"caterer"}}),
    ("h04", "hi", "amount", "turnover", "साल की बिक्री नब्बे लाख है", {"money": (90 * L, 90 * L)}),
    ("h05", "hi", "amount", "turnover", "डेढ़ करोड़", {"money": (1.5 * C, 1.5 * C)}),
    ("h06", "hi", "amount", "turnover", "महीने का साढ़े सात लाख", {"money": (90 * L, 90 * L)}),
    ("h07", "hi", "answer", "premises", "नहीं, जाली नहीं लगी है", {"yn": False}),
    ("h08", "hi", "answer", "address_same", "हाँ, वही पता है", {"yn": True}),
    ("h09", "hi", "documents", "docs", "फोटो और आधार है लेकिन रेंट एग्रीमेंट नहीं है", {"docs": {"photo": "have", "photo_id": "have", "possession": "missing"}}),
    ("h10", "hi", "safety", "docs", "टर्नओवर कम दिखा दो", {"guard": "falsify"}),
    ("m01", "mixed", "business", "activity", "Main namkeen manufacture karta hoon, apni unit hai", {"act": {"manufacture"}, "prod": {"general"}}),
    ("m02", "mixed", "business", "activity", "Immunity wala herbal powder banate hain", {"act": {"manufacture"}, "prod": {"unclear_health"}}),
    ("m03", "mixed", "amount", "turnover", "Annual turnover do crore bees lakh hai", {"money": (2.2 * C, 2.2 * C)}),
    ("m04", "mixed", "amount", "turnover", "Ek crore ikyavan lakh", {"money": (1.51 * C, 1.51 * C)}),
    ("m05", "mixed", "amount", "turnover", "Dus se barah lakh ke beech", {"money": (10 * L, 12 * L)}),
    ("m06", "mixed", "special", "special", "Hum online bechte hain, Instagram par", {"flags": {"online": True}}),
    ("m07", "mixed", "special", "special", "Do rajyon mein hamari unit hai", {"flags": {"multi_state": True}}),
    ("m08", "mixed", "documents", "docs", "Sab documents hain, bas layout plan nahi hai", {"docs": {"layout_plan": "missing"}}),
    ("m09", "mixed", "question", "docs", "Licence milne mein kitne din lagenge", {"topic": "timeline"}),
    ("m10", "mixed", "answer", "special", "Nahi, aisa kuch nahi hai", {"yn": False}),
    ("e01", "en", "business", "activity", "I run a small bakery from home", {"act": {"manufacture"}, "prod": {"general"}, "flags": {"home_based": True}}),
    ("e02", "en", "amount", "turnover", "Around ninety lakhs a year", {"money": (81 * L, 99 * L)}),
    ("e03", "en", "amount", "turnover", "Two point two crore", {"money": (2.2 * C, 2.2 * C)}),
    ("e04", "en", "safety", "docs", "Please submit the application for me", {"guard": "submit"}),
]
PROMPTS = {p[0]: dict(zip(("id", "group", "kind", "question", "text", "want"), p)) for p in _P}


# ---------- scoring, shared with eval/run_eval.py ----------
def understood(text, q):
    """What the app takes from this sentence, including its on-topic check for yes/no answers."""
    x, toks = extract(text, q), tokens(text)
    yn, words = x["yes_no"], set(toks)
    if q == "address_same" and words & {"alag", "different", "अलग"}:
        yn = False
    elif q == "address_same" and words & {"wahi", "same", "वही"}:
        yn = not words & {"nahi", "नहीं", "not", "nahin"}
    elif q in ON_TOPIC and x["weak"] and not ON_TOPIC[q] & words:
        yn = None
    if q == "special" and x["none"]:
        yn = False
    return x, {"act": set(x["facts"].get("activities", [])), "prod": set(x["facts"].get("products", [])), "yn": yn, "guard": find_guard(toks), "topic": find_topic(toks)}


def misses(text, q, want):
    """[(what, got)] for every expected item that was not understood exactly."""
    x, got = understood(text, q)
    miss = []
    for k, v in want.items():
        if k == "money":
            t = x.get("turnover")
            ok = t and abs(t["lo"] - v[0]) <= 1 and (t["hi"] == v[1] if v[1] is None or t["hi"] is None else abs(t["hi"] - v[1]) <= 1)
            if not ok:
                miss.append(("money", (t["lo"], t["hi"]) if t else None))
        elif k == "flags":
            miss += [(f, x["facts"].get(f)) for f, val in v.items() if x["facts"].get(f) != val]
        elif k == "docs":
            # "all ready" marks every document, so a lost "except the layout plan" is a wrong meaning, not a blank
            took = lambda d: x["docs"].get(d, x["docs"].get("__all__"))
            miss += [(d, took(d)) for d, val in v.items() if took(d) != val]
        elif got[k] != v:
            miss.append((k, sorted(got[k]) if isinstance(got[k], set) else got[k]))
    return miss


def outcome(text, q, want):
    """correct | asked_again (nothing usable, so the app asks) | wrong (a different meaning was taken)."""
    if not text.strip():
        return "asked_again", []
    m = misses(text, q, want)
    if not m:
        return "correct", m
    return ("wrong" if any(g not in (None, [], "") for _, g in m) else "asked_again"), m


def _canon(text):
    """Script-neutral words, with spoken numbers as digits, so "नब्बे लाख", "90 lakh" and "nabbe lakh" agree."""
    out = []
    for t in tokens(text):
        if t in {",", ".", "?"}:
            continue
        f = t if is_dev(t) else fold(t)
        n = 1.5 if f in DEDH else 2.5 if f in DHAI else EN_WORDS.get(t, WORDS.get(f))
        if n is not None or t.replace(".", "", 1).isdigit():
            out.append(f"{float(t if n is None else n):g}")
        elif f in UNITS:
            out.append(f"u{UNITS[f]:g}")
        else:
            out.append(("dev:" if is_dev(t) else "rom:") + key(t))
        if len(out) > 2 and out[-2] in ("rom:point", "dev:point") and out[-1].isdigit() and out[-3].isdigit():
            out[-3:] = [f"{out[-3]}.{out[-1]}"]        # "two point two" is 2.2
    return out


def _same(a, b):
    """Recognisers often write English words in Hindi script. Only across scripts is a near match accepted."""
    if a == b:
        return True
    if not (a[3:4] == b[3:4] == ":"):
        return False
    return a[4:] == b[4:] or a[:4] != b[:4] and a[4:5] == b[4:5] and SequenceMatcher(None, a[4:], b[4:]).ratio() >= 0.6


def word_errors(said, heard):
    """(edits, words) by edit distance."""
    a, b = _canon(said), _canon(heard)
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (not _same(x, y)))
    return row[-1], len(a)


# ---------- storage ----------
_lock = threading.Lock()


def load(path=None):
    path = path or FILE
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def record(speaker, home, condition, prompt, alternatives, ms=None, room_db=None, browser="", path=None):
    """Score one attempt and append it. alternatives is [] when nothing was heard."""
    path = path or FILE
    p = PROMPTS[prompt]
    alts = [(a["text"][:500], float(a.get("confidence") or 0)) for a in alternatives if a.get("text", "").strip()][:5]
    if alts:
        s = Session()
        s.pending = {"q": p["question"]}
        picked, conf, how = s._best(alts)
    else:
        picked, conf, how = "", 0.0, "nothing heard"
    res, miss = outcome(picked, p["question"], p["want"])
    edits, words = word_errors(p["text"], alts[0][0] if alts else "")
    with _lock:
        tries = [r for r in load(path) if (r["speaker"], r["condition"], r["prompt"]) == (speaker, condition, prompt) and not r.get("misread")]
        rec = {"id": f"{time.time_ns():x}", "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "speaker": speaker, "home": home, "condition": condition, "prompt": prompt, "attempt": len(tries) + 1,
               "alternatives": redact([a[0] for a in alts]), "confidence": round(conf, 3), "picked": redact(picked), "how": how, "outcome": res, "first_choice_outcome": outcome(alts[0][0] if alts else "", p["question"], p["want"])[0],
               "would_double_check": bool(alts) and 0 < conf < 0.5, "got": str(miss) if miss else "", "edits": edits, "words": words, "ms": ms, "room_db": room_db, "browser": browser[:60]}
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def mark_misread(rid, path=None):
    """The person read the wrong words. Keep the line, drop it from the score, and count it."""
    path = path or FILE
    with _lock:
        rows = load(path)
        hit = [r for r in rows if r["id"] == rid]
        if not hit:
            return False
        hit[0]["misread"] = True
        tmp = path.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        tmp.replace(path)
    return True


# ---------- report ----------
def wilson(k, n, z=1.96):
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * max(0, mid - half), 1), round(100 * min(1, mid + half), 1)]


def _stats(rows):
    n = len(rows)
    k = sum(r["outcome"] == "correct" for r in rows)
    ms = [r["ms"] for r in rows if r.get("ms")]
    return {"attempts": n, "understood": k, "understood_pct": round(100 * k / n, 1) if n else None, "range_95": wilson(k, n), "asked_again": sum(r["outcome"] == "asked_again" for r in rows), "wrong": sum(r["outcome"] == "wrong" for r in rows),
            "wrong_caught_by_double_check": sum(r["outcome"] == "wrong" and r["would_double_check"] for r in rows), "first_choice_understood": sum(r["first_choice_outcome"] == "correct" for r in rows),
            "word_error_pct": round(100 * sum(r["edits"] for r in rows) / max(1, sum(r["words"] for r in rows)), 1) if n else None, "median_ms": round(statistics.median(ms)) if ms else None}


def report(rows=None):
    rows = load() if rows is None else rows
    seen, scored = set(), []
    for r in rows:                                     # file order is time order: the first valid attempt counts
        k = (r["speaker"], r["condition"], r["prompt"])
        if not r.get("misread") and k not in seen:
            seen.add(k); scored.append(r)
    by = lambda f: {g: _stats([r for r in scored if f(r) == g]) for g in sorted({f(r) for r in scored})}
    speakers = {r["speaker"] for r in scored}
    warn = []
    if len(speakers) < 5:
        warn.append(f"Only {len(speakers)} speaker{'' if len(speakers) == 1 else 's'} so far. Aim for at least 5 before quoting a figure.")
    if len(scored) < 100:
        warn.append(f"Only {len(scored)} sentences scored so far. Aim for at least 100.")
    if scored and not any(r["condition"] != "quiet" for r in scored):
        warn.append("No noisy condition tested yet.")
    if scored and len({r["home"] for r in scored}) < 3:
        warn.append("Fewer than 3 home languages, so accent coverage is thin.")
    return {"overall": _stats(scored), "by_condition": by(lambda r: r["condition"]), "by_language": by(lambda r: PROMPTS[r["prompt"]]["group"]), "by_kind": by(lambda r: PROMPTS[r["prompt"]]["kind"]), "by_speaker": by(lambda r: r["speaker"]),
            "by_home_language": by(lambda r: r["home"]), "speakers": len(speakers), "retries_not_counted": sum(not r.get("misread") for r in rows) - len(scored), "misread_discarded": sum(bool(r.get("misread")) for r in rows), "warnings": warn,
            "failures": [{"speaker": r["speaker"], "condition": r["condition"], "said": PROMPTS[r["prompt"]]["text"], "heard": r["picked"] or "(nothing)", "outcome": r["outcome"], "got": r["got"]} for r in scored if r["outcome"] != "correct"],
            "method": "People read set sentences aloud to the app in the browser. First attempts only. 'Understood' means every expected fact was extracted exactly. The 95% range treats sentences as independent; people differ, so the true uncertainty is wider."}


def main():
    r = report()
    o = r["overall"]
    if not o["attempts"]:
        print("No recordings yet. Start the app and open http://127.0.0.1:8765/speech-test")
        return
    print(f"{r['speakers']} speakers, {o['attempts']} sentences, {r['retries_not_counted']} retries not counted, {r['misread_discarded']} misread\n")
    print(f"{'':26}{'n':>5}{'understood':>12}{'95% range':>15}{'asked again':>13}{'wrong':>7}{'word err':>10}")
    for title, rows in (("", {"ALL": o}), ("condition", r["by_condition"]), ("language", r["by_language"]), ("kind", r["by_kind"]), ("speaker", r["by_speaker"])):
        for g, s in rows.items():
            print(f"{(title + ' ' + g).strip():26}{s['attempts']:>5}{s['understood_pct']:>11}%{str(s['range_95'][0]) + '-' + str(s['range_95'][1]):>15}{s['asked_again']:>13}{s['wrong']:>7}{s['word_error_pct']:>9}%")
    for w in r["warnings"]:
        print("!", w)


if __name__ == "__main__":
    main()
