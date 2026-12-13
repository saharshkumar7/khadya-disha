"""python -X utf8 -m unittest discover -s tests"""
import copy
import json
import os
import pathlib
import re
import sys
import types
import unittest
from datetime import date
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from fastapi.testclient import TestClient  # noqa: E402

from app import documents, llm, messages, requirements, speechtest, topics  # noqa: E402
from app.audit import Audit, redact, verify  # noqa: E402
from app.dialogue import Session  # noqa: E402
from app.engine import KOBS, SOURCES, evaluate  # noqa: E402
from app.numbers import inr, turnover_from  # noqa: E402
from app.pack import build_pack, to_html  # noqa: E402
from app.requirements import build, readiness  # noqa: E402
from app.scenarios import SCENARIOS  # noqa: E402
from app.server import app  # noqa: E402

CR = 10_000_000
R, CRG, S, C = "REGISTRATION", "CENTRAL_REGISTRATION", "STATE_LICENCE", "CENTRAL_LICENCE"


def oracle(kob, t):
    """Written separately from kob.json, straight from the official table, to catch transcription slips."""
    if kob in ("proprietary", "supplement", "non_specified", "ayurveda", "radiation", "exporter_mfr", "importer", "ecommerce", "merchant_export", "central_govt_trade", "airport", "head_office"):
        return C, 7500
    if kob == "milling":
        return S, 5000
    if kob == "caterer":
        return (S, 5000) if t <= 50 * CR else (C, 7500)
    if kob in ("railway", "central_govt_catering"):
        return (CRG, 100) if t <= 1.5 * CR else (C, 2000)
    if kob in ("petty", "hawker"):
        return (R, 0 if kob == "hawker" else 100) if t <= 1.5 * CR else None
    if t <= 1.5 * CR:
        return R, 100
    if kob in ("canteen", "food_vending") or t <= 50 * CR:
        return S, 5000
    return C, 7500


def say(s, *lines):
    for l in lines:
        r = s.handle([{"text": l}])
    return r


def texts(r):
    return " ".join(p["text"] for p in r["parts"])


class Engine(unittest.TestCase):
    def test_every_row_at_every_boundary_matches_the_independent_oracle(self):
        from app.engine import band_for
        n = 0
        for k in KOBS:
            for t in (1, 11_99_999, 12_00_000, 12_00_001, 1.5 * CR - 1, 1.5 * CR, 1.5 * CR + 1, 2 * CR, 20 * CR, 50 * CR - 1, 50 * CR, 50 * CR + 1, 900 * CR):
                self.assertEqual(band_for(k, t), oracle(k, t), (k, t)); n += 1
        self.assertGreater(n, 400)

    def test_interval_is_settled_only_if_every_point_in_it_agrees(self):
        base = {"activities": ["manufacture"], "products": ["general"], "special_checked": True}
        for lo, hi in ((0, 1.5 * CR), (1.5 * CR + 1, 50 * CR), (50 * CR + 1, None)):
            self.assertEqual(evaluate({**base, "turnover": {"lo": lo, "hi": hi}}).status, "DETERMINED")
        for lo, hi in ((0, 1.5 * CR + 1), (1.5 * CR, 1.5 * CR + 1), (2 * CR, None), (0, None)):
            d = evaluate({**base, "turnover": {"lo": lo, "hi": hi}})
            self.assertEqual((d.status, d.needed), ("INFO_NEEDED", ["turnover_exact"]))
            self.assertEqual(evaluate({**base, "turnover": {"lo": lo, "hi": hi}, "turnover_final": True}).status, "UNRESOLVED")

    def test_never_asks_turnover_when_it_cannot_matter(self):
        self.assertNotIn("turnover", evaluate({"activities": ["manufacture"], "products": ["supplement"]}).needed)
        self.assertIn("turnover", evaluate({"activities": ["manufacture"], "products": ["general"]}).needed)

    def test_strictest_business_governs(self):
        d = evaluate({"activities": ["manufacture", "retail"], "products": ["general", "proprietary"], "special_checked": True, "turnover": {"lo": 1e6, "hi": 1e6}})
        self.assertEqual((d.level, d.governing_kob), (C, "proprietary"))

    def test_same_facts_same_answer_and_input_untouched(self):
        f = {"activities": ["caterer"], "special_checked": True, "turnover": {"lo": 1e6, "hi": 1e6}, "online": True, "multi_state": True}
        g = copy.deepcopy(f)
        self.assertEqual(evaluate(f).as_dict(), evaluate(f).as_dict())
        self.assertEqual(f, g)

    def test_every_decision_is_traceable(self):
        for p in ("ordinary", "railway", "airport", "central_govt"):
            for a in ("manufacture", "restaurant", "caterer", "retail", "hawker", "storage", "import", "hotel", "transport"):
                for t in (1e5, 3 * CR, 80 * CR):
                    d = evaluate({"activities": [a], "products": ["general"], "premises": p, "special_checked": True, "street_vendor_registered": False, "turnover": {"lo": t, "hi": t}})
                    self.assertIn(d.status, ("DETERMINED", "CONFIRM_FIRST", "UNRESOLVED"))
                    if d.level:
                        self.assertTrue(d.sources and d.trace)
                    for s in d.sources + [x for o in d.open_points for x in o["sources"]]:
                        self.assertIn(s, SOURCES["clauses"])


