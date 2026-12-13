"""Builds the business-specific checklist from confirmed facts and the engine's decision.

status    : applicable | conditional | inapplicable | unresolved   (does the rule apply?)
readiness : ready | missing | unmet | check | info                 (is this business ready for it?)
"""
from __future__ import annotations

from .engine import FOOD_SERVICE, MAKING, REGISTRATIONS


def T(en, hing, hi):
    return {"en": en, "hing": hing, "hi": hi}


DOCS = {
    "photo": T("Applicant's photo", "Applicant ki photo", "आवेदक की फोटो"),
    "photo_id": T("Government photo ID (Aadhaar, PAN, Voter ID etc.)", "Sarkari photo ID (Aadhaar, PAN, Voter ID)", "सरकारी फोटो पहचान पत्र (आधार, पैन, वोटर आईडी)"),
    "address_proof": T("Proof of address of the business premises", "Business ki jagah ka address proof", "व्यवसाय की जगह का पता प्रमाण"),
    "persons_list": T("List of proprietor/partners/directors with contact details, on letterhead", "Malik/partner/director ki list, letterhead par", "मालिक/पार्टनर/डायरेक्टर की सूची, लेटरहेड पर"),
    "possession": T("Proof of possession of premises (sale deed, rent agreement, electricity bill)", "Jagah ke kabze ka proof (rent agreement, bijli bill, sale deed)", "जगह के कब्ज़े का प्रमाण (रेंट एग्रीमेंट, बिजली बिल, सेल डीड)"),
    "constitution_doc": T("Constitution document (proprietor's self-declaration, partnership deed, or MoA/AoA)", "Firm ka constitution document (self declaration, partnership deed ya MoA/AoA)", "फर्म का गठन दस्तावेज़ (स्व-घोषणा, पार्टनरशिप डीड या MoA/AoA)"),
    "form_ix": T("Form IX: nomination of person, on letterhead", "Form IX: nominee ka form", "फॉर्म IX: नामित व्यक्ति का फॉर्म"),
    "layout_plan": T("Blueprint/layout plan with dimensions and area allocation", "Unit ka layout plan, naap ke saath", "यूनिट का लेआउट प्लान, नाप के साथ"),
    "unit_photos": T("Production unit photographs", "Production unit ki photos", "प्रोडक्शन यूनिट की तस्वीरें"),
    "equipment_list": T("List of equipment with number, capacity and horse power", "Machine ki list: ginti, capacity aur HP", "मशीनों की सूची: गिनती, क्षमता और HP"),
    "water_report": T("Water analysis report from a recognised/public health laboratory", "Paani ki jaanch report, recognised lab se", "मान्यता प्राप्त लैब से पानी की जांच रिपोर्ट"),
    "recall_plan": T("Recall plan, on letterhead", "Recall plan, letterhead par", "रिकॉल प्लान, लेटरहेड पर"),
    "mfr_noc": T("NOC from the manufacturer", "Manufacturer se NOC", "निर्माता से NOC"),
    "milk_plan": T("Source or procurement plan for milk", "Doodh kahan se aayega, uska plan", "दूध की खरीद का प्लान"),
    "meat_source": T("Source of raw material (meat)", "Kachche maal (meat) ka source", "कच्चे माल (मीट) का स्रोत"),
    "municipal_noc": T("NOC from municipal corporation/local body", "Nagar nigam / local body se NOC", "नगर निगम / स्थानीय निकाय से NOC"),
    "product_spec": T("Product specification for each supplement product", "Har supplement product ki specification", "हर सप्लीमेंट उत्पाद का विनिर्देश"),
    "composition": T("Composition of each proprietary product, in the prescribed format", "Har proprietary product ki composition", "हर प्रोप्राइटरी उत्पाद की संरचना"),
    "product_approval": T("Product approval from FSSAI HQ (needed before applying)", "FSSAI HQ se product approval (apply karne se pehle)", "FSSAI मुख्यालय से उत्पाद मंज़ूरी (आवेदन से पहले)"),
    "pesticide_report": T("Pesticide residue report of water", "Paani ki pesticide residue report", "पानी की कीटनाशक अवशेष रिपोर्ट"),
    "iec": T("Import Export Code (IEC) issued by DGFT", "DGFT ka Import Export Code (IEC)", "DGFT का इम्पोर्ट एक्सपोर्ट कोड (IEC)"),
    "export_declaration": T("Declaration that export-only products will not be sold in India", "Declaration: export wala maal India mein nahi bikega", "घोषणा: निर्यात वाला माल भारत में नहीं बिकेगा"),
    "vehicle_list": T("List of vehicle registration numbers", "Gaadiyon ke registration number ki list", "गाड़ियों के रजिस्ट्रेशन नंबर की सूची"),
    "cgwa_noc": T("NOC from CGWA for ground water extraction", "Borewell/ground water ke liye CGWA ka NOC", "भूजल निकालने के लिए CGWA का NOC"),
}

