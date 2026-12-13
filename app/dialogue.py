"""Conversation state machine. Extraction proposes, the user confirms, the engine decides."""
from __future__ import annotations

import re
import secrets
import time

from . import engine, llm
from .audit import Audit
from .engine import evaluate
from .extract import L_ACT, L_PRODUCT, L_SPECIAL, extract
from .messages import LABELS, LEVEL, M, amount, fill, join
from .numbers import inr
from .requirements import DOCS, OPEN_WHY, T, build, readiness
from .text import key, language_of, tokens
from .topics import GUARDS, TOPICS, find_guard, find_topic, is_question

IF = set("agar yadi if suppose maan maano अगर यदि मान".split())
CHANGE = set("ab now bhi also shuru started start change badal badla badli add instead actually asal galti sorry correct plus saath अब भी शुरू बदल बदला बदली असल गलती साथ aur और and".split())
NOT_PRODUCT = set("bazaar bazar market bechte bechta bechti sell mujhe mera meri mere hamara hamari licence license registration saal sale turnover ghar online unko logon customer customers main mein phir usko iska iske uska want need would kuch doosre dusre बाजार बेचते बेचता बेचती मुझे मेरा मेरी लाइसेंस रजिस्ट्रेशन फिर साल".split())
SKIP = {"skip", "स्किप", "baad", "बाद", "later", "chhodo", "छोडो"}
LISTS = ("activities", "products", "product_detail")
SPECIAL_KEYS = ("multi_state", "premises", "export", "online")


def C(say, en, hing, hi):
    return {"say": say, "label": T(en, hing, hi)}


def hi_units(s):
    return s.replace("crore", "करोड़").replace("lakh", "लाख")


YESNO = [C("haan", "Yes", "Haan", "हां"), C("nahi", "No", "Nahi", "नहीं")]
DK = C("pata nahi", "I don't know", "Pata nahi", "पता नहीं")
CHIPS = {
    "activity": [C("khud banate hain", "I make it", "Khud banate hain", "खुद बनाते हैं"), C("repack karte hain", "I repack it", "Repack karte hain", "रीपैक करते हैं"), C("dukaan hai", "Shop", "Dukaan", "दुकान"),
                 C("restaurant hai", "Restaurant", "Restaurant", "रेस्टोरेंट"), C("catering karte hain", "Catering", "Catering", "कैटरिंग"), C("tiffin service hai", "Tiffin/dhaba/stall", "Tiffin/dhaba/stall", "टिफिन/ढाबा/स्टॉल")],
    "product": [C("achaar banate hain", "Pickle", "Achaar", "अचार"), C("masala banate hain", "Spices", "Masala", "मसाला"), C("namkeen banate hain", "Namkeen", "Namkeen", "नमकीन"), C("paneer ghee banate hain", "Milk products", "Doodh ke product", "दूध के उत्पाद"),
                C("atta chakki hai", "Flour mill", "Atta chakki", "आटा चक्की"), C("health mix banate hain", "Health mix", "Health mix", "हेल्थ मिक्स")],
    "turnover": [C("saal ka 10 lakh", "₹10 lakh", "₹10 lakh", "₹10 लाख"), C("saal ka 90 lakh", "₹90 lakh", "₹90 lakh", "₹90 लाख"), C("saal ka 2 crore", "₹2 crore", "₹2 crore", "₹2 करोड़"), DK],
    "turnover_exact": [DK],
    "special": [C("kuch nahi", "None of these", "Kuch nahi", "कुछ नहीं"), C("online bechte hain", "Online selling", "Online bikri", "ऑनलाइन बिक्री"), C("do rajyon mein unit hai", "Units in 2+ states", "2+ rajyon mein unit", "2+ राज्यों में यूनिट"),
                C("export karte hain", "Export", "Export", "निर्यात"), C("import karte hain", "Import", "Import", "आयात"), C("railway station par hai", "Railway station", "Railway station", "रेलवे स्टेशन"),
                C("airport par hai", "Airport/seaport", "Airport/bandargah", "एयरपोर्ट/बंदरगाह"), C("kendra sarkar ke daftar mein hai", "Central govt site", "Kendra sarkar daftar", "केंद्र सरकार दफ्तर")],
    "constitution": [C("akele maalik", "Only me", "Akele", "अकेले"), C("partnership hai", "Partnership", "Partnership", "पार्टनरशिप"), C("company hai", "Company", "Company", "कंपनी")],
    "docs": [C("sab hai", "All ready", "Sab taiyaar", "सब तैयार"), C("kuch nahi", "None yet", "Abhi kuch nahi", "अभी कुछ नहीं")],
    "conflict_turnover": [C("document wala sahi hai", "The document", "Document wala", "दस्तावेज़ वाला"), C("jo maine bataya", "What I said", "Jo maine bataya", "जो मैंने बताया")],
}
for _q in ("business_name", "applicant_name", "address"):
    CHIPS[_q] = [C("skip", "Skip", "Skip", "छोड़ें")]
for _q in ("confirm_turnover", "doc_turnover", "confirm_heard", "confirm_docs"):
    CHIPS[_q] = YESNO
for _q in ("health_claim", "export_type", "street_vendor", "address_same", "water_ingredient", "groundwater", "residential", "water", "premises", "hotel_type"):
    CHIPS[_q] = YESNO + [DK]