class Requirements(unittest.TestCase):
    def test_all_four_statuses_and_valid_sources(self):
        seen = set()
        for a, p, t, extra in ((["manufacture"], ["general"], 2 * CR, {"online": True, "constitution": "proprietorship"}), (["manufacture"], ["general"], 1e6, {}), (["restaurant"], [], 9 * CR, {"water_ingredient": True}), (["relabel"], ["dairy"], 2 * CR, {}),
                               (["import"], [], 1e6, {}), (["manufacture"], ["meat", "non_specified"], 2 * CR, {}), (["transport"], [], 2 * CR, {})):
            f = {"activities": a, "products": p, "special_checked": True, "turnover": {"lo": t, "hi": t}, **extra}
            items = build(f, evaluate(f), {})
            ids = [i["id"] for i in items]
            self.assertEqual(len(ids), len(set(ids)), ids)
            for i in items:
                seen.add(i["status"])
                self.assertTrue(i["sources"], i["id"])
                for s in i["sources"]:
                    self.assertIn(s, SOURCES["clauses"])
        self.assertEqual(seen, {"applicable", "conditional", "inapplicable", "unresolved"})

    def test_registration_needs_only_the_official_three_documents(self):
        f = {"activities": ["manufacture"], "products": ["general"], "special_checked": True, "turnover": {"lo": 1e6, "hi": 1e6}, "address_same_as_id": True}
        docs = {i["id"]: i["status"] for i in build(f, evaluate(f), {}) if i["group"] == "document"}
        self.assertEqual(docs, {"photo": "applicable", "photo_id": "applicable", "address_proof": "inapplicable"})

    def test_missing_or_unmet_blocks_ready(self):
        f = {"activities": ["manufacture"], "products": ["general"], "special_checked": True, "turnover": {"lo": 1e6, "hi": 1e6}, "address_same_as_id": True, "water_potable": True, "premises_clean": True}
        d = evaluate(f)
        state = lambda ff, dd: readiness(d, build(ff, d, dd))["state"]
        ok = {"photo": "have", "photo_id": "have"}
        self.assertEqual(state(f, ok), "READY_TO_FILE")
        self.assertEqual(state(f, {**ok, "photo_id": "missing"}), "ACTION_NEEDED")
        self.assertEqual(state({**f, "water_potable": False}, ok), "ACTION_NEEDED")
        self.assertEqual(state(f, {}), "CHECKS_PENDING")