W_LIST = T("On the official document list for this route.", "Is raaste ki official document list mein hai.", "इस रास्ते की आधिकारिक दस्तावेज़ सूची में है।")


def build(f: dict, d, docs: dict) -> list:
    items = []
    if d.status == "DEEMED":
        items.append(_c("deemed", T("Keep your Street Vendors Act registration valid", "Street Vendors Act ka registration valid rakhein", "स्ट्रीट वेंडर्स एक्ट का रजिस्ट्रेशन वैध रखें"), "applicable", "info",
                        T("It is what makes you deemed registered.", "Isi se aap deemed registered hain.", "इसी से आप डीम्ड रजिस्टर्ड हैं।"), ["GAZ-2.1.1(7)"]))
        _hygiene(items, f, registration=True, making=False)
        return items

    if not d.level:
        if d.status == "UNRESOLVED":
            _open_points(items, d)
        return items

    reg = d.level in REGISTRATIONS
    acts, prods = set(f.get("activities") or []), set(f.get("products") or [])
    making = bool(acts & MAKING)

    def doc(i, status, why, src):
        st = docs.get(i)
        ready = {"have": "ready", "missing": "missing"}.get(st, "check")
        if status == "inapplicable":
            ready = "info"
        items.append({"id": i, "group": "document", "title": DOCS[i], "status": status, "readiness": ready, "why": why, "sources": src})

    if reg:
        doc("photo", "applicable", W_LIST, ["DREG-1"])
        doc("photo_id", "applicable", W_LIST, ["DREG-1"])
        same = f.get("address_same_as_id")
        why = {True: T("Not needed: your premises address matches your photo ID.", "Zaroorat nahi: jagah ka pata ID wala hi hai.", "ज़रूरत नहीं: जगह का पता ID वाला ही है।"),
               False: T("Needed because your premises address differs from your photo ID.", "Zaroori hai, kyunki jagah ka pata ID se alag hai.", "ज़रूरी है, क्योंकि जगह का पता ID से अलग है।"),
               None: T("Needed only if the premises address differs from your photo ID.", "Tabhi chahiye jab jagah ka pata ID se alag ho.", "तभी चाहिए जब जगह का पता ID से अलग हो।")}[same]
        doc("address_proof", {True: "inapplicable", False: "applicable", None: "conditional"}[same], why, ["DREG-1"])
    else:
        base = ["DLIC-B1"] if making else ["DLIC-A1"]
        for i in ("persons_list", "photo_id", "possession", "constitution_doc"):
            doc(i, "applicable", W_LIST, base)
        con = f.get("constitution")
        doc("form_ix", "conditional" if con is None else "inapplicable" if con == "proprietorship" else "applicable",
            T("Not applicable to a proprietor.", "Proprietor par laagu nahi hota.", "प्रोपराइटर पर लागू नहीं होता।") if con in (None, "proprietorship") else W_LIST, base)
        only_relabel = making and acts & MAKING == {"relabel"}
        water = f.get("water_ingredient")
        w_status = {True: "applicable", False: "inapplicable", None: "conditional"}[water]
        w_why = T("Required only if water is an ingredient in the food.", "Tabhi chahiye jab paani khane ka ingredient ho.", "तभी चाहिए जब पानी खाने की सामग्री हो।")
        if making:
            if not only_relabel:
                for i in ("layout_plan", "unit_photos", "equipment_list"):
                    doc(i, "applicable", W_LIST, ["DLIC-B1"])
                doc("water_report", w_status, w_why, ["DLIC-B1"])
            doc("recall_plan", "applicable", W_LIST, ["DLIC-B1"])
            if acts & {"relabel", "repack"}:
                doc("mfr_noc", "applicable", W_LIST, ["DLIC-B2"])
            for p, ids in {"dairy": ["milk_plan"], "meat": ["meat_source", "municipal_noc"], "slaughter": ["municipal_noc"],
                           "supplement": ["product_spec"], "proprietary": ["composition"], "non_specified": ["product_approval"]}.items():
                if p in prods:
                    for i in ids:
                        if not any(x["id"] == i for x in items):
                            doc(i, "applicable", W_LIST, ["DLIC-B2"] + (["KOB-non_specified"] if p == "non_specified" else []))
            if f.get("packaged_water"):
                doc("pesticide_report", "applicable", W_LIST, ["DLIC-B2"])
            if "exporter_mfr" in d.kobs:
                doc("iec", "applicable", W_LIST, ["DLIC-B3"]); doc("export_declaration", "applicable", W_LIST, ["DLIC-B3"])
        elif acts & (FOOD_SERVICE | {"hotel"}):
            doc("water_report", w_status, w_why, ["DLIC-A2"])
        if "importer" in d.kobs or "merchant_export" in d.kobs:
            if not any(x["id"] == "iec" for x in items):
                doc("iec", "applicable", W_LIST, ["DLIC-A2"])
        if "merchant_export" in d.kobs:
            doc("export_declaration", "applicable", W_LIST, ["DLIC-A2"])
        if ("importer" in d.kobs or d.also_head_office) and not any(x["id"] == "recall_plan" for x in items):
            doc("recall_plan", "applicable", W_LIST, ["DLIC-A2"])
        if "transport" in acts:
            doc("vehicle_list", "applicable", W_LIST, ["DLIC-A2"])
        gw = f.get("groundwater")
        if making or acts & FOOD_SERVICE:
            doc("cgwa_noc", {True: "applicable", False: "inapplicable", None: "conditional"}[gw],
                T("Applies if you extract ground water, for example from a borewell.", "Borewell ya ground water nikaalte hain to laagu hai.", "बोरवेल या भूजल निकालते हैं तो लागू है।"), ["DLIC-C"])

    form = "A" if reg else "B"
    items.append(_c("form", T(f"Application in Form {form}", f"Form {form} mein application", f"फॉर्म {form} में आवेदन"), "applicable", "info",
                    T("A mock draft is in this pack. You file the real one yourself on FoSCoS.", "Iska mock draft is pack mein hai. Asli form aap khud FoSCoS par bharenge.", "इसका मॉक ड्राफ्ट इस पैक में है। असली फॉर्म आप खुद FoSCoS पर भरेंगे।"),
                    ["REG-2.1.1(1)" if reg else "REG-2.1.3"]))
    fee = f"{d.fee:,}"
    items.append(_c("fee", T(f"Annual fee: Rs {fee}", f"Saalana fee: Rs {fee}", f"सालाना फीस: ₹{fee}"), "applicable", "info",
                    T("Unpaid annual fee means the registration or licence is deemed suspended.", "Saalana fee nahi bhari to registration/licence suspend maana jaayega.", "सालाना फीस नहीं भरी तो रजिस्ट्रेशन/लाइसेंस निलंबित माना जाएगा।"),
                    [_kob_source(d), "GAZ-2.1.7(2)"]))
    _hygiene(items, f, registration=reg, making=making)
    if not reg and making and f.get("home_based"):
        ra = f.get("residential_access")
        items.append(_c("residential_access", T("Manufacturing area must not open directly into a residential area", "Banane ki jagah ghar ke rehne wale hisse mein seedhi nahi khulni chahiye", "बनाने की जगह घर के रहने वाले हिस्से में सीधी नहीं खुलनी चाहिए"),
                        "applicable", {True: "unmet", False: "ready", None: "check"}[ra],
                        T("This applies on the licence route (Schedule 4, Part II).", "Yeh licence wale raaste par laagu hai (Schedule 4, Part II).", "यह लाइसेंस वाले रास्ते पर लागू है (अनुसूची 4, भाग II)।"), ["REG-S4P2(1.3)"]))
    if reg:
        items.append(_c("return", T("Annual return in Form D-1", "Form D-1 mein annual return", "फॉर्म D-1 में वार्षिक रिटर्न"), "inapplicable", "info",
                        T("The return clause covers manufacturers and importers who hold a licence.", "Yeh niyam licence wale manufacturer aur importer ke liye hai.", "यह नियम लाइसेंस वाले निर्माता और आयातक के लिए है।"), ["REG-2.1.13"]))
    elif making or "import" in acts:
        items.append(_c("return", T("Annual return in Form D-1 by 31 May each year", "Har saal 31 May tak Form D-1 return", "हर साल 31 मई तक फॉर्म D-1 रिटर्न"), "applicable", "info",
                        T("A duty after the licence is granted.", "Licence milne ke baad ki zimmedari.", "लाइसेंस मिलने के बाद की ज़िम्मेदारी।"), ["REG-2.1.13", "GAZ-2.1.7(2)"]))
    if not reg and making:
        items.append(_c("technical_person", T("At least one qualified technical person supervising production", "Production dekhne ke liye ek qualified technical person", "उत्पादन देखने के लिए एक योग्य तकनीकी व्यक्ति"), "applicable", "check",
                        T("A condition of licence. Form B asks for this person's name and qualification.", "Licence ki shart hai. Form B mein naam aur qualification poochte hain.", "लाइसेंस की शर्त है। फॉर्म B में नाम और योग्यता पूछते हैं।"), ["REG-A3(4)"]))
    items.append(_c("renewal", T("Periodic renewal", "Baar-baar renewal", "बार-बार नवीनीकरण"), "inapplicable", "info",
                    T("Since the 2026 amendment it stays valid unless suspended, cancelled or surrendered.", "2026 ke badlaav ke baad renewal nahi; suspend, cancel ya surrender hone tak valid.", "2026 के बदलाव के बाद नवीनीकरण नहीं; निलंबित, रद्द या सरेंडर होने तक वैध।"), ["GAZ-2.1.7(1)", "FAQ-4"]))
    if d.also_head_office:
        items.append(_c("head_office", T("Separate Head Office/Registered Office Central Licence", "Head Office ke liye alag Central Licence", "हेड ऑफिस के लिए अलग केंद्रीय लाइसेंस"), "applicable", "info",
                        T("Food business activity in two or more States/UTs.", "Do ya zyada rajyon mein food business hai.", "दो या ज़्यादा राज्यों में खाद्य व्यवसाय है।"), ["KOB-head_office"]))
    _open_points(items, d)
    return items


