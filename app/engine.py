"""Deterministic pathway engine.

Pure functions over confirmed facts. No language model, no network, no randomness. The same
facts always give the same decision, and every decision lists the clauses it rests on.

Turnover is an interval in rupees, because people say "1 se 2 crore" or "dedh crore ke aas paas".
The engine evaluates every band the interval touches: if all give the same answer the pathway is
settled; if not, it says what is still open instead of picking one.
"""
from __future__ import annotations

import json
import math
import pathlib
from dataclasses import asdict, dataclass, field

DATA = pathlib.Path(__file__).parent / "data"
_raw = json.loads((DATA / "kob.json").read_text(encoding="utf-8"))
SOURCES = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))

LAKH, CRORE = 100_000, 10_000_000
REG_MAX, STATE_MAX = 15_000_000, 500_000_000
RANK = {"REGISTRATION": 1, "CENTRAL_REGISTRATION": 2, "STATE_LICENCE": 3, "CENTRAL_LICENCE": 4}
REGISTRATIONS = {"REGISTRATION", "CENTRAL_REGISTRATION"}

KOBS = {}
for _k, _v in _raw["kobs"].items():
    _bands = _v.get("bands") or _raw["patterns"][_v["use"]]
    KOBS[_k] = {"label": _v["label"], "source": _v["source"],
                "bands": [(lo, math.inf if hi is None else hi, lvl, fee) for lo, hi, lvl, fee in _bands]}

MAKING = {"manufacture", "repack", "relabel"}
FOOD_SERVICE = {"restaurant", "caterer", "canteen", "food_vending", "petty", "hawker"}
TRADE = {"storage", "wholesale", "distribute", "retail"}
STREET = {"hawker", "petty", "food_vending"}
DIRECT = FOOD_SERVICE | TRADE | {"transport", "merchant_export"}
PRODUCT_KOBS = {"general", "milling", "dairy", "meat", "fish", "veg_oil", "slaughter", "supplement",
                "proprietary", "non_specified", "ayurveda", "radiation", "substances"}


@dataclass
class OpenPoint:
    id: str
    blocking: bool
    sources: list
    candidates: list = field(default_factory=list)


@dataclass
class Decision:
    status: str            # INFO_NEEDED | DETERMINED | CONFIRM_FIRST | UNRESOLVED | DEEMED
    level: str | None = None
    fee: int | None = None
    governing_kob: str | None = None
    kobs: list = field(default_factory=list)
    outcomes: list = field(default_factory=list)
    needed: list = field(default_factory=list)
    open_points: list = field(default_factory=list)
    sources: list = field(default_factory=list)
    trace: list = field(default_factory=list)
    also_head_office: bool = False

    def as_dict(self):
        return asdict(self)


def band_for(kob: str, turnover: float):
    """The row of the official table that applies, or None if the table lists no row."""
    for lo, hi, level, fee in KOBS[kob]["bands"]:
        if (lo < turnover <= hi) or (turnover <= 0 and lo == 0):
            return level, fee
    return None


def table_rows():
    """The official rows behind each table citation, as readable text: {clause id: [[business, turnover, level, fee], ...]}."""
    from .numbers import inr
    out = {}
    for k in KOBS.values():
        for lo, hi, level, fee in k["bands"]:
            t = "Any turnover" if lo == 0 and hi == math.inf else f"Up to {inr(hi)}" if lo == 0 else f"Above {inr(lo)}" + ("" if hi == math.inf else f" to {inr(hi)}")
            out.setdefault(k["source"], []).append([k["label"], t, level.replace("_", " ").capitalize(), f"₹{fee:,} a year"])
    return out


def _resolve_kobs(f: dict):
    """Map facts to rows of the Kind of Business table."""
    acts, prods = set(f.get("activities") or []), set(f.get("products") or [])
    kobs, opens, needed, trace = [], [], [], []

    def add(k, why):
        if k not in kobs:
            kobs.append(k)
            trace.append({"rule": f"kob:{k}", "why": why, "source": KOBS[k]["source"]})

    premises = f.get("premises") or "ordinary"
    local = acts - {"import"}
    if premises == "airport" and local:
        add("airport", "premises are at an airport or seaport")
        local = set()
    elif premises == "railway" and local:
        served = local & (FOOD_SERVICE | {"retail"})
        if served:
            add("railway", "food service at railway station premises")
        if local - served:
            opens.append(OpenPoint("premises_not_listed", True, ["KOB-railway"]))
        local = set()
    elif premises == "central_govt" and local:
        if local & FOOD_SERVICE:
            add("central_govt_catering", "food service under a Central Government agency")
        if local & TRADE:
            add("central_govt_trade", "trade at Central Government premises")
        if local - FOOD_SERVICE - TRADE:
            opens.append(OpenPoint("premises_not_listed", True, ["KOB-central_govt"]))
        local = set()

    if local & MAKING:
        if not prods:
            needed.append("product")
        for p in sorted(prods & PRODUCT_KOBS):
            add(p, f"makes or packs: {p}")
        if "unclear_health" in prods:
            opens.append(OpenPoint("product_class", True, ["KOB-supplement", "KOB-proprietary", "KOB-ayurveda", "KOB-general"],
                                   ["supplement", "proprietary", "ayurveda", "general"]))
    for a in sorted(local & DIRECT):
        add(a, f"activity: {a}")
    if "hotel" in local:
        opens.append(OpenPoint("hotel_star", True, ["KOB-hotel"]))
    if "import" in acts:
        add("importer", "imports food")

    export = f.get("export")
    if export == "yes" and local & MAKING:
        needed.append("export_type")
    elif export == "foreign_only":
        add("exporter_mfr", "makes food to the importing country's standard, not the Indian one")
    elif export == "unsure":
        opens.append(OpenPoint("export_type", True, ["KOB-exporter_mfr", "KOB-general"]))
    elif export == "yes" and not (local & MAKING) and local:
        add("merchant_export", "trader who exports")
    return kobs, opens, needed, trace


