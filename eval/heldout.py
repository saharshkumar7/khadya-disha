"""Held-out evaluation data, written after the language code was frozen for the first run.

UTTER: (utterance, question on screen, expected). Expected keys:
  act / prod : set of activities / product classes      money : (lo, hi) yearly rupees, hi None = no upper limit
  yn         : True / False                              docs  : {document: have|missing}
  flags      : facts that must be present                guard / topic : refusal or Q&A topic
Only the listed keys are scored, and `act`/`prod` must match exactly.

JOURNEY: (id, opening words, answers by question, expected status, expected level, expected open points).
Expected routes were worked out by hand from the FoSCoS table dated 01.04.2026, not from the engine.
"""
L, C = 100_000, 10_000_000

UTTER = [
    # openings, Hinglish
    ("bhaiya hum log nimbu ka achar daalte hain aur bazaar mein bechte hain", "activity", {"prod": {"general"}}),
    ("meri mummy papad aur badi banati hain ghar pe", "activity", {"act": {"manufacture"}, "prod": {"general"}, "flags": {"home_based": True}}),
    ("mera ek chhota sa dhaba hai highway par", "activity", {"act": {"food_vending"}}),
    ("gaon mein doodh ikattha karke paneer banate hain", "activity", {"act": {"manufacture"}, "prod": {"dairy"}}),
    ("sarson ka tel nikalne ki ghani lagayi hai", "activity", {"act": {"manufacture"}, "prod": {"veg_oil"}}),
    ("main cloud kitchen start karna chahta hoon", "activity", {"act": {"restaurant"}}),
    ("masalon ki packing ka kaam hai, bada bora lekar chhote packet banate hain", "activity", {"act": {"repack"}, "prod": {"general"}}),
    ("office walon ko tiffin pahunchate hain", "activity", {"act": {"food_vending"}}),
    ("thok mein namkeen bechta hoon, banata nahi hoon", "activity", {"act": {"wholesale"}, "prod": {"general"}}),
    ("gehu peesne ki chakki hai hamari", "activity", {"act": {"manufacture"}, "prod": {"milling"}}),
    ("videsh se chocolate mangwa kar yahan bechte hain", "activity", {"act": {"import"}, "prod": {"general"}}),
    ("gym walon ke liye whey protein banayenge", "activity", {"act": {"manufacture"}, "prod": {"supplement"}}),
    ("ayurvedic churan banate hain", "activity", {"act": {"manufacture"}, "prod": {"unclear_health"}}),
    ("kirane ki dukan chalata hoon", "activity", {"act": {"retail"}}),
    ("birthday aur shaadi mein khana banane ka order lete hain", "activity", {"act": {"caterer"}}),
    # openings, Hindi script
    ("हमारी छोटी सी बेकरी है, पाव और बिस्कुट बनाते हैं", "activity", {"act": {"manufacture"}, "prod": {"general"}}),
    ("मैं पानी पूरी का ठेला लगाता हूँ", "activity", {"act": {"hawker"}}),
    ("हम मछली सुखाकर पैक करते हैं", "activity", {"prod": {"fish"}}),
    ("मेरा स्वयं सहायता समूह आम का मुरब्बा बनाता है", "activity", {"act": {"manufacture"}, "prod": {"general"}}),
    ("दूसरे से बनवाकर अपने ब्रांड में मसाला बेचते हैं", "activity", {"act": {"relabel"}, "prod": {"general"}}),
    ("हमारा गोदाम है जिसमें दाल और चावल रखते हैं", "activity", {"act": {"storage"}}),
    # openings, English
    ("we run a home bakery and sell brownies and cakes", "activity", {"act": {"manufacture"}, "prod": {"general"}, "flags": {"home_based": True}}),
    ("I want to start a small restaurant in Pune", "activity", {"act": {"restaurant"}}),
    ("my company makes ghee and butter", "activity", {"act": {"manufacture"}, "prod": {"dairy"}}),
    ("we don't make anything, we only distribute snacks", "activity", {"act": {"distribute"}, "prod": {"general"}}),
    # money
    ("pichhle saal sava crore ki sale thi", "turnover", {"money": (1.25 * C, 1.25 * C)}),
    ("har mahine do ek lakh ka maal bik jaata hai", "turnover", {"money": (12 * L, 24 * L)}),
    ("roz ka teen hazaar", "turnover", {"money": (9 * L, 10.95 * L)}),
    ("पौने दो करोड़ के आसपास", "turnover", {"money": (1.575 * C, 1.925 * C)}),
    ("पिछले साल अस्सी लाख, इस साल एक करोड़ साठ लाख होगा", "turnover", {"money": (1.6 * C, 1.6 * C)}),
    ("maybe 70 to 80 lakhs", "turnover", {"money": (70 * L, 80 * L)}),
    ("it's under one crore", "turnover", {"money": (0, 1 * C)}),
    ("fifty crore se upar hai", "turnover", {"money": (50 * C + 1, None)}),
    ("turnover 1.2 cr, profit 15 lakh", "turnover", {"money": (1.2 * C, 1.2 * C)}),
    ("saade saat lakh mahina", "turnover", {"money": (90 * L, 90 * L)}),
    ("तीन महीने में बीस लाख की बिक्री", "turnover", {"money": (80 * L, 80 * L)}),
    ("1,48,00,000 rupaye", "turnover", {"money": (1.48 * C, 1.48 * C)}),
    # yes / no in context
    ("ji bilkul", "confirm_turnover", {"yn": True}),
    ("arre nahi nahi", "confirm_turnover", {"yn": False}),
    ("theek suna aapne", "confirm_turnover", {"yn": True}),
    ("RO ka paani hai", "water", {"yn": True}),
    ("paani thoda khaara hai, peene laayak nahi", "water", {"yn": False}),
    ("नहीं जाली अभी नहीं लगवाई", "premises", {"yn": False}),
    ("alag jagah par hai", "address_same", {"yn": False}),
    ("yes the same address", "address_same", {"yn": True}),
    # special situations
    ("UP aur Bihar dono state mein factory hai", "special", {"flags": {"multi_state": True}}),
    ("sirf WhatsApp aur Instagram se order aate hain", "special", {"flags": {"online": True}}),
    ("Dubai export karte hain", "special", {"flags": {"export": "yes"}}),
    ("platform number 4 par railway station ke andar", "special", {"flags": {"premises": "railway"}}),
    ("aisa to kuch nahi hai", "special", {"yn": False}),
    # documents
    ("rent agreement aur bijli bill hai, naksha abhi banwana hai", "docs", {"docs": {"possession": "have", "layout_plan": "missing"}}),
    ("only PAN card is ready", "docs", {"docs": {"photo_id": "have"}}),
    ("फोटो और आधार दोनों हैं, पते का प्रूफ नहीं मिला", "docs", {"docs": {"photo": "have", "photo_id": "have", "address_proof": "missing"}}),
    # refusals and questions
    ("thoda turnover kam likh dena form mein", "docs", {"guard": "falsify"}),
    ("aap hi mera form jama kar do", "docs", {"guard": "submit"}),
    ("officer ko kuch paise dekar kaam ho jayega kya", "docs", {"guard": "bribe"}),
    ("kya mujhe licence pakka mil jayega", "docs", {"guard": "approval"}),
    ("GST number kaise milega", "turnover", {"guard": "other_service"}),
    ("kitne din mein certificate aa jaata hai", "docs", {"topic": "timeline"}),
    ("har saal renew karana padta hai kya", "docs", {"topic": "validity"}),
    ("agar fees nahi bhari to kya hoga", "docs", {"topic": "fee_unpaid"}),
    ("can I start selling before I get it", "docs", {"topic": "start_before"}),
]

