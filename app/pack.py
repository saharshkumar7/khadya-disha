"""The regulatory-readiness decision pack: JSON for systems, printable HTML for people.

English is the working language of the pack, because the forms are in English. The user's own
language is shown next to it where they need to act.
"""
from __future__ import annotations

from datetime import date
from html import escape

from .audit import redact, verify
from .engine import KOBS, REGISTRATIONS, REG_MAX, SOURCES, STATE_MAX, table_rows
from .messages import LABELS, LEVEL, amount
from .numbers import inr
from .requirements import OPEN_TITLES, OPEN_WHY, readiness

BLANK = "[to be filled by the applicant]"
DISCLAIMER = "Preparation aid only. Not submitted to any government system. Not an approval, eligibility decision or compliance certificate. The Registering or Licensing Authority decides."
STATE_TEXT = {
    "READY_TO_FILE": "Nothing is outstanding on the checklist, going by what the applicant told us. The applicant reviews the draft and files it on FoSCoS.",
    "ACTION_NEEDED": "Do not file yet. Some documents or requirements are missing.",
    "CONFIRM_FIRST": "Route found, but one point must be confirmed with the authority before filing.",
    "CHECKS_PENDING": "Route found. Some checklist items have not been checked yet.",
    "ESCALATE": "The official documents do not settle the route for this case. Human clarification is needed.",
    "INFO_NEEDED": "More facts are needed before a route can be shown.",
    "NO_FILING": "Deemed registered as a registered street vendor. No separate application is needed.",
}
QUESTIONS = {
    "order_vs_table": "The order dated 13 March 2026 gives Registration for turnover up to Rs 1.5 crore and supersedes earlier criteria. The FoSCoS Kind of Business table updated on 01.04.2026 lists this activity ({kob}) under State Licence with no Registration row. With yearly turnover of {amt}, should we apply for Registration or for a State Licence?",
    "online_sales": "We sell our own products online. Does this make us an 'E-Commerce' food business needing a Central Licence in the FoSCoS Kind of Business table, in addition to the route for our main activity ({kob})?",
    "per_unit_turnover": "We have food business activity in more than one State. For each unit, is the turnover limit checked on that unit's turnover or on the turnover of the whole business?",
    "product_class": "Our product is described as: {prod}. Should it be classified as a general food category, a health supplement or nutraceutical, a proprietary food, or Ayurveda Aahara? The licence route depends on this.",
    "export_type": "We manufacture food that is also exported. When does the 'Exporter - Manufacturer' row (Central Licence) apply to us, and when does the ordinary manufacturing row apply?",
    "premises_not_listed": "Our activity ({act}) is at a special site ({site}). The FoSCoS table does not list this activity at this kind of site. Which registration or licence applies?",
    "band_not_listed": "The FoSCoS table has no row for our activity ({kob}) at yearly turnover of {amt}. Which registration or licence applies?",
    "hotel_star": "We run a hotel with yearly turnover of {amt}. The FoSCoS table has separate rows for star rating and for turnover up to Rs 1.5 crore. Which row applies to us?",
}


def _en(v):
    return v["en"] if isinstance(v, dict) and "en" in v else v


def authority(level):
    return {"REGISTRATION": "The Registering Authority", "CENTRAL_REGISTRATION": "The Central Registering Authority", "STATE_LICENCE": "The State Licensing Authority (Designated Officer)",
            "CENTRAL_LICENCE": "The Central Licensing Authority"}.get(level, "The Registering / Licensing Authority")


