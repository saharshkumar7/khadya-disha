"""The server's job, done inside the visitor's browser (Pyodide). Used only by the GitHub Pages build.

Same conversation, rules and decision pack as app/server.py. Document photos can't be read here,
because that uses the OCR built into Windows; the sample documents carry results saved at build time.
"""
import json
import pathlib
import re
from urllib.parse import parse_qs, urlsplit

from app.audit import verify
from app.dialogue import BOOL_Q, Session
from app.pack import build_pack, to_html

SAMPLES = json.loads((pathlib.Path(__file__).parent / "samples.json").read_text(encoding="utf-8"))
CLEARABLE = {"activities", "products", "turnover", "constitution", "business_name", "applicant_name", "address", "home_based", "multi_state", "premises", "export", "online", *BOOL_Q.values()}
sessions = {}


def handle(method, url, body, sha256=""):
    """Returns JSON text (or HTML for the pack). Raises KeyError for an unknown session."""
    u = urlsplit(url)
    b = json.loads(body) if body else {}
    if u.path == "/api/session":
        s = Session(b.get("lang", "hing"), b.get("auto_lang", True))
        sessions.clear()                               # one visitor, one conversation
        sessions[s.id] = s
        return json.dumps(s.start(), ensure_ascii=False)
    sid, what = re.fullmatch(r"/api/session/([\w-]+)(?:/([\w.-]+))?", u.path).groups()
    if method == "DELETE":
        sessions.pop(sid, None)
        return "{}"
    s = sessions[sid]
    if what == "turn":
        out = s.handle(b["alternatives"], b.get("mode", "text"))
    elif what == "language":
        s.lang, s.auto_lang = b["lang"], b["auto_lang"]
        out = s._reply(s._ask(repeat=True) if s.pending else [])
    elif what == "document":
        name = parse_qs(u.query).get("name", ["document"])[0]
        out = s.add_document(SAMPLES.get(sha256) or {"file": name[:80], "readable": False, "type": None, "fields": {}, "issues": ["web_version"], "quality": {}, "sha256": sha256})
    elif what == "doc-status":
        out = s.tick_doc(b["document"], b["status"])
    elif what == "clear" and b["name"] in CLEARABLE:
        out = s.clear(b["name"])
    elif what == "pack":
        return to_html(build_pack(s))
    elif what == "pack.json":
        out = build_pack(s)
    elif what == "audit.json":
        out = {"chain_valid": verify(s.audit.events), "events": s.audit.events}
    else:
        raise KeyError(what)
    return json.dumps(out, ensure_ascii=False, indent=1 if what.endswith(".json") else None)