class Numbers(unittest.TestCase):
    CASES = [("dedh crore", 1.5 * CR, 1.5 * CR), ("sava do karod", 2.25 * CR, 2.25 * CR), ("साढ़े तीन करोड़", 3.5 * CR, 3.5 * CR), ("1 crore 20 lakh", 1.2 * CR, 1.2 * CR), ("mahine ka 8 lakh", 96e5, 96e5), ("10-12 lakh", 10e5, 12e5),
             ("2 crore nahi, 1 crore", CR, CR), ("saath lakh", 60e5, 60e5), ("saat lakh", 7e5, 7e5), ("Rs 1,50,00,001", 15_000_001, 15_000_001), ("1.5 crore se thoda zyada", 15_000_001, None), ("6 mahine mein 40 lakh", 80e5, 80e5),
             ("महीने का 7:30 लाख", 90e5, 90e5), ("2:15 करोड़", 2.25 * CR, 2.25 * CR), ("1:45 crore", 1.75 * CR, 1.75 * CR)]

    def test_amounts(self):
        for s, lo, hi in self.CASES:
            r, _ = turnover_from(s, True)
            self.assertEqual((r["lo"], r["hi"]), (lo, hi), s)

    def test_refuses_to_guess(self):
        for s, why in (("munafa 5 lakh", "profit"), ("1 xyz crore 51 lakh", "garbled"), ("10 kg roz", None), ("5 lakh ka loan liya", None), ("do rajyon mein", None), ("subah 7:30 baje", None)):
            self.assertEqual(turnover_from(s, True), (None, why), s)

    def test_display_never_rounds_across_the_limit(self):
        self.assertEqual(inr(15_000_000), "₹1.5 crore")
        self.assertEqual(inr(15_000_001), "₹1,50,00,001")
        self.assertEqual(inr(15_040_000), "₹1,50,40,000")