# Words that make a longer sentence an answer to that question, rather than a stray remark.
ON_TOPIC = {
    "water": "paani pani पानी peene peena पीने drinking potable ro filter saaf साफ water", "premises": "saaf साफ jaali jali जाली clean net nets screen ganda गंदा safai सफाई kachra nali dhaka covered",
    "address_same": "wahi वही same alag अलग different pata पता address ek एक", "groundwater": "borewell बोरवेल nal नल zameen जमीन paani पानी supply water", "water_ingredient": "paani पानी padta पड़ता पडता daalte डालते milate मिलाते water dalta",
    "residential": "khulti खुलती khulta seedhe सीधे ghar घर andar अंदर entrance darwaza दरवाजा alag अलग separate opens", "street_vendor": "certificate सर्टिफिकेट card कार्ड registration रजिस्ट्रेशन vending nigam",
    "health_claim": "daava दावा claim claims packet पैकेट likhenge लिखेंगे immunity health सेहत likha", "export_type": "videshi विदेशी foreign indian standard sirf सिर्फ", "hotel_type": "kamre कमरे kamra rooms room rehne रहने khana खाना sirf",
    "confirm_turnover": "sahi सही theek ठीक right correct galat गलत wrong", "doc_turnover": "sahi सही theek ठीक right correct galat गलत wrong", "special": "nahi नहीं none not",
}
ON_TOPIC = {q: set(normalised.split()) for q, normalised in ON_TOPIC.items()}

BOOL_Q = {"street_vendor": "street_vendor_registered", "address_same": "address_same_as_id", "water_ingredient": "water_ingredient", "groundwater": "groundwater",
          "residential": "residential_access", "water": "water_potable", "premises": "premises_clean"}
UNMET = {("water", False): ("unmet_water", "water_potable"), ("premises", False): ("unmet_premises", "premises_clean"), ("residential", True): ("unmet_residential", "residential_access")}


