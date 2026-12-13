"""Turns one utterance into candidate facts. It never decides a pathway."""
from __future__ import annotations

import re

from .numbers import turnover_from
from .text import Lexicon, tokens

PRODUCTS = {
    # product concept -> spoken forms
    "general:pickle": "achar|achaar|अचार|pickle|pickles|पिकल|murabba|मुरब्बा|jam|jelly|जैम",
    "general:spices": "masala|masale|मसाला|मसाले|spice|spices|haldi powder|mirchi powder|हल्दी पाउडर|मिर्ची पाउडर|laal mirch|lal mirch|mirch powder|dhaniya|dhania|haldi|jeera|लाल मिर्च|हल्दी|धनिया|जीरा|garam masala|meat masala|chicken masala|chaat masala|paneer masala|fish masala|गरम मसाला|मीट मसाला|चिकन मसाला",
    "general:sauce": "chutney|चटनी|sauce|सॉस|ketchup|केचप",
    "general:papad": "papad|paapad|पापड|badi|बडी|mangodi",
    "general:namkeen": "namkeen|namkin|नमकीन|bhujia|भुजिया|mathri|मठरी|chips|चिप्स|snacks|snack|स्नैक्स|khakhra|खाखरा|chakli|murukku|makhana|मखाना|popcorn",
    "general:sweets": "mithai|mithaai|मिठाई|मिठाइयां|sweets|laddu|laddoo|लड्डू|barfi|बर्फी|doodh peda|peda|पेडा|halwa|हलवा|rasgulla|gulab jamun|doodh ki mithai|दूध की मिठाई|milk cake|soan papdi",
    "general:bakery": "bakery|बेकरी|cake|केक|biscuit|biscuits|बिस्कुट|cookies|कुकीज|brownie|brownies|muffins|paav|pav|पाव|bun|bread|ब्रेड|rusk|toast|pastry|nankhatai",
    "general:honey": "honey|shahad|शहद|jaggery|gud|gur|गुड",
    "general:beverage": "juice|जूस|sharbat|शरबत|squash|soft drink|cold drink|chai patti|चाय पत्ती|tea powder|coffee powder|aam panna",
    "general:noodles": "noodles|नूडल्स|pasta|sewai|seviyan|सेवई|vermicelli|poha|पोहा|murmura",
    "general:nuts": "dry fruits|dryfruit|dry fruit|ड्राई फ्रूट|mewa|मेवा|peanut butter|chikki|चिक्की|gajak|groundnut",
    "general:chocolate": "chocolate|चॉकलेट|toffee|candy|टॉफी",
    "general:frozen": "frozen food|frozen snacks|ready to eat|idli batter|dosa batter|batter|इडली बैटर",
    "general:baby_food": "baby food|infant food|shishu aahar|बेबी फूड",
    "general:packaged_water": "packaged water|packaged drinking water|mineral water|bottled water|paani ki bottle|पानी की बोतल|मिनरल वाटर|पैकेज्ड वाटर",
    "general:packaged_food": "packaged food|packed food|tofu|soya chunks|egg products",
    "milling:flour": "atta|aata|आटा|flour|besan|बेसन|maida|मैदा|suji|सूजी|atta chakki|आटा चक्की|chakki|चक्की|flour mill|dal mill|daal mill|दाल मिल|rice mill|राइस मिल|chawal mill|चावल मिल|pulses milling",
    "dairy:dairy": "doodh|dudh|दूध|milk|मिल्क|dairy|डेयरी|paneer|पनीर|ghee|घी|dahi|दही|curd|makkhan|मक्खन|butter|lassi|लस्सी|khoya|mawa|खोया|मावा|cheese|चीज|ice cream|आइसक्रीम|kulfi|कुल्फी|chaach|छाछ|flavoured milk",
    "meat:meat": "meat products|meat processing|chicken products|मीट|meat|sausage|salami|kabab|कबाब|chicken|चिकन|mutton|मटन",
    "fish:fish": "fish|फिश|machli|machhli|मछली|prawn|prawns|jhinga|झींगा|seafood",
    "veg_oil:oil": "oil mill|तेल मिल|tel mill|kachi ghani|कच्ची घानी|kolhu|कोल्हू|sarson ka tel|सरसों का तेल|edible oil|cooking oil|mungfali ka tel|mustard oil|khane ka tel|खाने का तेल|nariyal tel|til ka tel|tel ghani",
    "slaughter:slaughter": "slaughter house|slaughterhouse|boochadkhana|बूचडखाना|slaughtering",
    "supplement:supplement": "supplement|supplements|सप्लीमेंट|सप्लीमेंट्स|nutraceutical|nutraceuticals|न्यूट्रास्यूटिकल|protein powder|प्रोटीन पाउडर|whey protein|whey|vitamin|vitamins|विटामिन|multivitamin|health supplement|food supplement|omega",
    "proprietary:proprietary": "proprietary food|proprietary|प्रोप्राइटरी",
    "non_specified:novel": "novel food|non specified food|नॉवेल फूड",
    "ayurveda:ayurveda_aahara": "ayurveda aahara|ayurveda aahar|ayurved aahar|आयुर्वेद आहार",
    "radiation:irradiated": "irradiation|irradiated food|radiation processing",
    "substances:additive": "food additive|food additives|food colour|food color|preservative banate|flavouring agent|फूड कलर",
    "unclear_health:health": "health mix|हेल्थ मिक्स|health drink|हेल्थ ड्रिंक|energy bar|protein bar|प्रोटीन बार|immunity|इम्यूनिटी|immunity booster|herbal|हर्बल|ayurvedic|आयुर्वेदिक|kadha|काढा|chyawanprash|च्यवनप्राश|"
                             "superfood|diabetic|डायबिटीज|diabetes|sugar control|weight loss|giloy|गिलोय|ashwagandha|अश्वगंधा|health powder|nutrition mix|energy drink|moringa|मोरिंगा",
}
ACTIVITIES = {
    "manufacture": "मैन्युफैक्चर|मैन्यूफैक्चर|मैन्युफैक्चरर|मैन्यूफैक्चरिंग|मेकिंग|प्रोड्यूस|यूनिट लगानी|banta|banti|बनता|बनती|banate|banata|banati|banaate|bana|banana|banani|banaane|banane|banakar|banayenge|banaunga|banaungi|बनाते|बनाता|बनाती|बनाना|बनाकर|बनाने|बनाएंगे|बनाऊंगा|बनाऊंगी|manufacture|manufacturing|manufacturer|मैन्युफैक्चरिंग|making|make|makes|produce|production|प्रोडक्शन|"
                   "factory|फैक्ट्री|karkhana|कारखाना|processing unit|unit lagani|taiyar karte|तैयार करते|prepare|bnate|bnati|bnata|mill|मिल|chakki chalate|udyog|उद्योग",
    "repack": "repack|repacking|repacker|रीपैक|रीपैकिंग|khula maal pack|loose maal pack|chhote packet|छोटे पैकेट|pack karke bechte|packing karke|पैक करके बेचते|bulk mein kharid kar pack",
    "relabel": "relabel|relabelling|relabeler|apna label|अपना लेबल|apne brand ka label|third party se banwa|third party se banwate|doosre se banwa|दूसरे से बनवा|doosron se banwa|दूसरों से बनवाते|white label|private label|contract manufacturer se",
    "retail": "dukaan|dukan|दुकान|shop|शॉप|retail|retailer|रिटेल|kirana|किराना|grocery|general store|store hai|supermarket",
    "wholesale": "wholesale|wholesaler|होलसेल|thok|थोक|thok vyapar",
    "distribute": "distributor|distribution|डिस्ट्रीब्यूटर|distributorship|stockist|super stockist",
    "storage": "godown|गोदाम|godaam|warehouse|वेयरहाउस|cold storage|कोल्ड स्टोरेज|storage",
    "transport": "food transport|transporter|ट्रांसपोर्टर|milk tanker|reefer van|transport ka kaam|ट्रांसपोर्ट का काम",
    "restaurant": "restaurant|restaurent|रेस्टोरेंट|रेस्तरां|रेस्टोरेन्ट|cafe|कैफे|cloud kitchen|क्लाउड किचन|bhojanalay|भोजनालय|eatery|takeaway",
    "caterer": "catering|caterer|कैटरिंग|केटरिंग|shaadi mein khana|शादी में खाना|halwai ka kaam shaadi|party orders|shaadiyon mein khana|शादियों में खाना",
    "canteen": "canteen|कैंटीन|mess|मेस|cafeteria",
    "food_vending": "dhaba|ढाबा|tiffin|टिफिन|tiffin service|dabba|डब्बा|dabbawala|dabba service|food stall|फूड स्टॉल|stall|स्टॉल|banquet hall|boarding house",
    "hawker": "thela|ठेला|theli|rehri|rehdi|रेहडी|hawker|pheri|फेरी|food truck|फूड ट्रक|street food|स्ट्रीट फूड|khomcha|food cart",
    "petty": "chai ki dukaan|chai ki dukan|चाय की दुकान|tea stall|tea shop|chai stall|chai ka stall|चाय का स्टॉल",
    "hotel": "lodging hotel|star hotel|hotel rooms|hotel with rooms|resort|रिसॉर्ट",
    "hotel_ambiguous": "hotel|होटल",
    "import": "import|importer|imported|इम्पोर्ट|इंपोर्ट|aayaat|आयात|videsh se mangwa|videsh se mangate|विदेश से मंगाते",
}
SPECIAL = {
    "export": "export|exporter|exports|एक्सपोर्ट|niryaat|निर्यात|videsh bhejte|विदेश भेजते|videsh mein bechte|विदेश में बेचते",
    "online": "online|ऑनलाइन|website|वेबसाइट|amazon|अमेजन|flipkart|फ्लिपकार्ट|swiggy|स्विगी|zomato|जोमैटो|instagram|इंस्टाग्राम|meesho|blinkit|e commerce|ecommerce|ई कॉमर्स|apni app|whatsapp par order|internet par",
    "railway": "railway station|रेलवे स्टेशन|railway|रेलवे|platform par stall|station par",
    "airport": "airport|एयरपोर्ट|seaport|bandargah|बंदरगाह|hawai adda|हवाई अड्डा|हवाई अड्डे",
    "central_govt": "central government office|kendra sarkar|केंद्र सरकार|central govt|central government|kendriya karyalay",
    "other_state": "doosre rajya|doosre state|dusre state|dusre rajya|दूसरे राज्य|दूसरे राज्यों|do rajya|do rajyon|दो राज्य|दो राज्यों|2 rajya|2 rajyon|2 state|2 states|do state|two states|3 states|teen rajya|teen rajyon|तीन राज्यों|multiple states|alag alag state|alag alag rajya|अलग अलग राज्य|अलग अलग राज्यों|dono state|dono rajyon|दोनों राज्यों|another state|other state|kai rajyon|kai rajya|कई राज्यों",
    "home": "ghar se|ghar par|ghar pe|ghar mein|घर से|घर पर|घर में|घर पे|home based|from home|at home|home kitchen|होम किचन|ghar ki rasoi|home bakery|home baker|homemade|home made|home business|घर की रसोई|gharelu|घरेलू",
    "street_cert": "street vendor certificate|vending certificate|street vendors act|वेंडिंग सर्टिफिकेट|nagar nigam ka vending|vendor card|street vendor card|certificate of vending|स्ट्रीट वेंडर कार्ड",
    "borewell": "borewell|bore well|boring|बोरवेल|बोरिंग|tubewell|ट्यूबवेल|ground water|groundwater|handpump|hand pump|kuan|kuen|कुएं|कुआं",
    "tap": "nal ka paani|nal ka pani|नल का पानी|municipal|nagar nigam ka paani|नगर निगम का पानी|public supply|jal board|जल बोर्ड|sarkari paani|supply ka paani|सप्लाई का पानी",
}
DOC_WORDS = {
    "photo": "photo|photograph|फोटो|passport photo|passport size photo|tasveer|तस्वीर",
    "photo_id": "aadhaar|aadhar|adhar|aadhar card|aadhaar card|आधार|आधार कार्ड|pan card|पैन कार्ड|voter id|voter card|वोटर आईडी|वोटर कार्ड|photo id|फोटो आईडी|id proof|id card|आईडी|pahchan patra|पहचान पत्र|driving licence|driving license",
    "address_proof": "address proof|एड्रेस प्रूफ|pate ka proof|पते का प्रूफ|पता प्रमाण|proof of address|pate ka praman",
    "possession": "rent agreement|रेंट एग्रीमेंट|kirayanama|किरायानामा|bijli bill|bijli ka bill|बिजली बिल|बिजली का बिल|electricity bill|sale deed|सेल डीड|registry|रजिस्ट्री|possession proof|lease",
    "persons_list": "directors list|director ki list|partner ki list|malik ki list|list of directors|मालिक की लिस्ट|list of partners",
    "constitution_doc": "partnership deed|पार्टनरशिप डीड|moa|aoa|memorandum|self declaration|सेल्फ डिक्लेरेशन|constitution document",
    "form_ix": "form ix|form 9|form nine|nomination form|फॉर्म 9|nominee form",
    "layout_plan": "layout|layout plan|लेआउट|लेआउट प्लान|blueprint|naksha|नक्शा",
    "unit_photos": "unit photos|unit ki photo|factory ki photo|kitchen ki photo|यूनिट की फोटो|production unit photo",
    "equipment_list": "equipment list|machine list|machine ki list|machinery list|मशीन की लिस्ट|मशीनों की सूची|equipment ki list",
    "water_report": "water report|water test|water test report|paani ki report|paani ki jaanch|पानी की रिपोर्ट|पानी की जांच|वाटर रिपोर्ट|lab report",
    "recall_plan": "recall plan|रिकॉल प्लान|recall",
    "mfr_noc": "manufacturer noc|manufacturer ka noc|noc from manufacturer",
    "cgwa_noc": "cgwa|cgwa noc|borewell ka noc|ground water noc",
    "iec": "iec|import export code|आईईसी",
    "composition": "composition|recipe list|ingredient list",
    "municipal_noc": "nagar nigam noc|nagar nigam ka noc|municipal noc",
    "milk_plan": "milk procurement plan|doodh ka plan",
    "product_spec": "product specification|specification",
}
ALL_WORDS = {"all": "sab|sabhi|saare|sare|all|सब|सभी|सारे|everything|sab kuch|सब कुछ"}

