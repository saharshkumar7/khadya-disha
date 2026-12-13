"""Scripted demo journeys. Each covers conditions the problem statement requires.

`say` goes through the normal conversation, `upload` reads a sample document. `expect` is checked
by the automated tests, so the demo cannot quietly drift from what the engine does.
"""


def T(en, hing, hi):
    return {"en": en, "hing": hing, "hi": hi}


def S(*lines):
    return [{"upload": l[7:]} if l.startswith("upload:") else {"say": l} for l in lines]


SCENARIOS = [
    {
        "id": "growth",
        "title": T("Sunita's pickles: sales cross the limit", "Sunita ka achaar: bikri limit paar", "सुनीता का अचार: बिक्री सीमा पार"),
        "covers": ["changed business fact", "missing document", "requirement not met"],
        "steps": S("Namaste, main ghar se aam ka achaar banati hoon, mujhe licence chahiye", "saal ka 90 lakh", "haan", "kuch nahi", "haan wahi pata hai", "photo hai, aadhaar hai", "haan peene laayak hai", "haan saaf hai, jaali bhi hai",
                   "Sunita Home Pickles", "Sunita Verma", "14 Gandhi Nagar, Indore, Madhya Pradesh", "upload:3_turnover_statement_2_2_crore.png", "document wala sahi hai", "akele", "nahi", "nahi, nal ka paani hai", "haan seedhe ghar mein khulti hai",
                   "sab hai, bas layout plan nahi hai"),
        "expect": {"status": "DETERMINED", "level": "STATE_LICENCE", "state": "ACTION_NEEDED", "missing": ["layout_plan"], "unmet": ["residential_access"], "changes": [["REGISTRATION", "STATE_LICENCE"]]},
    },
    {
        "id": "health_mix",
        "title": T("Herbal health mix: classification unclear", "Herbal health mix: category saaf nahi", "हर्बल हेल्थ मिक्स: श्रेणी साफ नहीं"),
        "covers": ["ambiguous requirement", "human clarification"],
        "steps": S("हम इम्यूनिटी वाला हर्बल पाउडर बनाते हैं", "हाँ, पैकेट पर दावा लिखेंगे", "कुछ नहीं", "licence दिला दो", "आयुष मिक्स", "इमरान शेख", "भोपाल, मध्य प्रदेश"),
        "expect": {"status": "UNRESOLVED", "level": None, "state": "ESCALATE", "missing": [], "unmet": [], "changes": []},
    },
    {
        "id": "caterer",
        "title": T("Small caterer: two official documents differ", "Chhota caterer: do official documents alag", "छोटा कैटरर: दो आधिकारिक दस्तावेज़ अलग"),
        "covers": ["conflicting requirements", "human clarification", "missing document"],
        "steps": S("Main shaadi mein catering karta hoon", "mahine ka 1 lakh", "haan", "kuch nahi", "fees kitni lagegi", "akele", "haan paani padta hai", "nahi, municipal supply hai", "aadhaar aur rent agreement hai, water test report nahi hai",
                   "haan", "haan", "Raj Caterers", "Rajesh Kumar", "Lucknow, Uttar Pradesh"),
        "expect": {"status": "CONFIRM_FIRST", "level": "STATE_LICENCE", "state": "ACTION_NEEDED", "missing": ["water_report"], "unmet": [], "changes": []},
    },
    {
        "id": "borderline",
        "title": T("Bakery near the limit: figure not certain", "Bakery limit ke paas: figure pakka nahi", "बेकरी सीमा के पास: आंकड़ा पक्का नहीं"),
        "covers": ["ambiguous eligibility", "changed business fact", "refusal"],
        "steps": S("I run a small bakery making cookies", "around 1.5 crore", "yes", "can we show lower turnover in the form?", "I don't know", "none", "skip", "skip", "skip", "1 crore 40 lakh", "yes"),
        "expect": {"status": "DETERMINED", "level": "REGISTRATION", "state": "CHECKS_PENDING", "missing": [], "unmet": [], "changes": [[None, "REGISTRATION"]]},
    },
    {
        "id": "vendor",
        "title": T("Chaat cart: already covered", "Chaat ka thela: pehle se covered", "चाट का ठेला: पहले से कवर"),
        "covers": ["no separate registration", "requirement not met"],
        "steps": S("मेरा चाट का ठेला है", "हाँ, नगर निगम का वेंडिंग सर्टिफिकेट है", "हाँ", "नहीं, नाली के पास है", "स्किप", "स्किप", "स्किप"),
        "expect": {"status": "DEEMED", "level": None, "state": "ACTION_NEEDED", "missing": [], "unmet": ["premises_clean"], "changes": []},
    },
]
