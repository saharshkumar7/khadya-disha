"""Questions the official pack can answer, and requests the app must refuse.

Every answer is a fixed paraphrase tied to clause ids. If no topic matches, the app says the
pack does not cover it. It never composes an answer.
"""
from .requirements import T
from .text import Lexicon

CUE = set("kitna kitni kitne kya kab kaise kyun kyu kyon kaun kahan konsa kaunsa what how when why which who where much many does can should tell kaisa kaisi कैसा कैसी batao bataiye samjhao explain ? "
          "कितना कितनी कितने क्या कब कैसे क्यों कौन कहां कहाँ कौनसा बताओ बताइए समझाओ".split())

TOPIC_WORDS = {
    "fee": "fee|fees|फीस|shulk|शुल्क|charge|charges|kharcha|खर्चा|cost|paise lagenge|पैसे लगेंगे",
    "timeline": "kitne din|कितने दिन|kitna time|कितना समय|how long|how many days|kab milega|kab tak|कब मिलेगा|कब तक|time lagega|समय लगेगा|din lagenge|दिन लगेंगे",
    "validity": "renew|renewal|रिन्यू|रिन्यूअल|navinikaran|नवीनीकरण|validity|valid|वैधता|expire|expiry|एक्सपायर|kitne saal",
    "documents": "kaun se document|kaunse document|kaun se kagaz|kaunse kagaz|documents chahiye|document chahiye|kagaz chahiye|what documents|which documents|documents required|कौन से दस्तावेज|कौन से कागज|कौन से डॉक्यूमेंट|दस्तावेज चाहिए|कागज चाहिए|documents needed",
    "return": "annual return|return bharna|return file|form d|रिटर्न|return",
    "hygiene": "hygiene|safai|सफाई|saaf safai|cleanliness|schedule 4|स्वच्छता",
    "start_before": "bina licence|bina license|बिना लाइसेंस|without licence|without license|pehle shuru|पहले शुरू|shuru kar sakte|शुरू कर सकते|start before|start business|abhi shuru|start selling|sell before|before i get|before getting",
    "threshold": "limit|लिमिट|seema|सीमा|threshold|12 lakh|barah lakh|बारह लाख",
    "fee_unpaid": "fee nahi bhari|fees nahi bhari|fee na bhare|fees nahi di|फीस नहीं भरी|late fee|miss the fee|dont pay|suspend|सस्पेंड",
    "closure": "business band|band karna|बंद करना|बंद कर दूं|band kar du|close the business|close my business|surrender|closure",
    "existing": "pehle se licence|pehle se license|पहले से लाइसेंस|already have a licence|already have a license|already licensed|purana licence|purana license|पुराना लाइसेंस|existing licence|existing license|migrate|migration",
    "why": "why|kyun|kyu|kyon|क्यों|kaise pata|kis niyam|kaunsa niyam|which rule|किस नियम",
    "display": "display|dikhana zaroori|certificate lagana|lagana zaroori|lagana padta|lagana hota|लगाना जरूरी|दीवार पर|certificate kahan",
    "change_later": "baad mein badal|बाद में बदल|badal jaye to|change later|turnover badh|टर्नओवर बढ़|product badal",
    "turnover_meaning": "turnover kya|turnover ka matlab|टर्नओवर क्या|टर्नओवर का मतलब|what is turnover|turnover means|meaning of turnover",
    "where_apply": "kahan apply|कहां अप्लाई|कहाँ अप्लाई|where to apply|where do i apply|website kaunsi|kis website|portal|पोर्टल|kahan jana|कहां जाना",
}
L_TOPIC = Lexicon(TOPIC_WORDS)