YES = set("haan han ha haa haanji ji jee yes yeah yep yup sahi theek thik bilkul correct right ok okay hanji sure हां हाँ हा जी सही ठीक बिल्कुल यस ओके करेक्ट हांजी done".split())
NO = set("nahi nahin nhi nai na no nope galat wrong not never नहीं नही ना न नो गलत".split())
NEG = set("nahi nahin nhi nai not no dont doesnt without bina naa never havent isnt arent नहीं नही बिना ना missing baaki baki बाकी".split())
POS = set("hai hain h have has got ready taiyar tayyar rakha rakhi karte karta karti bechte bechta bechti banate banati banata yes mil gaya है हैं तैयार रखा करते करता करती बेचते बेचता बेचती बनाते बनाती".split())
REST = {"baaki", "baki", "बाकी", "rest"}
BREAK = {".", ",", "?", "lekin", "magar", "but", "however", "लेकिन", "मगर", "par_", "jabki", "only", "sirf", "bas"}
UNKNOWN = ["pata nahi", "pta nahi", "pata nahin", "maloom nahi", "malum nahi", "nahi pata", "nahin pata", "nahi maloom", "dont know", "do not know", "not sure", "no idea", "yaad nahi", "sure nahi", "pakka nahi",
           "idea nahi", "confirm nahi", "i dont know", "पता नहीं", "नहीं पता", "मालूम नहीं", "नहीं मालूम", "याद नहीं", "पक्का नहीं"]