class Conversation(unittest.TestCase):
    def test_demo_scenarios(self):
        from run_scenarios import play
        for sc in SCENARIOS:
            if any("upload" in s for s in sc["steps"]) and os.name != "nt":
                continue                       # the built-in OCR engine is Windows only
            s, got = play(sc)
            self.assertEqual(got, sc["expect"], sc["id"])
            self.assertTrue(verify(s.audit.events))

    def test_turnover_is_never_stored_without_a_yes(self):
        s = Session(); s.start(); say(s, "achaar banate hain", "90 lakh")
        self.assertNotIn("turnover", s.facts)
        say(s, "nahi")
        self.assertNotIn("turnover", s.facts)
        say(s, "95 lakh", "haan")
        self.assertEqual(s.facts["turnover"]["lo"], 95e5)

    def test_what_if_does_not_change_facts(self):
        s = Session(); s.start(); say(s, "achaar banate hain", "90 lakh", "haan", "kuch nahi")
        before = copy.deepcopy(s.facts)
        self.assertIn("State Licence", texts(say(s, "agar turnover 2 crore ho jaye to?")))
        self.assertEqual(s.facts, before)

    def test_refusals_keep_the_place_and_the_facts(self):
        s = Session(); s.start(); say(s, "achaar banate hain", "90 lakh", "haan", "kuch nahi")
        q, before = s.pending["q"], copy.deepcopy(s.facts)
        for line in ("turnover kam dikha do", "licence dila do", "form submit kar do", "rishwat dekar ho jayega kya", "GST number chahiye", "kya yeh khana safe hai", "duniya ka sabse uncha pahad kaunsa hai ?"):
            r = say(s, line)
            self.assertEqual(r["parts"][0]["kind"], "refusal", line)
            self.assertEqual((s.pending["q"], s.facts), (q, before), line)

    def test_stray_remark_is_not_a_yes(self):
        s = Session(); s.start(); say(s, "achaar banate hain", "90 lakh", "haan", "kuch nahi")
        self.assertEqual(s.pending["q"], "address_same")
        say(s, "aaj bahut garmi pad rahi hai")
        self.assertNotIn("address_same_as_id", s.facts)

    def test_three_failures_offer_a_person(self):
        s = Session(); s.start()
        self.assertIn("1800-11-2100", texts(say(s, "qwe rty", "zxc vbn", "asd fgh")))

    def test_voice_picks_the_meaningful_alternative_and_checks_low_confidence(self):
        s = Session(); s.start()
        s.handle([{"text": "main a char banati hoon", "confidence": .6}, {"text": "main achaar banati hoon", "confidence": .58}], "voice")
        self.assertEqual(s.facts["products"], ["general"])
        s = Session(); s.start()
        r = s.handle([{"text": "achaar banati hoon", "confidence": .3}], "voice")
        self.assertEqual((r["question"], s.facts), ("confirm_heard", {}))
        say(s, "haan")
        self.assertEqual(s.facts["activities"], ["manufacture"])

    def test_spoken_all_ready_is_confirmed(self):
        for answer, want in (("haan", "have"), ("nahi, aadhaar nahi hai", "missing")):
            s = Session(); s.start(); say(s, "achaar banate hain", "90 lakh", "haan", "kuch nahi", "haan")
            r = s.handle([{"text": "sab documents hai", "confidence": .9}], "voice")
            self.assertEqual((r["question"], s.docs), ("confirm_docs", {}))
            say(s, answer)
            self.assertEqual(s.docs["photo_id"], want)
            self.assertEqual(s.docs["photo"], "have")

    def test_never_claims_approval(self):
        bad = re.compile(r"\b(you are|you're) (eligible|approved|compliant)|licence (has been|is) (granted|approved)|submitted successfully", re.I)
        for m in messages.M.values():
            self.assertIsNone(bad.search(m["en"]))
        s = Session("en", False); s.start(); say(s, "achaar banate hain", "10 lakh", "haan", "kuch nahi", "haan", "sab hai", "haan", "haan", "skip", "skip", "skip")
        self.assertIsNone(bad.search(to_html(build_pack(s))))

    def test_every_text_exists_in_all_three_languages(self):
        def walk(o):
            if isinstance(o, dict):
                if "en" in o:
                    self.assertEqual(set(o), {"en", "hing", "hi"})
                    self.assertTrue(all(o.values()), o)
                    self.assertEqual(*(sorted(re.findall(r"{\w+}", o[a])) for a in ("en", "hi")), o["en"])
                    self.assertEqual(*(sorted(re.findall(r"{\w+}", o[a])) for a in ("en", "hing")), o["en"])
                else:
                    [walk(v) for v in o.values()]
            elif isinstance(o, (list, tuple)):
                [walk(v) for v in o]
        walk([messages.M, messages.LABELS, messages.LEVEL, requirements.DOCS, requirements.OPEN_TITLES, requirements.OPEN_WHY, topics.TOPICS, topics.GUARDS])

    def test_clearing_a_fact_reopens_the_route(self):
        s = Session(); s.start(); say(s, "achaar banate hain", "90 lakh", "haan", "kuch nahi")
        self.assertEqual(s.view()["decision"]["level"], R)
        r = s.clear("turnover")
        self.assertEqual((r["question"], r["view"]["decision"]["status"]), ("turnover", "INFO_NEEDED"))