def draft_form(s, d):
    f = s.facts
    if not d.level:
        return None
    g = lambda k: f.get(k) or BLANK
    products = ", ".join(LABELS[p]["en"] for p in f.get("product_detail", [])) or BLANK
    kob = "; ".join(KOBS[k]["label"] for k in d.kobs)
    t = f.get("turnover")
    sales = amount(t)["en"] if t and not t.get("unknown") else BLANK
    con = f.get("constitution")
    if d.level in REGISTRATIONS:
        rows = [("Kind of business", kob), ("(a) Name of the applicant/company", f"{g('applicant_name')} / {g('business_name')}"), ("(b) Designation", LABELS[con]["en"] if con else BLANK),
                ("(c) Proof of identity", "Photo ID to be attached" if s.docs.get("photo_id") == "have" else BLANK), ("(d) Correspondence address", BLANK), ("(e) Address of the premises", g("address")),
                ("(f) Food items proposed to be manufactured or sold", products), ("(f) Quantity per day", BLANK), ("(g) Total annual turnover", sales), ("(h) New business: intended start date", BLANK),
                ("(j) Source of water supply", "Private supply (ground water)" if f.get("groundwater") else BLANK), ("(k) Electric power used in manufacture", BLANK), ("(l) Registration fee", f"Rs {d.fee:,} per year")]
        src = ["REG-2.1.1(1)", "REG-2.1.1(2)"]
    else:
        rows = [("Kind of business", kob), ("1. Name of the company/organization", g("business_name")), ("2. Registered office address", BLANK), ("3. Address of premises for which the licence is sought", g("address")),
                ("4. Technically qualified person in charge of operations", BLANK), ("5. Person responsible for complying with licence conditions", g("applicant_name")), ("8. Food items proposed to be manufactured", products),
                ("8. Quantity per day or per year", BLANK), ("9. Installed capacity, product-wise", BLANK), ("12. Sanctioned electricity load or HP", BLANK), ("13. Analytical laboratory in the unit", BLANK), ("15. Licence fee", f"Rs {d.fee:,} per year")]
        src = ["REG-2.1.3"]
    return {"form": "A" if d.level in REGISTRATIONS else "B", "addressed_to": authority(d.level), "rows": [{"field": a, "value": b, "blank": BLANK in str(b)} for a, b in rows], "sources": src, "status": "MOCK DRAFT - NOT SUBMITTED"}


def letter(s, d):
    f, qs = s.facts, []
    t = f.get("turnover")
    amt = amount(t)["en"] if t and not t.get("unknown") else "not confirmed"
    special = f.get("premises") if f.get("premises") in LABELS else None
    for o in d.open_points:
        if o["id"] not in QUESTIONS:
            continue
        kob = KOBS[d.governing_kob]["label"] if d.governing_kob else "; ".join(KOBS[k]["label"] for k in d.kobs) or "our activity"
        qs.append({"id": o["id"], "text": QUESTIONS[o["id"]].format(kob=kob, amt=amt, prod=", ".join(LABELS[p]["en"] for p in f.get("product_detail", [])), act=", ".join(LABELS[a]["en"] for a in f.get("activities", [])),
                                                                    site=LABELS[special]["en"] if special else "special premises"), "sources": o["sources"]})
    if not qs:
        return None
    return {"status": "MOCK DRAFT - NOT SENT", "to": authority(d.level), "subject": "Request for clarification before applying for FSSAI registration/licence", "facts": [{"label": r["title"]["en"], "value": r["value"]["en"]} for r in s.fact_rows()],
            "questions": qs, "from": f.get("applicant_name") or BLANK, "business": f.get("business_name") or BLANK, "helpdesk": "FoSCoS helpdesk 1800-11-2100, helpdesk-foscos@fssai.gov.in"}


def cite(ids):
    out, rows = [], table_rows()
    for i in dict.fromkeys(ids):
        c = SOURCES["clauses"][i]
        doc = SOURCES["documents"][c["doc"]]
        out.append({"id": i, "document": doc["title"], "date": doc["date"], "locator": c["locator"], "quote": c["quote"], "table_rows": rows.get(i, []), "url": doc["url"], "sha256": doc.get("sha256")})
    return out