NONE = ["kuch nahi", "kuch bhi nahi", "koi nahi", "koi bhi nahi", "inme se koi nahi", "inmein se koi nahi", "none", "nothing", "none of these", "aisa kuch nahi", "in mein se kuch nahi", "कुछ नहीं", "कुछ भी नहीं", "कोई नहीं", "कोई भी नहीं", "ऐसा कुछ नहीं", "इनमें से कुछ नहीं"]

L_PRODUCT, L_ACT, L_SPECIAL, L_DOC, L_ALL = (Lexicon(t) for t in (PRODUCTS, ACTIVITIES, SPECIAL, DOC_WORDS, ALL_WORDS))
CONFUSED = ["samajh nahi aaya", "samajh nahi aayi", "samajh nahi", "samjha nahi", "samjhi nahi", "nahi samjha", "nahi samjhi", "nahi samajh", "dont understand", "did not understand", "didnt understand", "matlab kya", "kya matlab", "phir se boliye", "dobara boliye",
            "repeat", "say again", "समझ नहीं आया", "समझ नहीं", "नहीं समझा", "नहीं समझी", "मतलब क्या", "क्या मतलब", "फिर से बोलिए", "दोबारा बोलिए"]
L_PHRASE = Lexicon({"unknown": "|".join(UNKNOWN), "none": "|".join(NONE), "confused": "|".join(CONFUSED)})