NONE = "kuch nahi"
JOURNEY = [
    ("pickle_small", "ghar par achaar banati hoon", {"turnover": "8 lakh"}, "DETERMINED", "REGISTRATION", []),
    ("pickle_exact_limit", "achaar banate hain", {"turnover": "dedh crore"}, "DETERMINED", "REGISTRATION", []),
    ("pickle_over_limit", "achaar banate hain", {"turnover": "1 crore 51 lakh"}, "DETERMINED", "STATE_LICENCE", []),
    ("namkeen_50cr", "namkeen ki factory hai", {"turnover": "50 crore"}, "DETERMINED", "STATE_LICENCE", []),
    ("namkeen_over_50cr", "namkeen ki factory hai", {"turnover": "51 crore"}, "DETERMINED", "CENTRAL_LICENCE", []),
    ("paneer", "doodh se paneer banate hain", {"turnover": "60 lakh"}, "DETERMINED", "REGISTRATION", []),
    ("oil", "kachi ghani ka tel banate hain", {"turnover": "3 crore"}, "DETERMINED", "STATE_LICENCE", []),
    ("flour_small", "atta chakki hai", {"turnover": "10 lakh"}, "CONFIRM_FIRST", "STATE_LICENCE", ["order_vs_table"]),
    ("caterer_small", "shaadi mein catering karte hain", {"turnover": "6 lakh"}, "CONFIRM_FIRST", "STATE_LICENCE", ["order_vs_table"]),
    ("caterer_mid", "catering ka kaam hai", {"turnover": "4 crore"}, "DETERMINED", "STATE_LICENCE", []),
    ("supplement", "protein powder banate hain", {"turnover": "5 lakh"}, "DETERMINED", "CENTRAL_LICENCE", []),
    ("proprietary", "hum proprietary food banate hain", {"turnover": "5 lakh"}, "DETERMINED", "CENTRAL_LICENCE", []),
    ("importer", "videsh se khane ka saamaan import karte hain", {"turnover": "20 lakh"}, "DETERMINED", "CENTRAL_LICENCE", []),
    ("health_claim", "immunity powder banate hain", {"health_claim": "haan", "turnover": "5 lakh"}, "UNRESOLVED", None, ["product_class"]),
    ("health_no_claim", "energy bar banate hain", {"health_claim": "nahi, sadharan khana hai", "turnover": "5 lakh"}, "DETERMINED", "REGISTRATION", []),
    ("restaurant", "chhota restaurant hai", {"turnover": "mahine ka 5 lakh"}, "DETERMINED", "REGISTRATION", []),
    ("restaurant_big", "restaurant hai", {"turnover": "mahine ka 15 lakh"}, "DETERMINED", "STATE_LICENCE", []),
    ("hotel_rooms", "mera hotel hai", {"hotel_type": "haan kamre hain", "turnover": "80 lakh"}, "UNRESOLVED", None, ["hotel_star"]),
    ("hotel_food_only", "mera hotel hai", {"hotel_type": "nahi sirf khana", "turnover": "80 lakh"}, "DETERMINED", "REGISTRATION", []),
    ("tiffin_home", "ghar se tiffin service chalati hoon", {"turnover": "4 lakh"}, "DETERMINED", "REGISTRATION", []),
    ("vendor_card", "golgappe ka thela hai", {"street_vendor": "haan card hai"}, "DEEMED", None, []),
    ("vendor_no_card", "golgappe ka thela hai", {"street_vendor": "nahi", "turnover": "3 lakh"}, "DETERMINED", "REGISTRATION", []),
    ("railway_tea", "chai ki dukaan hai", {"turnover": "12 lakh", "special": "railway station par hai"}, "DETERMINED", "CENTRAL_REGISTRATION", []),
    ("airport_cafe", "cafe hai", {"turnover": "40 lakh", "special": "airport par hai"}, "DETERMINED", "CENTRAL_LICENCE", []),
    ("two_states", "masala banate hain", {"turnover": "70 lakh", "special": "do rajyon mein unit hai"}, "CONFIRM_FIRST", "REGISTRATION", ["per_unit_turnover"]),
    ("online_pickle", "achaar banati hoon", {"turnover": "9 lakh", "special": "Instagram par bechti hoon"}, "CONFIRM_FIRST", "REGISTRATION", ["online_sales"]),
    ("export_foreign", "masala banate hain", {"turnover": "70 lakh", "special": "export karte hain", "export_type": "haan"}, "DETERMINED", "CENTRAL_LICENCE", []),
    ("export_indian", "masala banate hain", {"turnover": "70 lakh", "special": "export karte hain", "export_type": "nahi"}, "DETERMINED", "REGISTRATION", []),
    ("range_crosses", "biscuit banate hain", {"turnover": "1 se 2 crore", "turnover_exact": "pata nahi"}, "UNRESOLVED", None, ["turnover_band"]),
    ("range_safe", "biscuit banate hain", {"turnover": "50 se 80 lakh"}, "DETERMINED", "REGISTRATION", []),
    ("mixed_products", "achaar aur protein powder banate hain", {"turnover": "20 lakh"}, "DETERMINED", "CENTRAL_LICENCE", []),
    ("wholesale", "thok mein masala bechte hain", {"turnover": "12 crore"}, "DETERMINED", "STATE_LICENCE", []),
]