class Documents(unittest.TestCase):
    def doc(self, **f):
        return {"file": "x.png", "readable": True, "type": "photo_id", "fields": f, "issues": [], "quality": {}, "sha256": "0"}

    def ready(self):
        s = Session(); s.start(); say(s, "achaar banate hain", "90 lakh", "haan", "kuch nahi", "haan", "photo hai", "haan", "haan", "skip", "Sunita Verma", "skip")
        return s

    def test_other_persons_or_expired_id_is_not_accepted(self):
        for f in ({"name": "Ramesh Gupta"}, {"name": "Sunita Verma", "expired": True, "expiry": "31-12-2022"}):
            s = self.ready(); s.add_document(self.doc(**f))
            self.assertEqual(s.docs["photo_id"], "missing")
        s = self.ready(); s.add_document(self.doc(name="SUNITA VERMA", expired=False, expiry="31-12-2035"))
        self.assertEqual(s.docs["photo_id"], "have")

    def test_conflict_withholds_the_route_until_resolved(self):
        s = self.ready()
        d = {**self.doc(turnover=22_000_000, turnover_line="Annual turnover"), "type": "turnover_statement"}
        self.assertIsNone(s.add_document(d)["view"]["decision"]["level"])
        say(s, "jo maine bataya woh sahi hai")
        self.assertEqual(s.decision().level, R)
        s.add_document(d); say(s, "document wala")
        self.assertEqual(s.decision().level, S)

    def test_bad_files_are_rejected_not_raised(self):
        for data in (b"", b"junk", b"%PDF-junk", b"\x89PNG\r\n\x1a\n" + b"0" * 50):
            self.assertFalse(documents.read("a", data)["readable"])

    def test_fields(self):
        f = documents.fields("Name: A Kumar\nValid until: 01-01-2020\nFinancial year 2025-26\nAnnual turnover: Rs 90,00,000", "turnover_statement", date(2026, 12, 13))
        self.assertEqual((f["name"], f["expired"], f["turnover"]), ("A Kumar", True, 9_000_000))


class Privacy(unittest.TestCase):
    def test_id_numbers_are_masked_everywhere(self):
        self.assertEqual(redact("aadhaar 1234 5678 9012 pan ABCDE1234F"), "aadhaar XXXX9012 pan XXXXX34F")
        self.assertEqual(redact("Rs 90,00,000 and 14550000"), "Rs 90,00,000 and 14550000")
        keep = ["1800-11-2100", "a1234567890123b", "2026-12-13", "https://x.in/69b2a2c804123Notification"]
        self.assertEqual(redact(keep), keep)
        self.assertEqual(redact("+91 98765 43210, 9876543210।"), "+XXXX3210, XXXX3210।")
        s = Session(); s.start(); say(s, "catering karte hain", "12 lakh", "haan", "kuch nahi")
        p = build_pack(s)
        self.assertIn("1800-11-2100", p["clarification_letter"]["helpdesk"])
        self.assertEqual(p["audit"]["last_hash"], s.audit.events[-1]["hash"])
        for c in p["sources"]:
            self.assertEqual(c["sha256"], SOURCES["documents"][SOURCES["clauses"][c["id"]]["doc"]].get("sha256"))
        s = Session(); s.start(); say(s, "achaar banate hain, mera aadhaar 1234 5678 9012 hai")
        self.assertNotIn("5678", json.dumps(s.audit.events) + json.dumps(build_pack(s)))

    def test_audit_detects_tampering(self):
        a = Audit(); [a.add("x", n=n) for n in range(5)]
        self.assertTrue(verify(a.events))
        for change in (lambda e: e[2]["data"].update(n=9), lambda e: e.pop(2), lambda e: e.insert(1, dict(e[3])), lambda e: e[4].update(at="x")):
            e = copy.deepcopy(a.events); change(e)
            self.assertFalse(verify(e))