SELL = {"bechte", "bechta", "bechti", "bechna", "bech", "bhejte", "bhejta", "bhejti", "sell", "selling", "supply", "courier", "delivery", "बेचते", "बेचता", "बेचती", "बेचना", "भेजते", "भेजता", "भेजती", "सप्लाई", "customer", "customers"}


def polarity(toks, start, end, skip=()):
    """Is the thing at toks[start:end] affirmed or denied? Hindi puts the negation after it."""
    if start > 0 and toks[start - 1] in NEG and (start < 2 or toks[start - 2] not in {",", "."}) and (start > 1 or toks[start - 1] not in {"nahi", "नहीं", "no", "nahin", "nhi"}):
        return False
    if start > 1 and toks[start - 2] in {"dont", "not", "no", "without", "doesnt", "havent"} and toks[start - 1] not in BREAK:
        return False
    i, seen = end, 0
    while i < len(toks) and seen < 6:
        t = toks[i]
        if t in BREAK:
            break
        if t in NEG:
            return False
        if t in POS:
            return not (i + 1 < len(toks) and toks[i + 1] in NEG)
        if i not in skip:
            seen += 1
        i += 1
    return True


ASKING = set("kya kaisa kaisi kaise kitna kitni kitne kab kyun kyu kyon kaun kahan konsa kaunsa what how when why which who where क्या कैसा कैसी कैसे कितना कितनी कितने कब क्यों कौन कहां ?".split())


