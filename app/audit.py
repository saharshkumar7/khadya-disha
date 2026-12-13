"""Tamper-evident event log. Each entry carries the hash of the one before it."""
import hashlib
import json
import re
from datetime import datetime, timezone

GENESIS = "0" * 64


def redact(v):
    """Mask long digit runs (Aadhaar, phone) and PAN-like ids before anything is stored.

    The public helpline and digits inside a longer code, such as a SHA-256 fingerprint, are left alone.
    """
    if isinstance(v, str):
        v = re.sub(r"(?<![\w-])(?!1800-11-2100)(?:\d[ -]?){9,15}\d(?!\w)", lambda m: "XXXX" + re.sub(r"\D", "", m.group())[-4:], v)
        return re.sub(r"\b[A-Za-z]{5}\d{4}[A-Za-z]\b", lambda m: "XXXXX" + m.group()[-3:], v)
    if isinstance(v, dict):
        return {k: redact(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [redact(x) for x in v]
    return v


def _digest(e):
    body = {k: e[k] for k in ("seq", "at", "type", "data", "prev")}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


class Audit:
    def __init__(self):
        self.events = []

    def add(self, type_, **data):
        data = json.loads(json.dumps(redact(data), ensure_ascii=False, default=str))
        e = {"seq": len(self.events) + 1, "at": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), "type": type_, "data": data,
             "prev": self.events[-1]["hash"] if self.events else GENESIS}
        e["hash"] = _digest(e)
        self.events.append(e)


def verify(events):
    prev = GENESIS
    for n, e in enumerate(events, 1):
        if e["seq"] != n or e["prev"] != prev or e["hash"] != _digest(e):
            return False
        prev = e["hash"]
    return True