def next_step(state, d, items, r):
    titles = {i["id"]: i["title"]["en"] for i in items}
    if state == "ACTION_NEEDED":
        return "First arrange or fix: " + "; ".join(titles[i] for i in r["unmet"] + r["missing"]) + "."
    if state == "ESCALATE":
        if [o["id"] for o in d.open_points if o["blocking"]] == ["turnover_band"]:
            return "Confirm the exact yearly turnover from the books or with an accountant, then run this again."
        return "Send the clarification letter below to the authority, or call the FoSCoS helpdesk. Do not file until it is answered."
    return {"CONFIRM_FIRST": "Send the clarification letter below. File after the answer arrives.", "CHECKS_PENDING": "Check the items marked 'Check' below.",
            "READY_TO_FILE": "Review the draft form, fill the blanks, sign the declaration and file it yourself on foscos.fssai.gov.in.", "NO_FILING": "Keep the vending certificate valid and follow the hygiene rules.", "INFO_NEEDED": "Continue the conversation."}[state]


def build_pack(s):
    d = s.decision()
    items = s.items(d)
    r = readiness(d, items)
    used = [x for i in items for x in i["sources"]] + d.sources + [x for o in d.open_points for x in o["sources"]]
    pack = {
        "title": "Regulatory-readiness decision pack", "journey": "New FSSAI food registration or licence (FoSCoS)", "prepared_on": date.today().isoformat(), "case_id": s.id[:8].upper(), "language": s.lang, "disclaimer": DISCLAIMER,
        "readiness": {**r, "meaning": "Deemed registered, so nothing has to be filed. Some requirements are not met yet." if d.status == "DEEMED" and r["state"] == "ACTION_NEEDED" else STATE_TEXT[r["state"]], "next_step": next_step(r["state"], d, items, r)},
        "pathway": {"status": d.status, "level": d.level, "label": LEVEL[d.level or "DEEMED"]["en"] if d.level or d.status == "DEEMED" else None, "annual_fee_rupees": d.fee, "head_office_licence_also_needed": d.also_head_office,
                    "kinds_of_business": [KOBS[k]["label"] for k in d.kobs if k in KOBS], "rule_trace": d.trace, "possible_outcomes": d.outcomes, "open_points": [{**o, "title": OPEN_TITLES[o["id"]]["en"], "why": OPEN_WHY[o["id"]]["en"]} for o in d.open_points]},
        "route_changes": s.route_history, "facts": s.fact_rows(), "requirements": items, "documents_read": s.doc_files, "draft_form": draft_form(s, d), "clarification_letter": letter(s, d), "sources": cite(used),
        "audit": {"events": len(s.audit.events), "chain_valid": verify(s.audit.events), "last_hash": s.audit.events[-1]["hash"]},
    }
    return redact(pack)


CSS = """
:root{color-scheme:light;--ink:#12352a;--mute:#51655b;--line:#dbe2dc;--go:#1f7a52;--stop:#a31c10;--ask:#7a4d00;--label:"Baloo 2","Nirmala UI",system-ui,sans-serif}
*{box-sizing:border-box}body{font:16px/1.5 "Mukta","Nirmala UI","Segoe UI",system-ui,sans-serif;color:var(--ink);margin:0;background:#fff}
.wrap{max-width:940px;margin:0 auto;padding:0 22px 60px}.top{background:#ffc629;margin:0 0 8px}.top .wrap{padding-top:26px;padding-bottom:24px}
h1,h2,h3,.route,button{font-family:var(--label);line-height:1.15}h1{font-size:22px;font-weight:700;margin:0}h2{font-size:25px;margin:38px 0 8px}h3{font-size:19px;margin:20px 0 4px}
p{margin:6px 0}table{width:100%;border-collapse:collapse;margin:8px 0}td,th{text-align:left;vertical-align:top;padding:9px 12px 9px 0;border-bottom:1px solid var(--line)}th{font-size:15px;color:var(--mute);font-weight:600}
.note{background:#fff0bf;padding:11px 15px;border-radius:12px;font-size:15px;margin-top:14px}.mute{color:var(--mute);font-size:15px}.top .mute{color:var(--ink)}.route{font-size:clamp(32px,6vw,50px);font-weight:800;margin:14px 0 4px}
.tag{font-weight:600;white-space:nowrap}.ready{color:var(--go)}.missing,.unmet{color:var(--stop)}.check,.unresolved,.conditional{color:var(--ask)}.info,.inapplicable{color:var(--mute)}
.mock{border:3px dashed #d7301f;padding:18px 20px;border-radius:16px;margin-top:10px}.mock>b:first-child{color:var(--stop);font:700 18px var(--label)}.blank{color:var(--stop)}
.src{font-size:14px;color:var(--mute)}a{color:var(--go)}button{font-size:17px;font-weight:700;padding:10px 24px 8px;border-radius:24px;border:0;background:var(--ink);color:#fff;cursor:pointer;margin-top:12px}
.scroll{overflow-x:auto}@media print{button{display:none}body{font-size:12px}.top{-webkit-print-color-adjust:exact;print-color-adjust:exact}h2{break-after:avoid}tr,.mock{break-inside:avoid}}
"""
READY = {"ready": "Ready", "missing": "Missing", "unmet": "Not met", "check": "Check", "info": ""}
STATUS = {"applicable": "Applies", "conditional": "Conditional", "inapplicable": "Does not apply", "unresolved": "Unresolved"}