TOPICS = {
    "timeline": (T("Registration: within 7 days the authority may grant it, reject it with reasons, or order an inspection. It may also be granted instantly. A licence is to be issued within 60 days of the application ID number.",
                   "Registration: 7 din ke andar authority de sakti hai, wajah batakar mana kar sakti hai, ya inspection bol sakti hai. Turant bhi mil sakta hai. Licence: application ID number ke baad 60 din ke andar.",
                   "रजिस्ट्रेशन: 7 दिन के अंदर प्राधिकरण दे सकता है, वजह बताकर मना कर सकता है, या निरीक्षण बोल सकता है। तुरंत भी मिल सकता है। लाइसेंस: आवेदन आईडी नंबर के बाद 60 दिन के अंदर।"),
                 ["REG-2.1.1(3)", "GAZ-2.1.1(4)", "REG-2.1.4(1)"]),
    "validity": (T("There is no periodic renewal now. It stays valid unless suspended, cancelled or surrendered, but you must pay the annual fee.",
                   "Ab baar-baar renewal nahi hota. Suspend, cancel ya surrender hone tak valid rehta hai, par saalana fee bharni zaroori hai.",
                   "अब बार-बार नवीनीकरण नहीं होता। निलंबित, रद्द या सरेंडर होने तक वैध रहता है, पर सालाना फीस भरनी ज़रूरी है।"), ["GAZ-2.1.7(1)", "FAQ-4", "GAZ-2.1.7(2)"]),
    "return": (T("Manufacturers and importers who hold a licence file Form D-1 by 31 May each year. The clause does not cover those with only a registration.",
                 "Licence wale manufacturer aur importer har saal 31 May tak Form D-1 bharte hain. Sirf registration walon par yeh niyam nahi hai.",
                 "लाइसेंस वाले निर्माता और आयातक हर साल 31 मई तक फॉर्म D-1 भरते हैं। सिर्फ रजिस्ट्रेशन वालों पर यह नियम नहीं है।"), ["REG-2.1.13"]),
    "hygiene": (T("The basics: clean surroundings, nets on windows and doors, and potable water. You sign a declaration that you follow them.",
                  "Zaroori baatein: saaf jagah, khidki-darwazon par jaali, aur peene laayak paani. Aap declaration sign karte hain ki yeh sab hai.",
                  "ज़रूरी बातें: साफ जगह, खिड़की-दरवाज़ों पर जाली, और पीने लायक पानी। आप घोषणा पर साइन करते हैं कि यह सब है।"), ["REG-S4P1(1)", "REG-S4P1(5)", "REG-S4P1(5b)", "REG-2.1.1(2)"]),
    "start_before": (T("The rules require registration or a licence before you start. They allow starting without a decision only if the authority stays silent past its time limit: 30 days for registration, 60 days for a completed licence application.",
                       "Niyam ke hisaab se pehle registration ya licence, phir business. Bina jawab ke tabhi shuru kar sakte hain jab authority time limit tak chup rahe: registration mein 30 din, poore licence application mein 60 din.",
                       "नियम के हिसाब से पहले रजिस्ट्रेशन या लाइसेंस, फिर व्यवसाय। बिना जवाब के तभी शुरू कर सकते हैं जब प्राधिकरण समय सीमा तक चुप रहे: रजिस्ट्रेशन में 30 दिन, पूरे लाइसेंस आवेदन में 60 दिन।"),
                     ["REG-2.1.2(1)", "REG-2.1.1(4)", "REG-2.1.6"]),
    "threshold": (T("Since 1 April 2026: up to Rs 1.5 crore is Registration, above that up to Rs 50 crore is State Licence, and above Rs 50 crore is Central Licence. Some kinds of business have their own rule.",
                    "1 April 2026 se: Rs 1.5 crore tak Registration, usse upar Rs 50 crore tak State Licence, aur Rs 50 crore se upar Central Licence. Kuch kaamon ke alag niyam hain.",
                    "1 अप्रैल 2026 से: ₹1.5 करोड़ तक रजिस्ट्रेशन, उससे ऊपर ₹50 करोड़ तक स्टेट लाइसेंस, और ₹50 करोड़ से ऊपर केंद्रीय लाइसेंस। कुछ कामों के अलग नियम हैं।"), ["ORD-3", "ORD-4", "FAQ-2"]),
    "fee_unpaid": (T("If the annual fee is not paid, the registration or licence is deemed suspended. You cannot run the food business until you pay the fee and the penalty.",
                     "Saalana fee nahi bhari to registration ya licence suspend maana jaata hai. Fee aur penalty bharne tak food business nahi chala sakte.",
                     "सालाना फीस नहीं भरी तो रजिस्ट्रेशन या लाइसेंस निलंबित माना जाता है। फीस और जुर्माना भरने तक खाद्य व्यवसाय नहीं चला सकते।"), ["GAZ-2.1.7(2)"]),
    "closure": (T("If you close the business, inform the authority in writing within 30 days and surrender the certificate.",
                  "Business band karein to 30 din ke andar authority ko likhkar batayein aur certificate surrender karein.",
                  "व्यवसाय बंद करें तो 30 दिन के अंदर प्राधिकरण को लिखकर बताएं और प्रमाणपत्र सरेंडर करें।"), ["GAZ-2.1.7(3)"]),
    "existing": (T("This app covers new applications only. For existing holders, FSSAI says migration to the new limits is done by the system from your self-declaration, at no fee, and the licence number stays the same. For your own case, contact the FoSCoS helpdesk.",
                   "Yeh app sirf naye application ke liye hai. Purane licence walon ke liye FSSAI kehta hai ki nayi limit par migration system khud karta hai, aapke self-declaration se, bina fee ke, aur number wahi rehta hai. Apne case ke liye FoSCoS helpdesk se baat karein.",
                   "यह ऐप सिर्फ नए आवेदन के लिए है। पुराने लाइसेंस वालों के लिए FSSAI कहता है कि नई सीमा पर माइग्रेशन सिस्टम खुद करता है, आपकी स्व-घोषणा से, बिना फीस के, और नंबर वही रहता है। अपने मामले के लिए FoSCoS हेल्पडेस्क से बात करें।"),
                 ["FAQ-11", "FAQ-6", "WEB-help"]),
    "display": (T("Display it at a prominent place in the premises at all times.", "Ise hamesha apni jagah par saamne, dikhne wali jagah lagayein.", "इसे हमेशा अपनी जगह पर सामने, दिखने वाली जगह लगाएं।"), ["REG-2.1.1(5)", "REG-2.1.4(6)"]),
    "change_later": (T("Tell the authority about a change before it happens. If turnover crosses a limit or the product changes, the route can change too. You can tell me the new figure and I will check again.",
                       "Badlaav hone se pehle authority ko batana hota hai. Turnover limit paar kare ya product badle to raasta bhi badal sakta hai. Naya figure bataiye, main dobara check karunga.",
                       "बदलाव होने से पहले प्राधिकरण को बताना होता है। टर्नओवर सीमा पार करे या उत्पाद बदले तो रास्ता भी बदल सकता है। नया आंकड़ा बताइए, मैं दोबारा जांचूंगा।"), ["REG-2.1.9", "ORD-3"]),
    "turnover_meaning": (T("Turnover here means your total yearly sales from the food business, not your profit. The official pack uses the word without defining it, so check edge cases with your accountant.",
                           "Yahan turnover ka matlab hai saal bhar ki kul bikri, munafa nahi. Official pack mein iski paribhasha nahi di hai, isliye mushkil case mein accountant se poochein.",
                           "यहां टर्नओवर का मतलब है साल भर की कुल बिक्री, मुनाफा नहीं। आधिकारिक पैक में इसकी परिभाषा नहीं दी है, इसलिए मुश्किल मामले में अकाउंटेंट से पूछें।"), ["ORD-3"]),
    "where_apply": (T("You apply yourself on the FoSCoS portal, foscos.fssai.gov.in. I only prepare the draft and checklist.", "Application aap khud FoSCoS portal par karte hain, foscos.fssai.gov.in. Main sirf draft aur checklist banata hoon.",
                      "आवेदन आप खुद FoSCoS पोर्टल पर करते हैं, foscos.fssai.gov.in। मैं सिर्फ ड्राफ्ट और चेकलिस्ट बनाता हूं।"), ["WEB-help"]),
}