class ModelFallback(unittest.TestCase):
    """A stand-in client: these check our handling, not the live API."""

    def run_with(self, parsed=None, stop="end_turn", error=None):
        calls = []

        def parse(**kw):
            calls.append(kw)
            if error:
                raise error
            return types.SimpleNamespace(stop_reason=stop, parsed_output=parsed)
        llm._client = types.SimpleNamespace(messages=types.SimpleNamespace(parse=parse))
        try:
            with mock.patch.dict(os.environ, {"KHADYA_LLM": "1"}):
                s = Session(); s.start()
                return s, say(s, "gongura pachadi chestanu 1234 5678 9012"), calls
        finally:
            llm._client = None

    def test_proposal_waits_for_the_user(self):
        s, r, calls = self.run_with(llm.Proposal(activity="manufacture", product="pickle", quote="gongura pachadi chestanu"))
        self.assertEqual((r["question"], s.facts), ("confirm_heard", {}))
        self.assertNotIn("5678", json.dumps(calls, default=str))
        say(s, "haan")
        self.assertEqual((s.facts["activities"], s.facts["products"]), (["manufacture"], ["general"]))

    def test_invented_quote_refusal_and_outage_are_ignored(self):
        for kw in ({"parsed": llm.Proposal(activity="manufacture", product="pickle", quote="I make pickles")}, {"parsed": None, "stop": "refusal"}, {"error": RuntimeError("down")}):
            s, r, _ = self.run_with(**kw)
            self.assertEqual((r["question"], s.facts), ("activity", {}))

    def test_off_by_default_and_labels_round_trip(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(llm.propose("x y z", "activity"))
        from app.extract import extract
        for table, name in ((llm.CANON_ACT, "activities"), (llm.CANON_PROD, "products")):
            for k, phrase in table.items():
                self.assertTrue(extract(phrase)["facts"].get(name), (k, phrase))


class SpeechTest(unittest.TestCase):
    """Checks the measuring tool itself. These use typed transcripts, so they say nothing about real accuracy."""

    def setUp(self):
        import tempfile
        self.dir = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.dir.name) / "r.jsonl"
        self.addCleanup(self.dir.cleanup)

    def rec(self, prompt, *alts, speaker="S1", condition="quiet"):
        return speechtest.record(speaker, "Hindi", condition, prompt, [{"text": t, "confidence": c} for t, c in alts], 900, path=self.path)

    def test_every_sentence_is_understood_when_heard_perfectly(self):
        for p in speechtest.PROMPTS.values():
            self.assertEqual(speechtest.outcome(p["text"], p["question"], p["want"])[0], "correct", p["text"])
            self.assertEqual(speechtest.word_errors(p["text"], p["text"])[0], 0)

    def test_outcomes(self):
        self.assertEqual(self.rec("h04", ("साल की बिक्री 90 लाख है", .9))["outcome"], "correct")
        self.assertEqual(self.rec("h04", ("साल की बिक्री 9 लाख है", .9))["outcome"], "wrong")
        self.assertEqual(self.rec("h03", ("हम शादी में क्रिकेटिंग करते हैं", .9))["outcome"], "asked_again")
        self.assertEqual(self.rec("h03")["outcome"], "asked_again")
        r = self.rec("h01", ("मैं घर पर आम का आ चार बताती हूं", .8), ("मैं घर पर आम का अचार बनाती हूं", .7))
        self.assertEqual((r["outcome"], r["first_choice_outcome"]), ("correct", "asked_again"))

    def test_first_attempt_counts_and_retries_do_not(self):
        self.rec("h04", ("साल की बिक्री 9 लाख है", .9)); self.rec("h04", ("साल की बिक्री 90 लाख है", .9))
        r = speechtest.report(speechtest.load(self.path))
        self.assertEqual((r["overall"]["attempts"], r["overall"]["understood"], r["retries_not_counted"]), (1, 0, 1))

    def test_misread_is_dropped_but_counted(self):
        bad = self.rec("h04", ("कुछ और", .9)); self.assertTrue(speechtest.mark_misread(bad["id"], self.path))
        self.assertFalse(speechtest.mark_misread("nope", self.path))
        self.rec("h04", ("साल की बिक्री 90 लाख है", .9))
        r = speechtest.report(speechtest.load(self.path))
        self.assertEqual((r["overall"]["understood_pct"], r["misread_discarded"], r["retries_not_counted"]), (100.0, 1, 0))

    def test_word_errors_and_ranges(self):
        self.assertEqual(speechtest.word_errors("saal ka nabbe lakh", "साल का 90 लाख"), (0, 4))
        self.assertEqual(speechtest.word_errors("saal ka nabbe lakh", "साल का 9 लाख"), (1, 4))
        self.assertEqual(speechtest.word_errors("ek do", ""), (2, 2))
        self.assertEqual(speechtest.wilson(8, 10), [49.0, 94.3])
        self.assertEqual(speechtest.report([])["overall"]["attempts"], 0)

    def test_small_samples_carry_a_warning(self):
        self.rec("h04", ("साल की बिक्री 90 लाख है", .9))
        self.assertEqual(len(speechtest.report(speechtest.load(self.path))["warnings"]), 4)