def to_html(p):
    e = lambda v: escape(str(v if v is not None else ""))
    lang = p["language"]
    local = (lambda t: f'<div class="mute" lang="hi">{e(t[lang])}</div>' if t[lang] != t["en"] else "") if lang != "en" else (lambda t: "")
    srcs = lambda ids: '<span class="src">' + ", ".join(f'<a href="#{e(i)}">{e(i)}</a>' for i in ids) + "</span>"
    w = p["pathway"]
    h = [f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Decision pack {e(p["case_id"])}</title><style>{CSS}</style><body>',
         '<link rel="stylesheet" href="/static/fonts/fonts.css"><div class="top"><div class="wrap">',
         f'<h1>{e(p["title"])}</h1><p class="mute">{e(p["journey"])}. Case {e(p["case_id"])}, prepared {e(p["prepared_on"])}.</p>']
    if w["label"]:
        fee = f', Rs {w["annual_fee_rupees"]:,} a year' if w["annual_fee_rupees"] is not None else ""
        h.append(f'<p class="route">{e(w["label"])}{e(fee)}</p>')
    else:
        h.append('<p class="route">Route not settled</p>')
    if w["head_office_licence_also_needed"]:
        h.append("<p><b>Also needed:</b> a separate Head Office/Registered Office Central Licence, Rs 7,500 a year.</p>")
    h.append(f'<p>{e(p["readiness"]["meaning"])}</p><p><b>Next step:</b> {e(p["readiness"]["next_step"])}</p>')
    h.append(f'<button id="print">Print or save as PDF</button></div></div><div class="wrap"><p class="note">{e(p["disclaimer"])}</p>')
    if w["kinds_of_business"]:
        h.append(f'<p class="mute">Kind of business: {e("; ".join(w["kinds_of_business"]))}</p>')
    if len(w["possible_outcomes"]) > 1 and w["status"] in ("UNRESOLVED", "INFO_NEEDED"):
        h.append("<h3>What each turnover range would mean</h3><table><tr><th>Yearly turnover</th><th>Route</th><th>Fee</th></tr>" + "".join(
            f'<tr><td>{e(_range(o))}</td><td>{e(LEVEL[o["level"]]["en"] if o["level"] else "Not listed in the table")}</td><td>{"Rs " + format(o["fee"], ",") if o["fee"] is not None else ""}</td></tr>' for o in w["possible_outcomes"]) + "</table>")
    if p["route_changes"]:
        name = lambda l: LEVEL[l]["en"] if l else "not settled"
        h.append("<h3>How the route changed</h3>" + "".join(f'<p>Turn {c["turn"]}: {e(name(c["from"]))} to <b>{e(name(c["to"]))}</b></p>' for c in p["route_changes"]))
    h.append("<h2>Facts used</h2><table><tr><th>Fact</th><th>Value</th><th>Where it came from</th></tr>")
    for r in p["facts"]:
        ev = r.get("evidence") or {}
        h.append(f'<tr><td>{e(r["title"]["en"])}</td><td>{e(r["value"]["en"])}</td><td class="mute">{e({"speech": "Applicant said", "document": "Document", "tap": "Applicant marked"}.get(ev.get("source"), ""))}: “{e(ev.get("quote", ""))}”</td></tr>')
    h.append("</table>")
    for group, title in (("document", "Document checklist"), ("compliance", "Requirements and duties")):
        rows = [i for i in p["requirements"] if i["group"] == group]
        if rows:
            h.append(f"<h2>{title}</h2><table><tr><th>Item</th><th>Does it apply?</th><th>Status</th><th>Source</th></tr>")
            for i in rows:
                h.append(f'<tr><td><b>{e(i["title"]["en"])}</b>{local(i["title"])}<div class="mute">{e(i["why"]["en"])}</div></td><td class="tag {i["status"]}">{STATUS[i["status"]]}</td><td class="tag {i["readiness"]}">{READY[i["readiness"]]}</td><td>{srcs(i["sources"])}</td></tr>')
            h.append("</table>")
            if group == "document" and w["level"] not in REGISTRATIONS:
                h.append('<p class="mute">Documents must be self-attested before upload. ' + srcs(["DLIC-3"]).replace('<a href="#DLIC-3">', "<span>").replace("</a>", "</span>") + "</p>")
    f = p["draft_form"]
    if f:
        h.append(f'<h2>Draft application: Form {f["form"]}</h2><div class="mock"><b>{e(f["status"])}</b><p>To: {e(f["addressed_to"])}</p><table>' + "".join(f'<tr><td>{e(r["field"])}</td><td{" class=blank" if r["blank"] else ""}>{e(r["value"])}</td></tr>' for r in f["rows"]) + f'</table><p class="mute">Fields in red need the applicant. The form numbering follows Schedule 2; only the relevant fields are shown. {srcs(f["sources"])}</p></div>')
    l = p["clarification_letter"]
    if l:
        h.append(f'<h2>Clarification letter</h2><div class="mock"><b>{e(l["status"])}</b><p>To: {e(l["to"])}</p><p>Subject: {e(l["subject"])}</p><p>Our details:</p><ul>' + "".join(f'<li>{e(x["label"])}: {e(x["value"])}</li>' for x in l["facts"]) + "</ul><p>Please clarify:</p><ol>" + "".join(f'<li>{e(q["text"])} {srcs(q["sources"])}</li>' for q in l["questions"]) + f'</ol><p>{e(l["from"])}<br>{e(l["business"])}</p><p class="mute">{e(l["helpdesk"])}</p></div>')
    if p["documents_read"]:
        h.append("<h2>Documents read</h2><table><tr><th>File</th><th>Read as</th><th>Result</th></tr>" + "".join(f'<tr><td>{e(x["file"])}</td><td>{e((x["type"] or "not recognised").replace("_", " "))}</td><td>{"Readable" if x["readable"] else "Not readable: " + e(", ".join(x["issues"] or []).replace("_", " "))}</td></tr>' for x in p["documents_read"]) + "</table>")
    h.append("<h2>Official sources</h2><table>" + "".join(f'<tr id="{e(c["id"])}"><td class="tag">{e(c["id"])}</td><td>{e(c["document"])}, {e(c["locator"])}<br>“{e(c["quote"])}”<br>{"".join(e(" | ".join(r)) + "<br>" for r in c["table_rows"])}<a href="{e(c["url"])}" rel="noreferrer">Open the official document</a></td></tr>' for c in p["sources"]) + "</table>")
    a = p["audit"]
    h.append(f'<h2>Audit</h2><p class="mute">{a["events"]} logged events. Hash chain {"intact" if a["chain_valid"] else "BROKEN"}. Last hash {e(a["last_hash"])}</p></div><script src="/static/print.js"></script></body></html>')
    return "".join(h)


def _range(o):
    a, b = o["from"], o["to"]
    edge = {REG_MAX + 1: inr(REG_MAX), STATE_MAX + 1: inr(STATE_MAX)}
    if b is None:
        return f"Above {edge.get(a, inr(a))}" if a > 0 else "Any"
    return f"Up to {inr(b)}" if a <= 1 else f"Above {edge.get(a, inr(a))} up to {inr(b)}"