def _combined(kobs, turnover):
    """Highest level among all rows that apply at this turnover. None if a row is missing."""
    best = None
    for k in kobs:
        b = band_for(k, turnover)
        if b is None:
            return None, k
        if best is None or RANK[b[0]] > RANK[best[0]] or (RANK[b[0]] == RANK[best[0]] and b[1] > best[1]):
            best = (b[0], b[1], k)
    return best, None


def _sweep(kobs, lo, hi):
    """Every distinct outcome across the interval [lo, hi], with the sub-range that gives it."""
    cuts = sorted({c for c in (REG_MAX, STATE_MAX) if lo <= c < hi})
    edges, start, out = [], lo, []
    for c in cuts:
        edges.append((start, c)); start = c + 1
    edges.append((start, hi))
    for a, b in edges:
        best, missing = _combined(kobs, a if a > 0 else 1)
        row = {"from": a, "to": None if b == math.inf else b,
               "level": best[0] if best else None, "fee": best[1] if best else None,
               "kob": best[2] if best else missing}
        if out and (out[-1]["level"], out[-1]["fee"], out[-1]["kob"]) == (row["level"], row["fee"], row["kob"]):
            out[-1]["to"] = row["to"]
        else:
            out.append(row)
    return out


def evaluate(f: dict) -> Decision:
    if not f.get("activities"):
        return Decision("INFO_NEEDED", needed=["activity"])

    acts = set(f["activities"])
    street = acts and acts <= STREET and bool(acts & {"hawker", "food_vending", "petty"}) and f.get("is_street", "hawker" in acts)
    if street and f.get("street_vendor_registered") is True:
        return Decision("DEEMED", level=None, fee=None, kobs=sorted(acts), sources=["GAZ-2.1.1(7)"],
                        trace=[{"rule": "deemed_registration", "why": "registered under the Street Vendors Act, 2014", "source": "GAZ-2.1.1(7)"}])

    kobs, opens, needed, trace = _resolve_kobs(f)
    if needed and "product" in needed:
        return Decision("INFO_NEEDED", needed=needed, kobs=kobs, trace=trace)
    if street and f.get("street_vendor_registered") is None:
        needed.append("street_vendor")

    t = f.get("turnover")
    lo, hi = (t["lo"], math.inf if t["hi"] is None else t["hi"]) if t else (0, math.inf)
    outcomes = _sweep(kobs, lo, hi) if kobs else []
    distinct = {(o["level"], o["fee"]) for o in outcomes}

    if len(distinct) > 1:
        if not t:
            needed.append("turnover")
        elif not f.get("turnover_final"):
            needed.append("turnover_exact")
        else:
            opens.append(OpenPoint("turnover_band", True, ["ORD-3", "KOB-general"], [o["level"] for o in outcomes]))
    if t and any(o["level"] is None for o in outcomes):
        opens.append(OpenPoint("band_not_listed", True, [KOBS[o["kob"]]["source"] for o in outcomes if o["level"] is None]))

    if not t and "milling" in kobs and "CENTRAL_LICENCE" not in {o["level"] for o in outcomes}:
        needed.append("turnover")                      # decides whether the order and the table disagree
    if not f.get("special_checked"):
        needed.append("special")

    below = lo <= REG_MAX
    if below and any(k in kobs for k in ("milling", "caterer")):
        k = "milling" if "milling" in kobs else "caterer"
        if "CENTRAL_LICENCE" not in {o["level"] for o in outcomes}:
            opens.append(OpenPoint("order_vs_table", False, ["ORD-3", "ORD-4", KOBS[k]["source"]], ["REGISTRATION", "STATE_LICENCE"]))
    if f.get("online") and kobs and {o["level"] for o in outcomes} != {"CENTRAL_LICENCE"}:
        opens.append(OpenPoint("online_sales", False, ["KOB-ecommerce"], ["ecommerce"]))
    multi = bool(f.get("multi_state"))
    if multi:
        trace.append({"rule": "head_office", "why": "food business activity in two or more States/UTs", "source": "KOB-head_office"})
        if {o["level"] for o in outcomes} != {"CENTRAL_LICENCE"}:
            opens.append(OpenPoint("per_unit_turnover", False, ["KOB-head_office", "ORD-3"]))

    srcs = list(dict.fromkeys([KOBS[k]["source"] for k in kobs] + (["ORD-3"] if t or len(distinct) > 1 else [])
                              + (["KOB-head_office"] if multi else [])))
    base = dict(kobs=kobs, outcomes=outcomes, open_points=[asdict(o) for o in opens], sources=srcs, trace=trace, also_head_office=multi)
    if needed:
        return Decision("INFO_NEEDED", needed=needed, **base)
    if any(o.blocking for o in opens) or not outcomes:
        return Decision("UNRESOLVED", **base)
    o = outcomes[0]
    trace.append({"rule": "band", "why": f"turnover interval {lo}..{'no upper limit' if hi == math.inf else hi} on row '{KOBS[o['kob']]['label']}'",
                  "source": KOBS[o["kob"]]["source"]})
    return Decision("CONFIRM_FIRST" if opens else "DETERMINED", level=o["level"], fee=o["fee"], governing_kob=o["kob"], **base)