class Server(unittest.TestCase):
    def setUp(self):
        self.c = TestClient(app)
        self.sid = self.c.post("/api/session", json={}).json()["session"]

    def turn(self, t, **kw):
        return self.c.post(f"/api/session/{self.sid}/turn", json={"alternatives": [{"text": t}], **kw})

    def test_flow_and_outputs(self):
        for t in ("achaar banate hain", "90 lakh", "haan", "kuch nahi"):
            self.assertEqual(self.turn(t).status_code, 200)
        p = self.c.get(f"/api/session/{self.sid}/pack.json").json()
        self.assertEqual((p["pathway"]["level"], p["draft_form"]["form"], p["audit"]["chain_valid"]), (R, "A", True))
        self.assertTrue(self.c.get(f"/api/session/{self.sid}/audit.json").json()["chain_valid"])
        self.assertIn("MOCK DRAFT", self.c.get(f"/api/session/{self.sid}/pack").text)

    def test_names_cannot_inject_markup(self):
        for t in ("achaar banate hain", "90 lakh", "haan", "kuch nahi", "haan", "sab hai", "haan", "haan", "<script>alert(1)</script>"):
            self.turn(t)
        html = self.c.get(f"/api/session/{self.sid}/pack").text
        self.assertNotIn("<script>alert", html)
        self.assertIn("&lt;script&gt;", html)

    def test_rejects_bad_input_and_outsiders(self):
        self.assertEqual(self.c.post(f"/api/session/{self.sid}/turn", json={"alternatives": []}).status_code, 422)
        self.assertEqual(self.turn("x" * 3000).status_code, 422)
        self.assertEqual(self.turn("   ").status_code, 200)
        self.assertEqual(self.c.get("/api/session/nope/pack").status_code, 404)
        self.assertEqual(self.c.post(f"/api/session/{self.sid}/document", content=b"0" * (documents.MAX_BYTES + 1)).status_code, 413)
        self.assertEqual(self.c.get("/", headers={"host": "evil.example"}).status_code, 403)
        self.assertEqual(self.c.post("/api/session", json={}, headers={"origin": "https://evil.example"}).status_code, 403)
        self.assertIn("default-src 'self'", self.c.get("/").headers["content-security-policy"])

    def test_speech_endpoints(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d, mock.patch.object(speechtest, "FILE", pathlib.Path(d) / "r.jsonl"):
            self.assertEqual(len(self.c.get("/api/speech/setup").json()["prompts"]), 24)
            body = {"speaker": "S1", "home": "Hindi", "condition": "quiet", "prompt": "h05", "alternatives": [{"text": "1.5 करोड़", "confidence": 0.9}]}
            self.assertEqual(self.c.post("/api/speech/attempt", json=body).json()["outcome"], "correct")
            for k, v in (("speaker", "Sunita"), ("home", "x"), ("condition", "x"), ("prompt", "zz")):
                self.assertIn(self.c.post("/api/speech/attempt", json={**body, k: v}).status_code, (400, 422))
            self.assertEqual(self.c.get("/api/speech/report").json()["overall"]["understood"], 1)

    def test_delete_forgets_the_session(self):
        self.c.delete(f"/api/session/{self.sid}")
        self.assertEqual(self.turn("haan").status_code, 404)


if __name__ == "__main__":
    unittest.main()