def weak_answer(toks):
    """A sentence that only happens to contain 'nahi' or end in 'hai'. The caller checks it is on topic."""
    head = [t for t in toks if t not in {",", ".", "?"}]
    return bool(head) and len(head) > 3 and head[0] not in YES and head[0] not in NO


def yes_no(toks):
    """True, False or None, for a direct answer to a yes/no question."""
    if any(c in ("unknown", "confused") for *_, c in L_PHRASE.find(toks)):
        return None
    head = [t for t in toks if t not in {",", ".", "?"}]
    if not head:
        return None
    if any(t in NO for t in head[:1]) or (head[0] in YES and len(head) > 1 and head[1] in NO and head[1] not in {"na", "ना", "न"}):
        return False
    if head[0] in YES:
        return True
    if any(t in {"nahi", "nahin", "nhi", "nai", "not", "dont", "no", "नहीं", "नही", "galat", "wrong", "गलत", "doesnt", "isnt"} for t in head):
        return False
    if any(t in YES for t in head) or head[-1] in {"hai", "hain", "है", "हैं", "karte", "karta", "karti", "करते", "करता", "करती"}:
        return True
    return None


def extract(text: str, pending: str | None = None) -> dict:
    """Candidate facts in one utterance, each with the words it came from."""
    toks = tokens(text)
    out = {"tokens": toks, "facts": {}, "negated": {}, "evidence": {}, "docs": {}, "yes_no": yes_no(toks), "unknown": False, "none": False}
    phr = L_PHRASE.find(toks)
    out["unknown"] = any(c == "unknown" for *_, c in phr)
    out["none"] = any(c == "none" for *_, c in phr)
    out["confused"] = any(c == "confused" for *_, c in phr)
    out["weak"] = weak_answer(toks) or bool(ASKING & set(toks))
    out["sells_elsewhere"] = False

    def ev(name, s, e):
        out["evidence"].setdefault(name, " ".join(toks[max(0, s - 1):e + 1]))

    prods, details, neg_p = [], [], []
    p_hits = L_PRODUCT.find(toks)
    doc_stage = pending == "docs"
    if not doc_stage:
        for s, e, c in p_hits:
            cls, detail = c.split(":")
            if polarity(toks, s, e):
                prods.append(cls); details.append(detail); ev("products", s, e)
            else:
                neg_p.append(cls)
    # "unclear_health" words describe the product, so they override a plain class: "ayurvedic namkeen".
    if "unclear_health" in prods and "supplement" not in prods:
        prods = [p for p in prods if p == "unclear_health" or p not in {"general", "milling", "dairy"}]
    if prods:
        out["facts"]["products"] = sorted(set(prods)); out["facts"]["product_detail"] = sorted(set(details))
    if neg_p:
        out["negated"]["products"] = sorted(set(neg_p) - set(prods))

    acts, neg_a = [], []
    covered = {i for s, e, _ in p_hits for i in range(s, e)}
    if not doc_stage:
        for s, e, c in L_ACT.find(toks):
            if c == "manufacture" and toks[s] in {"mill", "मिल"} and not prods:
                continue
            if c == "retail" and any(i in covered for i in range(s, e)):
                continue
            after = set(toks[e:e + 3])
            if c == "retail" and after & {"tak", "ko", "तक", "को"} or c == "manufacture" and toks[e:e + 1] in (["se"], ["से"]) and after & {"maal", "lekar", "kharid", "kharidkar", "leke", "माल", "लेकर", "खरीद", "खरीदकर"}:
                continue                               # "factory se maal lekar dukanon tak": neither made nor retailed here
            (acts if polarity(toks, s, e) else neg_a).append(c)
            if c in acts:
                ev("activities", s, e)
    if "relabel" in acts or "repack" in acts:
        acts = [a for a in acts if a != "manufacture"]
    if {"petty", "hawker", "food_vending", "caterer", "canteen", "restaurant"} & set(acts):
        acts = [a for a in acts if a not in {"manufacture", "retail"}] if not ({"factory", "manufacturing", "packaged", "packed"} & set(toks)) else acts
    if not acts and not neg_a and {"milling", "veg_oil"} & set(prods) and {"chakki", "mill", "चक्की", "मिल", "kolhu", "कोल्हू", "ghani", "घानी"} & set(toks):
        acts = ["manufacture"]; ev("activities", 0, len(toks))
    if not acts and not neg_a and {"bakery", "बेकरी"} & set(toks):
        acts = ["manufacture"]; ev("activities", 0, len(toks))        # a bakery bakes; selling alone is a shop
    words = " ".join(toks)
    if re.search(r"\b(videsh|foreign|china|dubai|bahar ke desh)\b.*\b(mangw?a|mangate|mangaate)|(विदेश|चीन|दुबई).*(मंगवा|मंगा)", words) and "import" not in neg_a:
        acts = [a for a in acts if a != "manufacture"] + ["import"]; ev("activities", 0, len(toks))
    if re.search(r"\bbanwa|बनवा", words) and re.search(r"\b(apn[aei]|own)\b.*\b(brand|label|naam|name)|(अपना|अपने|अपनी).*(ब्रांड|लेबल|नाम)", words) and not doc_stage:
        acts = [a for a in acts if a != "manufacture"] + ["relabel"]; ev("activities", 0, len(toks))
    if acts:
        out["facts"]["activities"] = sorted(set(acts))
    if neg_a:
        out["negated"]["activities"] = sorted(set(neg_a) - set(acts))

    sp = L_SPECIAL.find(toks)
    spans = {i for s, e, _ in sp for i in range(s, e)}
    for s, e, c in sp:
        val = polarity(toks, s, e, skip=spans)
        if c == "other_state" and val and SELL & set(toks[max(0, s - 4):e + 6]):
            out["sells_elsewhere"] = True              # selling into another State is not a unit there
            continue
        if c == "tap":
            if val: out["facts"].setdefault("groundwater", False); ev("groundwater", s, e)
            continue
        name = {"other_state": "multi_state", "home": "home_based", "borewell": "groundwater", "street_cert": "street_vendor_registered"}.get(c, c)
        if c in ("railway", "airport", "central_govt"):
            if val:
                out["facts"]["premises"] = c; ev("premises", s, e)
            else:
                out["negated"].setdefault("premises", []).append(c)
            continue
        if c == "export":
            out["facts"]["export"] = "yes" if val else "no"; ev("export", s, e); continue
        out["facts"][name] = val; ev(name, s, e)

    reading, problem = turnover_from(text, expecting=pending in ("turnover", "turnover_exact"))
    if reading:
        out["turnover"] = reading
    out["money_problem"] = problem

    if pending == "docs" or any(c for *_, c in L_DOC.find(toks)):
        out["docs"] = _docs(toks)
    for w, v in (("partnership", "partnership"), ("partner", "partnership"), ("partners", "partnership"), ("पार्टनरशिप", "partnership"), ("private limited", "company"), ("pvt", "company"), ("company", "company"), ("कंपनी", "company"), ("llp", "llp"),
                 ("proprietor", "proprietorship"), ("proprietorship", "proprietorship"), ("akela", "proprietorship"), ("akele", "proprietorship"), ("akeli", "proprietorship"), ("अकेले", "proprietorship"), ("अकेला", "proprietorship"), ("अकेली", "proprietorship"),
                 ("sole", "proprietorship"), ("single", "proprietorship"), ("प्रोपराइटर", "proprietorship"), ("khud ka", "proprietorship"), ("self help group", "shg_cooperative"), ("shg", "shg_cooperative"), ("cooperative", "shg_cooperative"), ("trust", "shg_cooperative")):
        if f" {w} " in f" {' '.join(toks)} " and not doc_stage:
            out["facts"]["constitution"] = v; break
    return out