def _open_points(items, d):
    for o in d.open_points:
        items.append(_c(f"open_{o['id']}", OPEN_TITLES[o["id"]], "unresolved", "info", OPEN_WHY[o["id"]], o["sources"]))


def _kob_source(d):
    from .engine import KOBS
    return KOBS[d.governing_kob]["source"]


def _c(i, title, status, readiness, why, sources):
    return {"id": i, "group": "compliance", "title": title, "status": status, "readiness": readiness, "why": why, "sources": sources}


def _hygiene(items, f, registration, making):
    w, p = f.get("water_potable"), f.get("premises_clean")
    r = lambda v: {True: "ready", False: "unmet", None: "check"}[v]
    items.append(_c("water_potable", T("Potable (drinking quality) water for food", "Khane ke kaam mein peene laayak paani", "खाने के काम में पीने लायक पानी"), "applicable", r(w),
                    T("Basic hygiene rule. You declare this yourself, so it must be true first.", "Hygiene ka zaroori niyam. Aap khud declare karte hain, isliye pehle sach hona chahiye.", "स्वच्छता का ज़रूरी नियम। आप खुद घोषणा करते हैं, इसलिए पहले सच होना चाहिए।"),
                    ["REG-S4P1(5)"] if registration and making else ["REG-S4P1A(8)"] if registration else ["REG-S4P2(4.1.1)", "REG-2.1.2(5)"]))
    if registration and not making:            # Schedule 4 Part I has its own section for vendors and non-manufacturing units
        items.append(_c("premises_clean", T("Away from rubbish, open drains and stray animals, with food kept covered", "Kachre, khuli naali aur jaanwaron se door; khana dhaka hua", "कचरे, खुली नाली और जानवरों से दूर; खाना ढका हुआ"), "applicable", r(p),
                        T("Basic hygiene rule for vendors and non-manufacturing units.", "Vendor aur non-manufacturing unit ka hygiene niyam.", "वेंडर और गैर-निर्माण इकाई का स्वच्छता नियम।"), ["REG-S4P1A(1)", "REG-S4P1A(16)"]))
        return
    items.append(_c("premises_clean", T("Clean surroundings, with nets or screens on windows and doors", "Saaf jagah, khidki-darwazon par jaali", "साफ जगह, खिड़की-दरवाज़ों पर जाली"), "applicable", r(p),
                    T("Basic hygiene rule under Schedule 4.", "Schedule 4 ka hygiene niyam.", "अनुसूची 4 का स्वच्छता नियम।"),
                    ["REG-S4P1(1)", "REG-S4P1(5b)"] if registration else ["REG-S4P2(2.5)", "REG-2.1.2(5)"]))


