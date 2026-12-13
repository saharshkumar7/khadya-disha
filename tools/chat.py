"""Replay a conversation in the terminal:  python -X utf8 tools/chat.py "line 1" "line 2" ..."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app.dialogue import Session  # noqa: E402


def show(r):
    for p in r["parts"]:
        print("   APP:", p["text"], p["sources"] or "")


s = Session()
show(s.start())
for line in sys.argv[1:]:
    print("USER:", line)
    show(s.handle([{"text": line}]))
v = s.view()
print("\n==", v["decision"]["status"], v["decision"]["level"], v["readiness"], "| pending:", s.pending, "| history:", s.route_history)