def _docs(toks):
    """'photo aur aadhaar hai lekin rent agreement nahi hai' -> {photo: have, photo_id: have, possession: missing}"""
    hits = {s: (e, c) for s, e, c in L_DOC.find(toks) + [(s, e, "__all__") for s, e, _ in L_ALL.find(toks)]}
    res, group, i, lead = {}, [], 0, None
    if L_PHRASE.find(toks) and any(c == "none" for *_, c in L_PHRASE.find(toks)):
        return {"__all__": "missing"}

    def close(v):
        for g in group:
            res[g] = v
        group.clear()

    while i < len(toks):
        if i in hits:
            e, c = hits[i]
            if lead is not None:
                res[c] = lead
            else:
                group.append(c)
            i = e; continue
        t = toks[i]
        if t in REST and not group:                    # "photo hai, baaki nahi"
            res["__all__"] = "missing" if set(toks[i + 1:i + 4]) & (NEG - REST) else "have"
            i += 4; continue
        if t in NEG:
            if group:
                close("missing"); lead = None
                if i + 1 < len(toks) and toks[i + 1] in {"hai", "hain", "है", "हैं"}:
                    i += 1
            else:
                lead = "missing" if t in {"dont", "no", "not", "without", "bina", "बिना", "missing", "havent"} else None
        elif t in {"have", "got"} and not group:
            lead = lead or "have"
        elif t in {"hai", "hain", "h", "है", "हैं", "ready", "taiyar", "तैयार", "available"} and group:
            if i and re.search(r"(w[a]+n[ai]|van[ai]|r[a]+na|karn[ai]|len[ai]|l[a]+n[ai]|milna|banana|वाना|राना|लेना|लेनी|लाना|लानी|मिलना|बनाना|वानी|करनी)$", toks[i - 1]):
                close("missing")                       # "naksha banwana hai": still to be made
            elif i + 1 < len(toks) and toks[i + 1] in NEG - REST:
                i += 1; close("missing")
            else:
                close("have")
            lead = None
        elif t in {"lekin", "but", "लेकिन", "magar", "."}:
            lead = None
        i += 1
    if group:
        close("have")
    if "__all__" in res and len(res) > 1 and res["__all__"] == "have":
        pass                                           # "sab hai, bas layout nahi": exceptions win later
    return res
