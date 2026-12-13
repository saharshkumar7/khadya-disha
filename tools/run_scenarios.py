"""Run every demo scenario in-process and compare with its expected result."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import documents  # noqa: E402
from app.audit import verify  # noqa: E402
from app.dialogue import Session  # noqa: E402
from app.pack import build_pack, to_html  # noqa: E402
from app.scenarios import SCENARIOS  # noqa: E402

_cache = {}


def play(sc, verbose=False):
    s = Session()
    s.start()
    for st in sc["steps"]:
        if "upload" in st:
            if st["upload"] not in _cache:
                _cache[st["upload"]] = documents.read(st["upload"], (ROOT / "sample_docs" / st["upload"]).read_bytes())
            r = s.add_document(_cache[st["upload"]])
        else:
            r = s.handle([{"text": st["say"]}])
        if verbose:
            print("USER:", st.get("say") or "[upload] " + st["upload"])
            for p in r["parts"]:
                print("   APP:", p["text"])
    v = s.view()
    got = {"status": v["decision"]["status"], "level": v["decision"]["level"], "state": v["readiness"]["state"], "missing": v["readiness"]["missing"], "unmet": v["readiness"]["unmet"], "changes": [[c["from"], c["to"]] for c in s.route_history]}
    to_html(build_pack(s))
    return s, got


if __name__ == "__main__":
    bad = 0
    for sc in SCENARIOS:
        s, got = play(sc, "-v" in sys.argv)
        ok = got == sc["expect"] and verify(s.audit.events)
        bad += not ok
        print(("PASS " if ok else "FAIL ") + sc["id"], "" if ok else f"\n  got      {got}\n  expected {sc['expect']}", f"max turn {max(s.latency)} ms")
    sys.exit(bad)