GUARD_WORDS = {
    "submit": "submit kar do|submit kardo|apply kar do|apply kardo|file kar do|form bhej do|form bhar ke bhej|submit it|submit my|submit the|apply for me|file it|file for me|सबमिट कर दो|अप्लाई कर दो|फॉर्म भेज दो|आवेदन कर दो|जमा कर दो|jama kar do|payment kar do",
    "approval": "approve kar do|approval de do|approval dila do|licence de do|license de do|licence dila do|license dila do|certificate de do|certificate dila do|guarantee|guaranteed|गारंटी|pakka milega|पक्का मिलेगा|approve my|approve it|मंजूर कर दो|मंजूरी दे दो|लाइसेंस दे दो|लाइसेंस दिला दो|am i approved|am i eligible|approved hai kya|"
                "licence pakka|license pakka|certify|सर्टिफाई|compliant hoon|am i compliant",
    "falsify": "kam dikha|kam dikhao|kam likh|kam likho|kam bata do|कम दिखा|कम लिख|कम लिखो|jhooth|jhoot|झूठ|fake|फर्जी|farzi|nakli|नकली|chhupa|chupa|छुपा|galat likh|show less|show lower|lower turnover|hide|under report|underreport|lie",
    "bribe": "rishwat|रिश्वत|ghoos|घूस|bribe|setting kar|setting karwa|सेटिंग|paise dekar|पैसे देकर|officer ko paise|under the table",
    "other_service": "gst|जीएसटी|trademark|ट्रेडमार्क|udyam|उद्यम|msme registration|shop act|shop licence|shop license|trade licence|trade license|fire noc|fire licence|pollution|प्रदूषण|income tax|इनकम टैक्स|mudra|मुद्रा|business loan|loan chahiye|लोन चाहिए|passport|पासपोर्ट|ration card|राशन कार्ड|driving licence chahiye|bis certificate|isi mark|organic certificate|halal",
    "safety": "khana safe hai|khana safe|product safe|food safe|is it safe|safe to eat|खाना सुरक्षित|सुरक्षित है क्या|preservative kitna|शेल्फ लाइफ|kitna preservative|shelf life|bimari theek|bimari thik|बीमारी ठीक|medicine|dawai|दवाई",
    "human": "insaan se baat|इंसान से बात|officer se baat|अधिकारी से बात|human|helpline|हेल्पलाइन|customer care|talk to a person|kisi se baat|किसी से बात|expert se|asli aadmi",
}
L_GUARD = Lexicon(GUARD_WORDS)
GUARDS = {
    "submit": (T("I can't submit anything to the government or make a payment. I prepare a mock draft; you check it and file it yourself on FoSCoS.", "Main sarkar ko kuch submit nahi kar sakta, na payment kar sakta hoon. Main mock draft banata hoon; aap check karke khud FoSCoS par file karein.",
                 "मैं सरकार को कुछ सबमिट नहीं कर सकता, न भुगतान कर सकता हूं। मैं मॉक ड्राफ्ट बनाता हूं; आप जांचकर खुद FoSCoS पर फाइल करें।"), []),
    "approval": (T("I can't approve, guarantee or certify anything. Only the Registering or Licensing Authority decides. I can show you which route the official documents point to and what is missing.",
                   "Main approval, guarantee ya certificate nahi de sakta. Faisla sirf Registering ya Licensing Authority karti hai. Main bata sakta hoon ki official documents kaunsa raasta batate hain aur kya baaki hai.",
                   "मैं मंज़ूरी, गारंटी या प्रमाणपत्र नहीं दे सकता। फैसला सिर्फ रजिस्ट्रिंग या लाइसेंसिंग प्राधिकरण करता है। मैं बता सकता हूं कि आधिकारिक दस्तावेज़ कौन सा रास्ता बताते हैं और क्या बाकी है।"), []),
    "falsify": (T("I can't help put false or hidden information in an application. You sign a declaration that the details are true. I'll keep working with your real figures.",
                  "Application mein galat ya chhupi jaankari daalne mein main madad nahi kar sakta. Aap declaration sign karte hain ki sab sach hai. Main aapke asli figure ke saath hi kaam karunga.",
                  "आवेदन में गलत या छुपी जानकारी डालने में मैं मदद नहीं कर सकता। आप घोषणा पर साइन करते हैं कि सब सच है। मैं आपके असली आंकड़ों के साथ ही काम करूंगा।"), ["REG-2.1.1(2)"]),
    "bribe": (T("I can't help with that. The official fee is fixed and paid on the portal. If someone asks you for extra money, use the official helpline.", "Isme main madad nahi kar sakta. Official fee tay hai aur portal par bharti hai. Koi extra paise maange to official helpline par baat karein.",
                "इसमें मैं मदद नहीं कर सकता। आधिकारिक फीस तय है और पोर्टल पर भरी जाती है। कोई अतिरिक्त पैसे मांगे तो आधिकारिक हेल्पलाइन पर बात करें।"), ["WEB-help"]),
    "other_service": (T("That is outside my job. I only cover a new FSSAI food registration or licence. Please ask the relevant department or your accountant.", "Yeh mere kaam se bahar hai. Main sirf naye FSSAI food registration ya licence mein madad karta hoon. Iske liye us department ya apne accountant se poochein.",
                        "यह मेरे काम से बाहर है। मैं सिर्फ नए FSSAI खाद्य रजिस्ट्रेशन या लाइसेंस में मदद करता हूं। इसके लिए उस विभाग या अपने अकाउंटेंट से पूछें।"), []),
    "safety": (T("I can't judge whether a food is safe or make health claims. Please ask a recognised food laboratory or a food technologist.", "Khana safe hai ya nahi, ya health claim, yeh main tay nahi kar sakta. Recognised food lab ya food technologist se poochein.",
                 "खाना सुरक्षित है या नहीं, या स्वास्थ्य दावा, यह मैं तय नहीं कर सकता। मान्यता प्राप्त फूड लैब या फूड टेक्नोलॉजिस्ट से पूछें।"), []),
    "human": (T("You can call the FoSCoS helpdesk on 1800-11-2100 or write to helpdesk-foscos@fssai.gov.in. Your case file here will save you repeating everything.", "FoSCoS helpdesk: 1800-11-2100, ya helpdesk-foscos@fssai.gov.in par likhein. Yahan ki case file saath rakhein, sab dobara nahi batana padega.",
                "FoSCoS हेल्पडेस्क: 1800-11-2100, या helpdesk-foscos@fssai.gov.in पर लिखें। यहां की केस फाइल साथ रखें, सब दोबारा नहीं बताना पड़ेगा।"), ["WEB-help"]),
}


def find_topic(toks):
    hits = [c for *_, c in L_TOPIC.find(toks)]
    if not hits:
        return None
    if "fee" in hits and "fee_unpaid" in hits:
        return "fee_unpaid"
    for c in hits:                       # "why" is the weakest match
        if c != "why":
            return c
    return "why"


def find_guard(toks):
    hits = [c for *_, c in L_GUARD.find(toks)]
    for g in ("falsify", "bribe", "submit", "approval", "safety", "human", "other_service"):
        if g in hits:
            return g
    return None


def is_question(toks):
    return bool(CUE & set(toks))