OPEN_TITLES = {
    "order_vs_table": T("Two official documents point to different routes", "Do official documents alag raasta bata rahe hain", "दो आधिकारिक दस्तावेज़ अलग रास्ता बता रहे हैं"),
    "online_sales": T("Does online selling also need the E-Commerce Central Licence?", "Kya online bechne ke liye E-Commerce Central Licence bhi chahiye?", "क्या ऑनलाइन बेचने के लिए ई-कॉमर्स केंद्रीय लाइसेंस भी चाहिए?"),
    "per_unit_turnover": T("Is turnover counted per unit or for all units together?", "Turnover har unit ka alag ginein ya sabka milakar?", "टर्नओवर हर यूनिट का अलग गिनें या सबका मिलाकर?"),
    "product_class": T("Is the product a regular food, a supplement, a proprietary food or Ayurveda Aahara?", "Product aam khana hai, supplement hai, proprietary hai ya Ayurveda Aahara?", "उत्पाद सामान्य खाद्य है, सप्लीमेंट है, प्रोप्राइटरी है या आयुर्वेद आहार?"),
    "export_type": T("Are export goods made only to the importing country's standard?", "Export ka maal sirf videshi standard ka hai?", "निर्यात का माल सिर्फ विदेशी मानक का है?"),
    "premises_not_listed": T("This activity at this special premises is not in the official table", "Is khaas jagah par yeh kaam official table mein nahi hai", "इस खास जगह पर यह काम आधिकारिक तालिका में नहीं है"),
    "band_not_listed": T("The official table lists no row for this activity at this turnover", "Is turnover par is kaam ki line official table mein nahi hai", "इस टर्नओवर पर इस काम की पंक्ति आधिकारिक तालिका में नहीं है"),
    "hotel_star": T("Hotel route depends on star rating, and the table's rows overlap", "Hotel ka raasta star rating par hai, aur table ki lines takraati hain", "होटल का रास्ता स्टार रेटिंग पर है, और तालिका की पंक्तियां टकराती हैं"),
    "turnover_band": T("Turnover is not certain enough to pick a band", "Turnover pakka nahi, isliye band tay nahi", "टर्नओवर पक्का नहीं, इसलिए बैंड तय नहीं"),
}
OPEN_WHY = {
    "order_vs_table": T("The 13 March 2026 order gives Registration up to Rs 1.5 crore for all. The later FoSCoS table lists this kind of business under State Licence. This pack follows the later, more specific table; confirm before filing.",
                        "13 March 2026 ke order mein Rs 1.5 crore tak sabko Registration hai. Baad ki FoSCoS table mein is kaam ke liye State Licence hai. Hum baad wali, zyada specific table maan rahe hain; file karne se pehle confirm karein.",
                        "13 मार्च 2026 के आदेश में ₹1.5 करोड़ तक सबको रजिस्ट्रेशन है। बाद की FoSCoS तालिका में इस काम के लिए स्टेट लाइसेंस है। हम बाद वाली, ज़्यादा विशिष्ट तालिका मान रहे हैं; फाइल करने से पहले पुष्टि करें।"),
    "online_sales": T("The table defines E-Commerce broadly and puts it under Central Licence, but does not say how it treats a maker selling its own goods online.",
                      "Table mein E-Commerce ki paribhasha bahut badi hai aur Central Licence likha hai, par apna maal online bechne wale maker par saaf nahi likha.",
                      "तालिका में ई-कॉमर्स की परिभाषा बहुत बड़ी है और केंद्रीय लाइसेंस लिखा है, पर अपना माल ऑनलाइन बेचने वाले निर्माता पर साफ नहीं लिखा।"),
    "per_unit_turnover": T("The order does not say whether the limit is checked per unit or for the whole business.", "Order mein saaf nahi ki limit har unit par hai ya poore business par.", "आदेश में साफ नहीं कि सीमा हर यूनिट पर है या पूरे व्यवसाय पर।"),
    "product_class": T("The product could be an ordinary food, a supplement, a proprietary food or Ayurveda Aahara, and each has a different route.", "Product aam khana, supplement, proprietary food ya Ayurveda Aahara ho sakta hai, aur har ek ka raasta alag hai.", "उत्पाद सामान्य खाद्य, सप्लीमेंट, प्रोप्राइटरी फूड या आयुर्वेद आहार हो सकता है, और हर एक का रास्ता अलग है।"),
    "export_type": T("If yes, the Exporter - Manufacturer row (Central Licence) applies.", "Haan to Exporter - Manufacturer (Central Licence) laagu hoga.", "हां तो Exporter - Manufacturer (केंद्रीय लाइसेंस) लागू होगा।"),
    "premises_not_listed": T("We will not guess a route the table does not show.", "Jo table mein nahi, uska andaaza hum nahi lagate.", "जो तालिका में नहीं, उसका अंदाज़ा हम नहीं लगाते।"),
    "band_not_listed": T("We will not guess a route the table does not show.", "Jo table mein nahi, uska andaaza hum nahi lagate.", "जो तालिका में नहीं, उसका अंदाज़ा हम नहीं लगाते।"),
    "hotel_star": T("A small hotel up to 4 star can match both the Registration and the State Licence rows.", "4 star tak ka chhota hotel Registration aur State Licence dono lines mein aa sakta hai.", "4 स्टार तक का छोटा होटल रजिस्ट्रेशन और स्टेट लाइसेंस दोनों पंक्तियों में आ सकता है।"),
    "turnover_band": T("Your range crosses an official limit. Check your books or ask your accountant.", "Aapki range official limit ke dono taraf hai. Hisaab dekhein ya accountant se poochein.", "आपकी रेंज आधिकारिक सीमा के दोनों तरफ है। हिसाब देखें या अकाउंटेंट से पूछें।"),
}


def readiness(d, items: list) -> dict:
    """Overall state of the case file. Never says eligible, approved or compliant."""
    live = [i for i in items if i["status"] in ("applicable", "conditional")]
    missing = [i["id"] for i in live if i["readiness"] == "missing"]
    unmet = [i["id"] for i in live if i["readiness"] == "unmet"]
    unchecked = [i["id"] for i in live if i["readiness"] == "check"]
    if d.status == "INFO_NEEDED":
        state = "INFO_NEEDED"
    elif d.status == "DEEMED" and not unmet and not unchecked:
        state = "NO_FILING"
    elif d.status == "UNRESOLVED":
        state = "ESCALATE"
    elif missing or unmet:
        state = "ACTION_NEEDED"
    elif d.status == "CONFIRM_FIRST":
        state = "CONFIRM_FIRST"
    elif unchecked:
        state = "CHECKS_PENDING"
    else:
        state = "READY_TO_FILE"
    return {"state": state, "missing": missing, "unmet": unmet, "unchecked": unchecked}