class Session:
    def __init__(self, lang="hing", auto_lang=True):
        self.id = secrets.token_urlsafe(18)
        self.lang, self.auto_lang = lang, auto_lang
        self.facts, self.evidence, self.docs, self.doc_files = {}, {}, {}, []
        self.pending, self.fails, self.turn = None, 0, 0
        self.asked = set()
        self.audit, self.log, self.latency = Audit(), [], []
        self.announced = None          # the route the user was last told about
        self.last_level = None
        self.finished = False
        self.llm_calls = 0
        self.mode = "text"
        self.route_history = []
        self.touched = time.time()
        self.audit.add("session_started", lang=lang, rules_table="FoSCoS Kind of Business table, updated 01.04.2026")

    # ---------- public ----------
    def start(self):
        self.pending = {"q": "activity"}
        return self._reply([self._p("greet"), self._p("notice")], chips="product")

    def handle(self, alternatives, mode="text"):
        t0 = time.perf_counter()
        self.turn += 1
        alts = [(a["text"].strip()[:1000], float(a.get("confidence") or 0)) for a in alternatives if a.get("text", "").strip()][:5]
        if not alts:
            return self._reply([self._p("say_again")])
        text, conf, why = self._best(alts) if mode == "voice" else (*alts[0], "only")
        if self.auto_lang and mode != "tap" and (self.pending or {}).get("q") not in ("business_name", "applicant_name", "address"):
            self.lang = language_of(text) or self.lang
        self.mode = mode
        self.log.append({"who": "user", "text": text, "mode": mode})
        self.audit.add("utterance", turn=self.turn, mode=mode, text=text, confidence=conf, alternatives=len(alts), picked=why)
        q = (self.pending or {}).get("q") or ""
        if mode == "voice" and 0 < conf < 0.5 and not q.startswith("confirm") and self._signal(text) > 0:
            self.pending = {"q": "confirm_heard", "text": text, "back": self.pending}
            parts = [self._p("confirm_heard", text=f"“{text}”")]
        else:
            parts = self._process(text)
        r = self._reply(parts)
        r["heard"] = text
        r["latency_ms"] = round((time.perf_counter() - t0) * 1000, 2)
        self.latency.append(r["latency_ms"])
        return r

    # ---------- understanding ----------
    def _signal(self, text):
        q = (self.pending or {}).get("q")
        x = extract(text, q)
        s = len(x["facts"]) + len(x["docs"]) + (2 if x.get("turnover") else 0) + (1 if x["none"] or x["unknown"] else 0)
        if x["yes_no"] is not None and q in {*BOOL_Q, "confirm_turnover", "health_claim", "export_type", "hotel_type", "doc_turnover"}:
            s += 1
        return s

    def _best(self, alts):
        """Re-rank recogniser alternatives by how much usable meaning each one carries."""
        score, conf, neg_i, text = max((self._signal(t), c, -i, t) for i, (t, c) in enumerate(alts))
        return text, conf or alts[0][1], "first" if neg_i == 0 else f"re-ranked from position {1 - neg_i}"

    def _process(self, text):
        q = (self.pending or {}).get("q")
        toks = tokens(text)
        if q == "confirm_heard":
            held = self.pending
            yn = extract(text)["yes_no"]
            self.pending = held["back"]
            if yn is True:
                return self._process(held["text"])
            if yn is False and len(toks) <= 2:
                return [self._p("say_again")] + self._ask(repeat=True)
            return self._process(text)

        x = extract(text, q)
        if x["weak"] and x["yes_no"] is not None and q in ON_TOPIC and not ON_TOPIC[q] & set(toks):
            x["yes_no"] = None
        if q == "address_same" and not x["confused"]:         # "pata" is both "address" and "know"
            words = set(toks)
            if words & {"alag", "अलग", "different", "doosra", "दूसरा"}:
                x["yes_no"], x["unknown"] = False, False
            elif words & {"wahi", "वही", "same"}:
                x["yes_no"], x["unknown"] = not words & {"nahi", "नहीं", "not", "nahin"}, False
        if x["confused"] and not x["facts"] and not x.get("turnover"):
            self.audit.add("asked_to_repeat", text=text)
            return [self._p("try_tap")] + self._ask(repeat=True)
        freetext = q in ("business_name", "applicant_name", "address")
        guard = find_guard(toks)
        if guard == "other_service" and (x["facts"] or x.get("turnover") or q == "docs" or freetext):
            guard = None
        if guard == "safety" and x["facts"].get("products") and not is_question(toks):
            guard = None                      # "diabetes wali dawai jaisa mix banate hain" describes a product
        if guard:
            self.audit.add("refused", kind=guard, text=text)
            msg, src = GUARDS[guard]
            return [{"text": msg, "sources": src, "kind": "refusal"}] + self._ask(repeat=True)

        if IF & set(toks) and (x.get("turnover") or x["facts"]) and self.facts.get("activities"):
            return self._what_if(x)

        topic = find_topic(toks)
        asking = is_question(toks) or topic in ("fee_unpaid", "existing", "closure")
        if topic and asking and not x.get("turnover"):
            self.audit.add("question", topic=topic, text=text)
            new = self._merge(x) if not self.facts.get("activities") else []
            return self._answer(topic) + (self._after(new) if new else self._ask(repeat=True))

        if freetext:
            return self._free_text(q, text, toks, x)
        return self._answering(q, text, toks, x)

    def _answering(self, q, text, toks, x):
        yn = x["yes_no"]
        if q in ("confirm_turnover", "doc_turnover"):
            held = self.pending["value"]
            if x.get("turnover") and not (yn is True and abs(x["turnover"]["lo"] - held["lo"]) < 1):
                return self._money(x["turnover"])
            if yn is True:
                return self._set_turnover(held)
            if yn is False:
                self.pending = {"q": "turnover"}
                return [self._p("ask_turnover")]
        if q == "conflict_turnover":
            if x.get("turnover"):
                return self._money(x["turnover"])
            j = " ".join(toks)
            if re.search(r"document|दस्तावेज|डॉक्यूमेंट|kagaz|कागज|\bca\b|statement|paper", j) and yn is not False:
                return self._set_turnover(self.pending["doc"])
            if re.search(r"maine|मैंने|mera|मेरा|bataya|बताया|bola|बोला|\bi said\b|what i", j):
                return self._set_turnover(self.pending["said"])
            return [self._p("not_understood")] + self._ask(repeat=True)
        if x.get("turnover"):
            first = self._merge(x)
            u = self._understood(first)
            return ([u] if u else []) + self._money(x["turnover"])
        if x["money_problem"] == "garbled":
            return [self._p("garbled_amount")]
        if q in ("turnover", "turnover_exact"):
            if x["money_problem"] == "profit":
                return [self._p("profit_not_sales")]
            if x["unknown"]:
                if q == "turnover":
                    self._set("turnover", {"lo": 0, "hi": None, "unknown": True}, "speech", text)
                self._set("turnover_final", True, "speech", text)
                return self._after(["turnover"])
            if len(toks) <= 3 and any(t.replace(".", "").isdigit() for t in toks):
                return [self._p("need_unit")]

        if q == "confirm_docs":
            held = self.pending
            self.pending = {"q": "docs"}
            if yn is True and not any(v == "missing" for v in x["docs"].values()):
                return self._doc_answer(held["found"], held["text"])
            if x["docs"]:
                return self._doc_answer({**held["found"], **x["docs"]}, text)
            return self._ask(repeat=True)
        if q == "docs" and x["docs"]:
            # In noise the end of "sab hai, bas layout plan nahi" is easily lost, so a spoken "all" is checked.
            if self.mode == "voice" and x["docs"] == {"__all__": "have"}:
                self.pending = {"q": "confirm_docs", "found": x["docs"], "text": text}
                return [self._p("confirm_docs")]
            return self._doc_answer(x["docs"], text)
        if q == "special":
            got = self._merge(x, only=SPECIAL_KEYS + ("activities",))
            if got or x["none"] or x["negated"].get("activities") or any(k in x["facts"] for k in SPECIAL_KEYS) or yn is False:
                self._set("special_checked", True, "speech", text)
                return self._after(got or ["special_checked"])
            if x["sells_elsewhere"]:
                return [self._p("sells_elsewhere", sources=["KOB-head_office"])]
            if yn is True:
                return [self._p("which_special")]
            return [self._p("not_understood")] + self._ask(repeat=True)
        if q == "health_claim":
            if x["facts"].get("products") and "unclear_health" not in x["facts"]["products"]:
                self._set("products", x["facts"]["products"], "speech", text)
                self._set("health_asked", True, "speech", text)
                return self._after(["product_detail"])
            if yn is not None or x["unknown"]:
                self._set("health_asked", True, "speech", text)
                if yn is False and not x["unknown"]:
                    rest = [p for p in self.facts["products"] if p != "unclear_health"]
                    self._set("products", sorted(set(rest + ["general"])), "speech", text)
                return self._after([])
        if q == "export_type" and (yn is not None or x["unknown"]):
            self._set("export", "unsure" if x["unknown"] else "foreign_only" if yn else "indian_standard", "speech", text)
            return self._after([])
        if q == "hotel_type" and (yn is not None or x["facts"].get("activities")) and not x["unknown"]:
            acts = [a for a in self.facts["activities"] if a != "hotel_ambiguous"]
            self._set("activities", sorted(set(acts + (["hotel"] if yn is True and "restaurant" not in x["facts"].get("activities", []) else ["restaurant"]))), "speech", text)
            return self._after(["activities"])
        if q in BOOL_Q and not (x["facts"].get("activities") and x["facts"].get("products")):
            f = BOOL_Q[q]
            v = None if x["unknown"] else x["facts"].get(f, yn)
            if v in (True, False):
                self._set(f, v, "speech", text)
                note = UNMET.get((q, v))
                if note and note[0] == "unmet_premises" and self._item_sources("premises_clean")[0].startswith("REG-S4P1A"):
                    note = ("unmet_premises_open", note[1])
                warn = [self._p(note[0], sources=self._item_sources(note[1]), kind="warning")] if note else []
                return warn + self._after([])
            if x["unknown"]:
                self.asked.add(q)
                return self._after([])
        if q == "constitution" and "constitution" in x["facts"]:
            self._set("constitution", x["facts"]["constitution"], "speech", text)
            return self._after(["constitution"])

        got = self._merge(x)
        if got:
            odd = self._unheard(toks) if {"products", "activities"} & set(got) else None
            if odd:
                self.audit.add("word_not_recognised", word=odd)
            return ([self._p("unheard", word=odd, kind="warning")] if odd else []) + self._after(got)
        if x["docs"] and self._docs_needed():
            return self._doc_answer(x["docs"], text)
        if is_question(toks) and (len(toks) > 2 or "?" in toks):
            self.audit.add("question_not_covered", text=text)
            return [self._p("not_in_pack", sources=["WEB-help"], kind="refusal")] + self._ask(repeat=True)

        proposal = llm.propose(text, q)
        if proposal:
            self.llm_calls += 1
            self.audit.add("model_proposal", model=proposal["model"], facts=proposal["facts"], note="held until the user confirms")
            self.pending = {"q": "confirm_heard", "text": proposal["canonical"], "back": self.pending}
            return [self._p("confirm_heard", text=f"“{proposal['canonical']}”")]
        self.fails += 1
        self.audit.add("not_understood", text=text, count=self.fails)
        parts = [self._p("not_understood")]
        if self.fails >= 3:
            msg, src = GUARDS["human"]
            parts.append({"text": msg, "sources": src, "kind": "escalation"})
        elif self.fails == 2:
            parts.append(self._p("try_tap"))
        return parts + self._ask(repeat=True)

    @staticmethod
    def _unheard(toks):
        """'achaar aur protein powdr banate hain': say so when the second item of a list was not recognised."""
        known = {i for lex in (L_PRODUCT, L_ACT, L_SPECIAL) for s, e, _ in lex.find(toks) for i in range(s, e)}
        for i, t in enumerate(toks[:-1]):
            if t in {"aur", "and", "और"} and i - 1 in known and i + 1 not in known and i + 2 not in known | {len(toks)} and len(toks[i + 1]) >= 4 and toks[i + 1] not in NOT_PRODUCT:
                return toks[i + 1]
        return None

    # ---------- facts ----------
    def _set(self, name, value, source, quote):
        old = self.facts.get(name)
        if old == value:
            return False
        self.facts[name] = value
        self.evidence[name] = {"source": source, "quote": quote, "turn": self.turn}
        self.audit.add("fact_changed" if old is not None else "fact_set", fact=name, old=old, new=value, source=source, quote=quote)
        return True

    def _merge(self, x, only=None):
        """Apply extracted facts. Once the route is known, loose mentions need a change word or a full statement."""
        f, changed = x["facts"], []
        toks = set(x["tokens"])
        strong = bool(CHANGE & toks) or bool(f.get("products") and f.get("activities")) or bool(x["negated"].get("products"))
        quote = " ".join(x["tokens"])
        for name, v in f.items():
            if only and name not in only:
                continue
            if self.announced and name in LISTS and not strong:
                continue
            if name in LISTS:
                new = sorted(set(self.facts.get(name, [])) - set(x["negated"].get(name, [])) | set(v))
                if name == "activities" and {"restaurant", "hotel"} & set(new):
                    new = [a for a in new if a != "hotel_ambiguous"]
                if name == "products" and "supplement" in new:
                    new = [p for p in new if p != "unclear_health"]
                v = new
            if name == "export" and v == "yes" and self.facts.get("export") in ("foreign_only", "indian_standard", "unsure"):
                continue
            if self._set(name, v, "speech", x["evidence"].get(name, quote)):
                changed.append(name)
        for name in ("activities", "products"):
            gone = set(x["negated"].get(name, [])) & set(self.facts.get(name, []))
            if gone and not f.get(name) and (not only or name in only):
                left = [a for a in self.facts[name] if a not in gone]
                if left:
                    self._set(name, left, "speech", quote)
                else:
                    self._drop(name)
                changed.append(name)
        if self.facts.get("premises") in x["negated"].get("premises", []):
            self._set("premises", "ordinary", "speech", quote)
            changed.append("premises")
        if "packaged_water" in self.facts.get("product_detail", []):
            self.facts["packaged_water"] = True
        else:
            self.facts.pop("packaged_water", None)
        if self.facts.get("street_vendor_registered"):
            self.facts["is_street"] = True
        return changed

    def _drop(self, name):
        old = self.facts.pop(name, None)
        self.evidence.pop(name, None)
        for extra in {"products": ("product_detail", "health_asked", "packaged_water"), "turnover": ("turnover_final",), "activities": ("is_street",)}.get(name, ()):
            self.facts.pop(extra, None)
        self.audit.add("fact_removed", fact=name, old=old)

    def clear(self, name):
        if name not in self.facts:
            return self._reply([])
        self.turn += 1
        for n in (SPECIAL_KEYS + ("special_checked",)) if name in SPECIAL_KEYS else (name,):
            if n in self.facts:
                self._drop(n)
        self.asked -= {q for q, f in BOOL_Q.items() if f == name} | {name}
        self.finished = False
        self.pending = None
        return self._reply([self._p("cleared")] + self._route_parts() + self._ask())

    def _money(self, r):
        v = {"lo": r["lo"], "hi": r["hi"], "approx": r.get("approx", False), "quote": r.get("quote", ""), "source": "speech"}
        if v["approx"] and r.get("said") and r["period"] == "year":
            v["mid"] = r["said"]
        self.pending = {"q": "confirm_turnover", "value": v}
        if r["period"] != "year" and r.get("said") and not (r["period"] == "month" and not v["approx"] and abs(r["lo"] - r["said"] * 12) > 1):
            word = {"month": T("month", "mahine", "महीने"), "week": T("week", "hafte", "हफ्ते"), "day": T("day", "din", "दिन")}[r["period"]]
            s = inr(r["said"])
            return [self._p("confirm_turnover_month", said=T(s, s, hi_units(s)), period=word, amt=amount(v))]
        return [self._p("confirm_turnover", amt=amount(v))]

    def _set_turnover(self, v):
        self.facts.pop("turnover_final", None)
        self._set("turnover", {k: v[k] for k in ("lo", "hi", "approx", "mid") if k in v}, v.get("source", "speech"), v.get("quote", ""))
        self.evidence["turnover"] = {"source": v.get("source", "speech"), "quote": v.get("quote", ""), "turn": self.turn}
        return self._after(["turnover"])

    def _free_text(self, q, text, toks, x):
        if set(toks) & SKIP or x["unknown"]:
            self.asked.add(q)
            self.audit.add("skipped", question=q)
            return self._after([])
        if x["facts"].get("activities") and CHANGE & set(toks) or x.get("turnover"):
            return self._answering(None, text, toks, x)       # a correction arrived instead of a name
        v = text.strip(" .।")
        v = re.sub(r"^((mera|meri|mere|hamara|hamari|humara|my|our|the|मेरा|मेरी|हमारा|हमारी)\s+)?((business|company|firm|dukaan|applicant|व्यवसाय|बिज़नेस|कंपनी|दुकान)\s+)?((ka|ki|का|की)\s+)?(naam|name|address|pata|नाम|पता)\s+((is|hai|है)\s+)?", "", v, flags=re.I)
        v = re.sub(r"\s+(hai|है|hain|हैं)$", "", v, flags=re.I).strip()
        if not v:
            return [self._p("say_again")] + self._ask(repeat=True)
        self._set(q, v[:200], "speech", text)
        return self._after([])

    # ---------- decisions ----------
    def decision(self):
        f = dict(self.facts)
        if "hotel_ambiguous" in f.get("activities", []):
            return engine.Decision("INFO_NEEDED", needed=["hotel_type"])
        if f.get("export") == "indian_standard":
            f["export"] = "no"
        if (f.get("turnover") or {}).get("unknown"):
            f["turnover"] = {"lo": 0, "hi": None}
        if (self.pending or {}).get("q") == "conflict_turnover":
            f.pop("turnover", None)
            f.pop("turnover_final", None)
        return evaluate(f)

    def items(self, d=None):
        return build(self.facts, d or self.decision(), self.docs)

    def _item_sources(self, i):
        return next((x["sources"] for x in self.items() if x["id"] == i), [])

    def _docs_needed(self, d=None):
        return [i for i in self.items(d) if i["group"] == "document" and i["status"] in ("applicable", "conditional")]

    def _next(self):
        """The single next question. Only asks for facts that can still change the route or the checklist."""
        f, d = self.facts, self.decision()
        if not f.get("activities"):
            return "activity"
        if "hotel_type" in d.needed:
            return "hotel_type"
        if "product" in d.needed:
            return "product"
        if "unclear_health" in f.get("products", []) and not f.get("health_asked"):
            return "health_claim"
        for q in ("street_vendor", "turnover", "turnover_exact", "special", "export_type"):
            if q in d.needed and q not in self.asked:
                return q
        ids = {i["id"]: i for i in self.items(d)}
        want = []
        if d.level:
            want += [("constitution", "form_ix" in ids and f.get("constitution") is None),
                     ("address_same", d.level in engine.REGISTRATIONS and f.get("address_same_as_id") is None),
                     ("water_ingredient", "water_report" in ids and f.get("water_ingredient") is None),
                     ("groundwater", "cgwa_noc" in ids and f.get("groundwater") is None),
                     ("residential", "residential_access" in ids and f.get("residential_access") is None),
                     ("docs", any(i["readiness"] == "check" for i in self._docs_needed(d)))]
        want += [("water", "water_potable" in ids and f.get("water_potable") is None), ("premises", "premises_clean" in ids and f.get("premises_clean") is None)]
        want += [(q, not f.get(q)) for q in ("business_name", "applicant_name", "address")]
        return next((q for q, needed in want if needed and q not in self.asked), None)

    def _after(self, changed):
        """Facts moved: say what was understood, announce any route change, ask the next question."""
        self.fails = 0
        self.pending = None
        u = self._understood(changed)
        return ([u] if u else []) + self._route_parts() + self._ask()

    def _understood(self, names):
        shown = []
        for n in names:
            v = self.facts.get(n)
            if n in ("product_detail", "activities"):
                shown += [LABELS[a] for a in v or []]
            elif n in ("home_based", "online", "multi_state") and v:
                shown.append(LABELS[n])
            elif n in ("premises", "constitution") and v in LABELS:
                shown.append(LABELS[v])
            elif n == "export" and v not in ("no", None):
                shown.append(LABELS["export"])
        return self._p("understood", what=join(shown)) if shown else None

    def _route_parts(self):
        """Tell the user about the route only when it appears, changes, or has to be reopened."""
        d = self.decision()
        if d.status == "INFO_NEEDED":
            if self.announced and self.announced != "open":
                self.announced, self.finished = "open", False
                return [self._p("reopened")]
            return []
        now = "DEEMED" if d.status == "DEEMED" else d.level
        sig = (d.status, now, d.fee, d.governing_kob, tuple(o["id"] for o in d.open_points))
        if self.announced == sig:
            return []
        old, had = self.last_level, self.announced is not None
        self.announced, self.last_level, self.finished = sig, now, False
        self.asked.discard("docs")
        self.audit.add("decision", status=d.status, level=now, fee=d.fee, kobs=d.kobs, trace=d.trace, open_points=[o["id"] for o in d.open_points])
        if had and old != now:
            self.route_history.append({"turn": self.turn, "from": old, "to": now})
        parts = []
        if old and now and old != now:
            parts.append(self._p("changed", old=LEVEL[old], new=LEVEL[now], kind="change"))
        if d.status == "DEEMED":
            return parts + [self._p("deemed", sources=d.sources, kind="decision")]
        if d.status == "UNRESOLVED":
            o = next((o for o in d.open_points if o["blocking"]), None)
            if o and o["id"] == "turnover_band":
                return parts + [self._p("unresolved_band", sources=o["sources"], kind="escalation")]
            return parts + [self._p("unresolved", why=OPEN_WHY[o["id"]] if o else T("", "", ""), sources=o["sources"] if o else d.sources, kind="escalation")]
        parts.append(self._p("path", level=LEVEL[d.level], fee=f"{d.fee:,}", sources=[engine.KOBS[d.governing_kob]["source"]] + (["ORD-3"] if "ORD-3" in d.sources else []), kind="decision"))
        parts.append(self._why(d))
        parts += [{"text": OPEN_WHY[o["id"]], "sources": o["sources"], "kind": "escalation"} for o in d.open_points]
        if d.open_points:
            parts.append(self._p("path_confirm"))
        return parts

    def _why(self, d, sources=()):
        """Name turnover as a reason only if it can change the outcome for these kinds of business."""
        kob = engine.KOBS[d.governing_kob]["label"]
        t = self.facts.get("turnover")
        matters = len({o["level"] for o in engine._sweep(d.kobs, 0, float("inf"))}) > 1
        if t and not t.get("unknown") and matters:
            return self._p("path_why", kob=kob, amt=amount(t), sources=sources)
        return self._p("path_why_any", kob=kob, sources=sources)

    def _ask(self, repeat=False):
        p = self.pending or {}
        if repeat and p.get("q") in ("confirm_turnover", "doc_turnover"):
            return [self._p("confirm_turnover", amt=amount(p["value"]))]
        if repeat and p.get("q") == "confirm_docs":
            return [self._p("confirm_docs")]
        if repeat and p.get("q") == "conflict_turnover":
            return [self._p("conflict_turnover", doc=amount(p["doc"]), said=amount(p["said"]))]
        q = self._next()
        if q is None:
            self.pending = None
            return self._finish(repeat)
        self.pending = {"q": q}
        if q == "docs":
            need = [i for i in self._docs_needed() if i["readiness"] == "check"]
            return [self._p("ask_docs", docs=join([i["title"] for i in need], sep="; "), sources=list(dict.fromkeys(s for i in need for s in i["sources"])))]
        if q == "turnover_exact":
            t = self.facts["turnover"]
            lim = " / ".join(inr(l) for l in (engine.REG_MAX, engine.STATE_MAX) if t["lo"] <= l < (t["hi"] or float("inf")))
            return [self._p("ask_turnover_exact", limits=T(lim, lim, hi_units(lim)), sources=["ORD-3"])]
        src = {"street_vendor": ["GAZ-2.1.1(7)"], "health_claim": ["KOB-supplement", "KOB-general"], "water": self._item_sources("water_potable"),
               "premises": self._item_sources("premises_clean"), "residential": ["REG-S4P2(1.3)"]}.get(q, [])
        name = "ask_premises_open" if q == "premises" and src and src[0].startswith("REG-S4P1A") else f"ask_{q}"
        return [self._p(name, sources=src)]

    def _finish(self, repeat):
        self.finished = True
        if repeat:
            return [self._p("anything_else")]
        d = self.decision()
        items = self.items(d)
        r = readiness(d, items)
        titles = {i["id"]: i["title"] for i in items}
        self.audit.add("case_file_ready", readiness=r)
        name = {"ACTION_NEEDED": "done_action", "CHECKS_PENDING": "done_pending", "CONFIRM_FIRST": "done_confirm", "ESCALATE": "done_escalate", "READY_TO_FILE": "done_ready", "NO_FILING": "done_deemed", "INFO_NEEDED": "why_none"}[r["state"]]
        if name == "done_escalate" and [o["id"] for o in d.open_points if o["blocking"]] == ["turnover_band"]:
            name = "done_band"
        if d.status == "DEEMED" and name == "done_action":
            name = "done_deemed_fix"
        todo = join([titles[i] for i in (r["unchecked"] if name == "done_pending" else r["missing"] + r["unmet"])], 5, "; ")
        parts = [self._p(name, todo=todo, kind="done")]
        if name == "done_action" and d.status == "CONFIRM_FIRST":
            parts.append(self._p("path_confirm"))
        return parts + [self._p("anything_else")]

    # ---------- answers ----------
    def _answer(self, topic):
        d = self.decision()
        if topic == "fee":
            if d.level:
                return [self._p("fee_answer", fee=f"{d.fee:,}", sources=[engine.KOBS[d.governing_kob]["source"], "FAQ-5"])]
            return [self._p("fee_general", sources=["KOB-general"])]
        if topic == "documents":
            if d.level:
                need = self._docs_needed(d)
                return [self._p("docs_answer", docs=join([i["title"] for i in need], sep="; "), sources=list(dict.fromkeys(s for i in need for s in i["sources"])))]
            return [self._p("docs_general")]
        if topic == "why":
            return [self._why(d, d.sources) if d.level else self._p("why_none")]
        msg, src = TOPICS[topic]
        return [{"text": msg, "sources": src}]

    def _what_if(self, x):
        f = dict(self.facts)
        if x.get("turnover"):
            f["turnover"] = {"lo": x["turnover"]["lo"], "hi": x["turnover"]["hi"]}
            f.pop("turnover_final", None)
        elif (f.get("turnover") or {}).get("unknown"):
            f["turnover"] = {"lo": 0, "hi": None}
        for k, v in x["facts"].items():
            f[k] = sorted(set(f.get(k, [])) | set(v)) if k in LISTS else v
        f["special_checked"] = True
        if f.get("export") == "indian_standard":
            f["export"] = "no"
        d = evaluate(f)
        self.audit.add("what_if", text=" ".join(x["tokens"]), status=d.status, level=d.level)
        res = {l: f"{LEVEL[d.level][l]}, Rs {d.fee:,}" for l in ("en", "hing", "hi")} if d.level else M["whatif_open"]
        return [self._p("whatif", res=res, sources=d.sources)] + self._ask(repeat=True)

    # ---------- documents ----------
    def _doc_answer(self, found, text):
        ids = [i["id"] for i in self._docs_needed()]
        found = dict(found)
        allv = found.pop("__all__", None)
        for said, real in (("photo", "unit_photos"), ("possession", "address_proof"), ("address_proof", "possession")):
            if said in found and said not in ids and real in ids:
                found.setdefault(real, found.pop(said))
        for i in ids:
            if found.get(i, allv):
                self.set_doc(i, found.get(i, allv), "speech", text)
        self.asked.add("docs")
        need = self._docs_needed()
        miss = [i["title"] for i in need if i["readiness"] == "missing"]
        unchecked = any(i["readiness"] == "check" for i in need)
        parts = [self._p("docs_noted", missing=join(miss, sep="; "))] if miss else [] if unchecked else [self._p("docs_all")]
        if unchecked:
            parts.append(self._p("docs_unsure"))
        self.fails, self.pending = 0, None
        return parts + self._ask()

    def set_doc(self, i, v, source, quote=""):
        if i not in DOCS:
            return
        old = self.docs.get(i)
        if v == "unset":
            self.docs.pop(i, None)
        else:
            self.docs[i] = v
        if old != v:
            self.evidence[f"doc:{i}"] = {"source": source, "quote": quote, "turn": self.turn}
            self.audit.add("document_status", document=i, old=old, new=v, source=source)

    def tick_doc(self, i, v):
        self.turn += 1
        self.set_doc(i, v, "tap")
        if (self.pending or {}).get("q") == "docs" and all(x["readiness"] != "check" for x in self._docs_needed()):
            self.asked.add("docs")
            self.pending = None
            return self._reply(self._ask())
        return self._reply([])

    def add_document(self, r):
        """r comes from documents.read(): {readable, type, fields, issues, file, quality, sha256}"""
        self.turn += 1
        self.doc_files.append({k: r.get(k) for k in ("file", "type", "readable", "issues", "fields", "quality")})
        self.audit.add("document_read", file=r["file"], document=r.get("type"), readable=r["readable"], fields=r.get("fields"), quality=r.get("quality"), sha256=r.get("sha256"))
        if not r["readable"]:
            return self._reply([self._p("doc_web" if "web_version" in (r.get("issues") or []) else "doc_unreadable", kind="warning")] + self._ask(repeat=True))
        ty, fl, parts = r.get("type"), r.get("fields") or {}, []
        if not ty:
            return self._reply([self._p("doc_unknown")] + self._ask(repeat=True))
        if ty == "turnover_statement":
            if fl.get("turnover"):
                doc = {"lo": fl["turnover"], "hi": fl["turnover"], "source": "document", "quote": f"{r['file']}: {fl.get('turnover_line', '')}"}
                said = self.facts.get("turnover")
                if said and not said.get("unknown"):
                    if not (said["lo"] * 0.99 <= doc["lo"] and (said["hi"] is None or doc["lo"] <= said["hi"] * 1.01)):
                        self.pending = {"q": "conflict_turnover", "doc": doc, "said": {**said, "source": "speech", "quote": self.evidence["turnover"]["quote"]}}
                        self.audit.add("conflict", fact="turnover", document=doc["lo"], said=said)
                        return self._reply([self._p("conflict_turnover", doc=amount(doc), said=amount(said), kind="warning")])
                else:
                    self.pending = {"q": "doc_turnover", "value": doc}
                    return self._reply([self._p("doc_turnover", doc=amount(doc))])
            else:
                return self._reply([self._p("doc_no_figure", kind="warning")] + self._ask(repeat=True))
            return self._reply([self._p("doc_ok", name=T("turnover statement", "turnover statement", "टर्नओवर स्टेटमेंट"))] + self._ask(repeat=True))
        ids = [i["id"] for i in self.items() if i["group"] == "document"]
        target = "address_proof" if ty == "possession" and "possession" not in ids and "address_proof" in ids else ty
        ok = True
        if fl.get("expired"):
            ok = False
            parts.append(self._p("doc_expired", date=fl["expiry"], kind="warning"))
        who = self.facts.get("applicant_name")
        if target == "photo_id" and fl.get("name") and who and not same_name(fl["name"], who):
            ok = False
            parts.append(self._p("doc_name_mismatch", doc=fl["name"], said=who, kind="warning"))
        self.set_doc(target, "have" if ok else "missing", "document", r["file"])
        if ok:
            d = self.decision()
            parts.append(self._p("doc_ok" if not d.level or target in [i["id"] for i in self._docs_needed(d)] else "doc_not_needed", name=DOCS[target]))
        return self._reply(parts + self._ask(repeat=True))

    # ---------- output ----------
    def _p(self, name, /, sources=(), kind=None, **kw):
        return {"text": fill(M[name], **kw), "sources": list(sources), "kind": kind or "say"}

    def _reply(self, parts, chips=None):
        self.touched = time.time()
        out = [{"kind": p.get("kind", "say"), "sources": p["sources"], "text": p["text"][self.lang], "speech": p["text"]["hi" if self.lang == "hing" else self.lang]} for p in parts]
        self.log += [{"who": "app", "text": p["text"], "kind": p["kind"], "sources": p["sources"]} for p in out]
        if out:
            self.audit.add("reply", turn=self.turn, text=" ".join(p["text"] for p in out), sources=sorted({s for p in out for s in p["sources"]}))
        q = (self.pending or {}).get("q")
        return {"session": self.id, "lang": self.lang, "parts": out, "question": q,
                "chips": [{"say": c["say"], "label": c["label"][self.lang]} for c in CHIPS.get(chips or q, [])], "view": self.view()}

    def view(self):
        d = self.decision()
        items = self.items(d)
        return {"facts": self.fact_rows(), "decision": d.as_dict(), "items": items, "readiness": readiness(d, items), "files": self.doc_files, "route_history": self.route_history,
                "finished": self.finished, "turnover": self.facts.get("turnover"), "level_label": LEVEL[d.level] if d.level else LEVEL["DEEMED"] if d.status == "DEEMED" else None}

    def fact_rows(self):
        f, rows = self.facts, []

        def row(name, title, value):
            rows.append({"name": name, "title": title, "value": value, "evidence": self.evidence.get(name)})

        def yn(v):
            return T("Yes", "Haan", "हां") if v else T("No", "Nahi", "नहीं")

        if f.get("activities"):
            row("activities", T("Activity", "Kaam", "काम"), join([LABELS[a] for a in f["activities"]]))
        if f.get("product_detail"):
            row("products", T("Product", "Product", "उत्पाद"), join([LABELS[a] for a in f["product_detail"]]))
        if f.get("turnover"):
            row("turnover", T("Yearly sales", "Saal ki bikri", "साल की बिक्री"), T("Not known", "Pata nahi", "पता नहीं") if f["turnover"].get("unknown") else amount(f["turnover"]))
        if f.get("premises") in LABELS:
            row("premises", T("Site", "Jagah", "जगह"), LABELS[f["premises"]])
        for n, t in (("home_based", T("Home-based", "Ghar se", "घर से")), ("multi_state", T("Units in 2+ states", "2+ rajyon mein unit", "2+ राज्यों में यूनिट")), ("online", T("Online selling", "Online bikri", "ऑनलाइन बिक्री")),
                     ("street_vendor_registered", T("Vending certificate", "Vending certificate", "वेंडिंग सर्टिफिकेट")), ("address_same_as_id", T("Address same as ID", "Pata ID wala hi", "पता ID वाला ही")),
                     ("water_ingredient", T("Water is an ingredient", "Paani ingredient hai", "पानी सामग्री है")), ("groundwater", T("Ground water", "Zameen ka paani", "भूजल"))):
            if f.get(n) is not None:
                row(n, t, yn(f[n]))
        if f.get("export") not in (None, "no"):
            row("export", T("Export", "Export", "निर्यात"), {"yes": yn(True), "foreign_only": T("Foreign standard only", "Sirf videshi standard", "सिर्फ विदेशी मानक"),
                                                             "indian_standard": T("Meets Indian standard", "Indian standard wala", "भारतीय मानक वाला"), "unsure": T("Not sure", "Pakka nahi", "पक्का नहीं")}[f["export"]])
        if f.get("constitution"):
            row("constitution", T("Ownership", "Maalikana", "मालिकाना"), LABELS[f["constitution"]])
        for n, t in (("business_name", T("Business name", "Business ka naam", "व्यवसाय का नाम")), ("applicant_name", T("Applicant", "Applicant", "आवेदक")), ("address", T("Address", "Pata", "पता"))):
            if f.get(n):
                row(n, t, T(f[n], f[n], f[n]))
        return rows


def same_name(a, b):
    A, B = ({key(w) for w in re.findall(r"[\wऀ-ॿ]+", s.lower()) if len(w) > 1} for s in (a, b))
    return bool(A & B) and (A <= B or B <= A or len(A & B) >= 2)
