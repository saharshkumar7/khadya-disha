"""Everything the assistant says, in English, Hinglish and Hindi. Hinglish is spoken from the Hindi text."""
from .requirements import T

LEVEL = {
    "REGISTRATION": T("Registration (Registering Authority)", "Registration (Registering Authority)", "रजिस्ट्रेशन (रजिस्ट्रिंग प्राधिकरण)"),
    "CENTRAL_REGISTRATION": T("Central Registration", "Central Registration", "केंद्रीय रजिस्ट्रेशन"),
    "STATE_LICENCE": T("State Licence", "State Licence", "स्टेट लाइसेंस"),
    "CENTRAL_LICENCE": T("Central Licence", "Central Licence", "केंद्रीय लाइसेंस"),
    "DEEMED": T("Deemed registered", "Deemed registered", "डीम्ड रजिस्टर्ड"),
}

M = {
    "greet": T("Namaste. I help you prepare for a new FSSAI food registration or licence. Tell me in your own words: what food do you make or sell?",
               "Namaste. Main naye FSSAI food registration ya licence ki taiyari mein madad karta hoon. Apne shabdon mein bataiye: aap kaunsa khana banate ya bechte hain?",
               "नमस्ते। मैं नए FSSAI खाद्य रजिस्ट्रेशन या लाइसेंस की तैयारी में मदद करता हूं। अपने शब्दों में बताइए: आप कौन सा खाना बनाते या बेचते हैं?"),
    "notice": T("I'm a guide, not the authority. I don't submit or approve anything.", "Main guide hoon, authority nahi. Main kuch submit ya approve nahi karta.", "मैं गाइड हूं, प्राधिकरण नहीं। मैं कुछ सबमिट या मंज़ूर नहीं करता।"),
    "ask_activity": T("What do you do with the food: make it, repack it, sell it from a shop, or serve it?", "Aap is khane ka kya karte hain: khud banate hain, repack karte hain, dukaan se bechte hain, ya pakaakar khilate hain?", "आप इस खाने का क्या करते हैं: खुद बनाते हैं, रीपैक करते हैं, दुकान से बेचते हैं, या पकाकर खिलाते हैं?"),
    "ask_product": T("Which food do you make?", "Aap kaunsi cheez banate hain?", "आप कौन सी चीज़ बनाते हैं?"),
    "ask_hotel_type": T("Does your hotel have rooms to stay in? Or is it only for food?", "Aapke hotel mein rehne ke kamre bhi hain? Ya sirf khana milta hai?", "आपके होटल में रहने के कमरे भी हैं? या सिर्फ खाना मिलता है?"),
    "ask_health_claim": T("Will the packet make a health claim, like immunity or sugar control?", "Kya packet par health ka daava hoga, jaise immunity ya sugar control?", "क्या पैकेट पर सेहत का दावा होगा, जैसे इम्यूनिटी या शुगर कंट्रोल?"),
    "ask_turnover": T("What is your total sales in a year? If you're new, tell me what you expect. Sales, not profit.", "Saal bhar ki kul bikri kitni hai? Naya kaam hai to andaaza bataiye. Bikri, munafa nahi.", "साल भर की कुल बिक्री कितनी है? नया काम है तो अंदाज़ा बताइए। बिक्री, मुनाफा नहीं।"),
    "ask_turnover_exact": T("Your figure falls on both sides of an official limit ({limits}). Can you give a closer figure? If not, say you don't know.", "Aapka figure official limit ({limits}) ke dono taraf aata hai. Thoda pakka figure bata sakte hain? Nahi to 'pata nahi' boliye.", "आपका आंकड़ा आधिकारिक सीमा ({limits}) के दोनों तरफ आता है। थोड़ा पक्का आंकड़ा बता सकते हैं? नहीं तो 'पता नहीं' बोलिए।"),
    "confirm_turnover": T("I heard yearly sales of {amt}. Is that right?", "Maine suna: saal ki bikri {amt}. Sahi hai?", "मैंने सुना: साल की बिक्री {amt}। सही है?"),
    "confirm_turnover_month": T("You said {said} per {period}. That makes {amt} a year. Is that right?", "Aapne {period} ka {said} bataya. Yaani saal ka {amt}. Sahi hai?", "आपने {period} का {said} बताया। यानी साल का {amt}। सही है?"),
    "profit_not_sales": T("That sounds like profit. The limit is checked on total sales. What is your total sales in a year?", "Yeh munafa lag raha hai. Limit kul bikri par dekhi jaati hai. Saal ki kul bikri kitni hai?", "यह मुनाफा लग रहा है। सीमा कुल बिक्री पर देखी जाती है। साल की कुल बिक्री कितनी है?"),
    "garbled_amount": T("I didn't hear the whole figure clearly. Please say the full yearly sales again, for example 'one crore fifty one lakh'.", "Poora figure saaf nahi suna. Saal ki bikri dobara poori boliye, jaise 'ek crore ikyavan lakh'.", "पूरा आंकड़ा साफ नहीं सुना। साल की बिक्री दोबारा पूरी बोलिए, जैसे 'एक करोड़ इक्यावन लाख'।"),
    "unheard": T("I didn't recognise “{word}”. If that is also a product, please say it again.", "“{word}” samajh nahi aaya. Agar yeh bhi product hai to dobara boliye.", "“{word}” समझ नहीं आया। अगर यह भी उत्पाद है तो दोबारा बोलिए।"),
    "need_unit": T("Is that in thousand, lakh or crore?", "Yeh hazaar, lakh ya crore mein hai?", "यह हज़ार, लाख या करोड़ में है?"),
    "ask_special": T("Do any of these apply: units in more than one state, a site at a railway station, airport or central government office, import or export, or online selling? If not, say none.", "Kya inme se kuch aap par laagu hai: ek se zyada rajya mein unit, railway station, airport ya kendra sarkar ke daftar mein jagah, import-export, ya online bikri? Nahi to boliye 'kuch nahi'.", "क्या इनमें से कुछ आप पर लागू है: एक से ज़्यादा राज्य में यूनिट, रेलवे स्टेशन, एयरपोर्ट या केंद्र सरकार के दफ्तर में जगह, इम्पोर्ट-एक्सपोर्ट, या ऑनलाइन बिक्री? नहीं तो बोलिए 'कुछ नहीं'।"),
    "which_special": T("Which one applies?", "Inme se kaunsa laagu hai?", "इनमें से कौन सा लागू है?"),
    "ask_export_type": T("Are the export goods made only to the foreign country's standard, and not the Indian one?", "Export ka maal sirf videshi standard par banta hai, Indian standard par nahi?", "निर्यात का माल सिर्फ विदेशी मानक पर बनता है, भारतीय मानक पर नहीं?"),
    "ask_street_vendor": T("Are you already registered under the Street Vendors Act, with a vending certificate?", "Kya aapka Street Vendors Act mein registration hai, yaani vending certificate?", "क्या आपका स्ट्रीट वेंडर्स एक्ट में रजिस्ट्रेशन है, यानी वेंडिंग सर्टिफिकेट?"),
    "ask_constitution": T("Is the business run by you alone, a partnership, or a company?", "Business akele aapka hai, partnership hai, ya company?", "व्यवसाय अकेले आपका है, पार्टनरशिप है, या कंपनी?"),
    "ask_address_same": T("Is the business at the same address as on your photo ID?", "Business ki jagah ka pata wahi hai jo aapki photo ID par hai?", "व्यवसाय की जगह का पता वही है जो आपकी फोटो आईडी पर है?"),
    "ask_water_ingredient": T("Is water an ingredient in the food you make?", "Kya aapke khane mein paani ingredient ke roop mein padta hai?", "क्या आपके खाने में पानी सामग्री के रूप में पड़ता है?"),
    "ask_groundwater": T("Does your water come from a borewell or other ground water?", "Paani borewell ya zameen se nikalta hai?", "पानी बोरवेल या ज़मीन से निकलता है?"),
    "ask_residential": T("You work from home. Does the food-making area open directly into the living area?", "Aap ghar se kaam karte hain. Khana banane ki jagah seedhe rehne wale hisse mein khulti hai?", "आप घर से काम करते हैं। खाना बनाने की जगह सीधे रहने वाले हिस्से में खुलती है?"),
    "ask_docs": T("Which of these do you have ready: {docs}?", "Inme se kya-kya taiyaar hai: {docs}?", "इनमें से क्या-क्या तैयार है: {docs}?"),
    "ask_water": T("Is the water you use for food of drinking quality?", "Khane mein jo paani use hota hai, woh peene laayak hai?", "खाने में जो पानी इस्तेमाल होता है, वह पीने लायक है?"),
    "ask_premises": T("Is the place clean, with nets or screens on windows and doors?", "Jagah saaf hai, aur khidki-darwazon par jaali lagi hai?", "जगह साफ है, और खिड़की-दरवाज़ों पर जाली लगी है?"),
    "ask_business_name": T("For the draft, what is the business name? You can say skip.", "Draft ke liye: business ka naam kya hai? Chahein to 'skip' boliye.", "ड्राफ्ट के लिए: व्यवसाय का नाम क्या है? चाहें तो 'स्किप' बोलिए।"),
    "ask_applicant_name": T("And the applicant's name?", "Aur applicant ka naam?", "और आवेदक का नाम?"),
    "ask_address": T("What is the address of the business, with the state?", "Business ka pata kya hai, rajya ke saath?", "व्यवसाय का पता क्या है, राज्य के साथ?"),
    "understood": T("Got it: {what}.", "Samjha: {what}.", "समझा: {what}।"),
    "path": T("The official table points to: {level}. Annual fee Rs {fee}.", "Official table ke hisaab se raasta hai: {level}. Saalana fee Rs {fee}.", "आधिकारिक तालिका के हिसाब से रास्ता है: {level}। सालाना फीस ₹{fee}।"),
    "path_confirm": T("One point must be confirmed with the authority before you file.", "File karne se pehle ek baat authority se confirm karni hogi.", "फाइल करने से पहले एक बात प्राधिकरण से पुष्टि करनी होगी।"),
    "path_why": T("Why: {kob}, yearly sales {amt}.", "Wajah: {kob}, saal ki bikri {amt}.", "वजह: {kob}, साल की बिक्री {amt}।"),
    "path_why_any": T("Why: {kob}. Turnover does not change this route.", "Wajah: {kob}. Isme turnover se raasta nahi badalta.", "वजह: {kob}। इसमें टर्नओवर से रास्ता नहीं बदलता।"),
    "deemed": T("As a registered street vendor you are deemed registered for food safety. No separate registration is needed, but the hygiene rules still apply.", "Registered street vendor hone ke kaaran aap food safety mein deemed registered hain. Alag registration nahi chahiye, par hygiene ke niyam laagu hain.", "रजिस्टर्ड स्ट्रीट वेंडर होने के कारण आप खाद्य सुरक्षा में डीम्ड रजिस्टर्ड हैं। अलग रजिस्ट्रेशन नहीं चाहिए, पर स्वच्छता के नियम लागू हैं।"),
    "unresolved": T("I can't settle the route from the official documents: {why} This needs an official answer, so I'll prepare a clarification letter.", "Official documents se raasta tay nahi ho raha: {why} Iska jawab authority se chahiye, isliye main clarification letter banata hoon.", "आधिकारिक दस्तावेज़ों से रास्ता तय नहीं हो रहा: {why} इसका जवाब प्राधिकरण से चाहिए, इसलिए मैं स्पष्टीकरण पत्र बनाता हूं।"),
    "unresolved_band": T("The route isn't settled yet, because your sales figure could fall on either side of an official limit. Check your books or ask your accountant, then tell me the exact figure. I won't guess.", "Raasta abhi tay nahi, kyunki aapki bikri official limit ke kisi bhi taraf ho sakti hai. Hisaab dekhein ya accountant se poochein, phir pakka figure batayein. Main andaaza nahi lagaunga.", "रास्ता अभी तय नहीं, क्योंकि आपकी बिक्री आधिकारिक सीमा के किसी भी तरफ हो सकती है। हिसाब देखें या अकाउंटेंट से पूछें, फिर पक्का आंकड़ा बताएं। मैं अंदाज़ा नहीं लगाऊंगा।"),
    "done_band": T("Your case file is saved with each possible route. Don't file until your yearly sales figure is confirmed.", "Case file mein har sambhav raasta likha hai. Saal ki bikri pakki hone tak file na karein.", "केस फाइल में हर संभव रास्ता लिखा है। साल की बिक्री पक्की होने तक फाइल न करें।"),
    "sells_elsewhere": T("Selling to customers there is noted. Do you also have a unit, godown or office in another state? If not, say none.", "Wahan bechna theek hai, likh liya. Kya doosre rajya mein aapki unit, godown ya office bhi hai? Nahi to 'kuch nahi' boliye.", "वहां बेचना ठीक है, लिख लिया। क्या दूसरे राज्य में आपकी यूनिट, गोदाम या ऑफिस भी है? नहीं तो 'कुछ नहीं' बोलिए।"),
    "ask_premises_open": T("Is the place away from rubbish, open drains and stray animals, and is the food kept covered?", "Jagah kachre, khuli naali aur jaanwaron se door hai, aur khana dhaka rehta hai?", "जगह कचरे, खुली नाली और जानवरों से दूर है, और खाना ढका रहता है?"),
    "unmet_premises_open": T("This requirement is not met yet. Move away from drains and rubbish, and keep food covered.", "Yeh shart abhi poori nahi hai. Naali aur kachre se door rahein, aur khana dhak kar rakhein.", "यह शर्त अभी पूरी नहीं है। नाली और कचरे से दूर रहें, और खाना ढककर रखें।"),
    "changed": T("This changes the route: {old} is now {new}.", "Isse raasta badal gaya: pehle {old}, ab {new}.", "इससे रास्ता बदल गया: पहले {old}, अब {new}।"),
    "same": T("The route stays the same: {level}.", "Raasta wahi hai: {level}.", "रास्ता वही है: {level}।"),
    "reopened": T("This reopens the route. I need to check again.", "Isse raasta dobara dekhna padega.", "इससे रास्ता दोबारा देखना पड़ेगा।"),
    "whatif": T("If that happened: {res}. I have not changed your real details.", "Agar aisa ho to: {res}. Aapki asli jaankari maine nahi badli.", "अगर ऐसा हो तो: {res}। आपकी असली जानकारी मैंने नहीं बदली।"),
    "whatif_open": T("it can't be settled without more facts", "aur jaankari ke bina tay nahi hoga", "और जानकारी के बिना तय नहीं होगा"),
    "not_in_pack": T("The official documents I have don't answer that, so I won't guess. The FoSCoS helpdesk is 1800-11-2100.", "Mere paas ke official documents mein iska jawab nahi hai, isliye andaaza nahi lagaunga. FoSCoS helpdesk: 1800-11-2100.", "मेरे पास के आधिकारिक दस्तावेज़ों में इसका जवाब नहीं है, इसलिए अंदाज़ा नहीं लगाऊंगा। FoSCoS हेल्पडेस्क: 1800-11-2100।"),
    "fee_answer": T("For your route the annual fee is Rs {fee}. You can pay for several years at once.", "Aapke raaste mein saalana fee Rs {fee} hai. Kai saal ki ek saath bhi bhar sakte hain.", "आपके रास्ते में सालाना फीस ₹{fee} है। कई साल की एक साथ भी भर सकते हैं।"),
    "fee_general": T("Most businesses pay Rs 100 a year for Registration, Rs 5,000 for a State Licence and Rs 7,500 for a Central Licence. I'll tell you yours once the route is clear.", "Zyadatar mein Registration Rs 100, State Licence Rs 5,000 aur Central Licence Rs 7,500 saalana hai. Aapka raasta tay hote hi aapki fee bataunga.", "ज़्यादातर में रजिस्ट्रेशन ₹100, स्टेट लाइसेंस ₹5,000 और केंद्रीय लाइसेंस ₹7,500 सालाना है। आपका रास्ता तय होते ही आपकी फीस बताऊंगा।"),
    "docs_answer": T("For your route: {docs}.", "Aapke raaste ke liye: {docs}.", "आपके रास्ते के लिए: {docs}।"),
    "docs_general": T("It depends on the route. Let's settle that first; the checklist will then appear.", "Yeh raaste par depend karta hai. Pehle raasta tay karte hain, phir list aa jaayegi.", "यह रास्ते पर निर्भर करता है। पहले रास्ता तय करते हैं, फिर सूची आ जाएगी।"),
    "why_none": T("The route isn't settled yet. I still need a few facts.", "Raasta abhi tay nahi hua. Kuch jaankari baaki hai.", "रास्ता अभी तय नहीं हुआ। कुछ जानकारी बाकी है।"),
    "confirm_heard": T("The sound wasn't clear. Did you say: {text}?", "Awaaz saaf nahi thi. Kya aapne kaha: {text}?", "आवाज़ साफ नहीं थी। क्या आपने कहा: {text}?"),
    "say_again": T("Sorry, please say that again.", "Maaf kijiye, dobara boliye.", "माफ कीजिए, दोबारा बोलिए।"),
    "not_understood": T("I didn't catch that.", "Main yeh samajh nahi paaya.", "मैं यह समझ नहीं पाया।"),
    "try_tap": T("You can also tap an answer below or type it.", "Aap neeche jawab par tap bhi kar sakte hain, ya type karein.", "आप नीचे जवाब पर टैप भी कर सकते हैं, या टाइप करें।"),
    "docs_noted": T("Noted. Missing: {missing}.", "Likh liya. Yeh baaki hai: {missing}.", "लिख लिया। यह बाकी है: {missing}।"),
    "confirm_docs": T("So every document on the list is ready, with nothing missing. Is that right?", "Yaani list ke saare documents taiyaar hain, kuch baaki nahi. Sahi hai?", "यानी सूची के सारे दस्तावेज़ तैयार हैं, कुछ बाकी नहीं। सही है?"),
    "docs_all": T("Good, all the documents are ready.", "Badhiya, saare documents taiyaar hain.", "बढ़िया, सारे दस्तावेज़ तैयार हैं।"),
    "docs_unsure": T("I'll mark the ones you didn't mention as not checked.", "Jo aapne nahi bataye, unhe 'check baaki' likh raha hoon.", "जो आपने नहीं बताए, उन्हें 'जांच बाकी' लिख रहा हूं।"),
    "unmet_water": T("This requirement is not met. Fix the water first, and get it tested at a recognised lab if needed. Don't sign the declaration before that.", "Yeh shart abhi poori nahi hai. Pehle paani theek karein, zaroorat ho to recognised lab se jaanch karayein. Usse pehle declaration sign na karein.", "यह शर्त अभी पूरी नहीं है। पहले पानी ठीक करें, ज़रूरत हो तो मान्यता प्राप्त लैब से जांच कराएं। उससे पहले घोषणा पर साइन न करें।"),
    "unmet_premises": T("This requirement is not met. Clean the place and fit nets or screens before you sign the declaration.", "Yeh shart abhi poori nahi hai. Declaration sign karne se pehle safai karein aur jaali lagwayein.", "यह शर्त अभी पूरी नहीं है। घोषणा पर साइन करने से पहले सफाई करें और जाली लगवाएं।"),
    "unmet_residential": T("On the licence route the food-making area must not open directly into a living area. As it stands, this is not met. You'd need a separate entrance or another place.", "Licence wale raaste par banane ki jagah seedhe rehne wale hisse mein nahi khulni chahiye. Abhi yeh shart poori nahi hai. Alag entrance ya doosri jagah chahiye hogi.", "लाइसेंस वाले रास्ते पर बनाने की जगह सीधे रहने वाले हिस्से में नहीं खुलनी चाहिए। अभी यह शर्त पूरी नहीं है। अलग प्रवेश या दूसरी जगह चाहिए होगी।"),
    "conflict_turnover": T("The document says {doc}, but you told me {said}. Which one is right: the document, or what you said?", "Document mein {doc} likha hai, par aapne {said} bataya tha. Kaunsa sahi hai: document wala, ya jo aapne bataya?", "दस्तावेज़ में {doc} लिखा है, पर आपने {said} बताया था। कौन सा सही है: दस्तावेज़ वाला, या जो आपने बताया?"),
    "doc_turnover": T("The document shows yearly sales of {doc}. Shall I use this?", "Document mein saal ki bikri {doc} hai. Yahi likhun?", "दस्तावेज़ में साल की बिक्री {doc} है। यही लिखूं?"),
    "doc_ok": T("Read: {name}. Added to your checklist.", "Padh liya: {name}. Checklist mein jod diya.", "पढ़ लिया: {name}। चेकलिस्ट में जोड़ दिया।"),
    "doc_unreadable": T("I can't read this file. Please send a clear, flat, well-lit photo or a PDF.", "Yeh file padhi nahi ja rahi. Saaf, seedhi, roshni wali photo ya PDF bhejein.", "यह फाइल पढ़ी नहीं जा रही। साफ, सीधी, रोशनी वाली फोटो या PDF भेजें।"),
    "doc_web": T("This web version can't read your own documents, only the samples. Please mark it in the checklist. The installed version can read photos and PDFs.", "Yeh web version aapke apne documents nahi padh sakta, sirf sample. Checklist mein khud mark karein. Installed version photo aur PDF padhta hai.", "यह वेब वर्ज़न आपके अपने दस्तावेज़ नहीं पढ़ सकता, सिर्फ नमूने। चेकलिस्ट में खुद मार्क करें। इंस्टॉल वाला वर्ज़न फोटो और PDF पढ़ता है।"),
    "doc_no_figure": T("I read the turnover statement but couldn't read the amount. Please tell me the yearly sales yourself.", "Turnover statement padh liya, par rakam saaf nahi padhi gayi. Saal ki bikri khud bata dijiye.", "टर्नओवर स्टेटमेंट पढ़ लिया, पर रकम साफ नहीं पढ़ी गई। साल की बिक्री खुद बता दीजिए।"),
    "doc_unknown": T("I can read this but can't tell which document it is. Please mark it in the checklist yourself.", "Padh liya, par kaunsa document hai yeh samajh nahi aaya. Checklist mein khud mark kar dein.", "पढ़ लिया, पर कौन सा दस्तावेज़ है यह समझ नहीं आया। चेकलिस्ट में खुद मार्क कर दें।"),
    "doc_not_needed": T("Read: {name}. Your current route doesn't ask for this one.", "Padh liya: {name}. Aapke raaste mein iski zaroorat nahi hai.", "पढ़ लिया: {name}। आपके रास्ते में इसकी ज़रूरत नहीं है।"),
    "doc_expired": T("This document shows an expiry date of {date}, which has passed. Please use a valid one.", "Is document ki expiry {date} nikal chuki hai. Valid document lagayein.", "इस दस्तावेज़ की समाप्ति {date} निकल चुकी है। वैध दस्तावेज़ लगाएं।"),
    "doc_name_mismatch": T("The name on this document ({doc}) differs from the applicant name ({said}). Please check.", "Is document par naam ({doc}) applicant ke naam ({said}) se alag hai. Check karein.", "इस दस्तावेज़ पर नाम ({doc}) आवेदक के नाम ({said}) से अलग है। जांच लें।"),
    "done_ready": T("Your case file is ready. Nothing is missing from what you told me. Check the draft, then file it yourself on FoSCoS. The authority decides.", "Aapki case file taiyaar hai. Aapke bataye hisaab se kuch baaki nahi. Draft check karein, phir khud FoSCoS par file karein. Faisla authority ka hai.", "आपकी केस फाइल तैयार है। आपके बताए हिसाब से कुछ बाकी नहीं। ड्राफ्ट जांचें, फिर खुद FoSCoS पर फाइल करें। फैसला प्राधिकरण का है।"),
    "done_action": T("Your case file is ready, but don't file yet. First fix: {todo}.", "Case file taiyaar hai, par abhi file na karein. Pehle yeh karein: {todo}.", "केस फाइल तैयार है, पर अभी फाइल न करें। पहले यह करें: {todo}।"),
    "done_pending": T("Your case file is ready. Some items are still unchecked: {todo}.", "Case file taiyaar hai. Yeh check karna baaki hai: {todo}.", "केस फाइल तैयार है। यह जांचना बाकी है: {todo}।"),
    "done_confirm": T("Your case file is ready. Before filing, send the clarification letter in the pack to the authority.", "Case file taiyaar hai. File karne se pehle pack mein diya clarification letter authority ko bhejein.", "केस फाइल तैयार है। फाइल करने से पहले पैक में दिया स्पष्टीकरण पत्र प्राधिकरण को भेजें।"),
    "done_escalate": T("I've prepared a clarification letter with your facts and the exact question. Send it to the authority, or call 1800-11-2100. Don't file until you have their answer.", "Maine clarification letter bana diya hai, aapki jaankari aur saaf sawaal ke saath. Authority ko bhejein, ya 1800-11-2100 par call karein. Jawab aane tak file na karein.", "मैंने स्पष्टीकरण पत्र बना दिया है, आपकी जानकारी और साफ सवाल के साथ। प्राधिकरण को भेजें, या 1800-11-2100 पर कॉल करें। जवाब आने तक फाइल न करें।"),
    "done_deemed_fix": T("Your case file is ready. No filing is needed, but first fix: {todo}.", "Case file taiyaar hai. Kuch file nahi karna, par pehle yeh theek karein: {todo}.", "केस फाइल तैयार है। कुछ फाइल नहीं करना, पर पहले यह ठीक करें: {todo}।"),
    "done_deemed": T("Your case file is ready. Keep your vending certificate valid and follow the hygiene rules.", "Case file taiyaar hai. Vending certificate valid rakhein aur hygiene ke niyam maanein.", "केस फाइल तैयार है। वेंडिंग सर्टिफिकेट वैध रखें और स्वच्छता के नियम मानें।"),
    "anything_else": T("You can still change a detail or ask a question.", "Aap ab bhi kuch badal sakte hain ya sawaal pooch sakte hain.", "आप अब भी कुछ बदल सकते हैं या सवाल पूछ सकते हैं।"),
    "cleared": T("Removed. Let's do that again.", "Hata diya. Ise dobara karte hain.", "हटा दिया। इसे दोबारा करते हैं।"),
}

LABELS = {
    "manufacture": T("you make food", "aap khana banate hain", "आप खाना बनाते हैं"), "repack": T("you repack food", "aap repack karte hain", "आप रीपैक करते हैं"),
    "relabel": T("made by others, sold under your label", "doosre se banwakar apna label", "दूसरे से बनवाकर अपना लेबल"), "retail": T("shop/retail", "dukaan", "दुकान"), "wholesale": T("wholesale", "thok vyapar", "थोक व्यापार"),
    "distribute": T("distribution", "distribution", "डिस्ट्रीब्यूशन"), "storage": T("storage", "godown/storage", "गोदाम/स्टोरेज"), "transport": T("food transport", "food transport", "खाद्य परिवहन"), "restaurant": T("restaurant/cloud kitchen", "restaurant/cloud kitchen", "रेस्टोरेंट/क्लाउड किचन"),
    "caterer": T("catering", "catering", "कैटरिंग"), "canteen": T("canteen", "canteen", "कैंटीन"), "food_vending": T("dhaba, stall or tiffin service", "dhaba, stall ya tiffin service", "ढाबा, स्टॉल या टिफिन सर्विस"), "hawker": T("street vending", "thela/rehri", "ठेला/रेहड़ी"),
    "petty": T("tea or snack stall", "chai ya snacks ki dukaan", "चाय या स्नैक्स की दुकान"), "hotel": T("hotel with rooms", "kamron wala hotel", "कमरों वाला होटल"), "hotel_ambiguous": T("hotel", "hotel", "होटल"), "import": T("food import", "khane ka import", "खाद्य आयात"), "merchant_export": T("trader-exporter", "trader exporter", "ट्रेडर निर्यातक"),
    "pickle": T("pickle/preserve", "achaar/murabba", "अचार/मुरब्बा"), "spices": T("spices", "masala", "मसाला"), "sauce": T("sauce/chutney", "sauce/chutney", "सॉस/चटनी"), "papad": T("papad", "papad", "पापड़"), "namkeen": T("namkeen/snacks", "namkeen/snacks", "नमकीन/स्नैक्स"),
    "sweets": T("sweets", "mithai", "मिठाई"), "bakery": T("bakery items", "bakery ka saamaan", "बेकरी का सामान"), "honey": T("honey/jaggery", "shahad/gud", "शहद/गुड़"), "beverage": T("juice/sharbat/tea", "juice/sharbat/chai patti", "जूस/शरबत/चाय पत्ती"), "noodles": T("noodles/sewai/poha", "noodles/sewai/poha", "नूडल्स/सेवई/पोहा"),
    "nuts": T("nuts/dry fruit products", "dry fruits/chikki", "ड्राई फ्रूट्स/चिक्की"), "chocolate": T("chocolate/toffee", "chocolate/toffee", "चॉकलेट/टॉफी"), "frozen": T("frozen/ready mixes", "frozen food/batter", "फ्रोज़न फूड/बैटर"), "baby_food": T("infant food", "baby food", "बेबी फूड"), "packaged_water": T("packaged water", "packaged paani", "पैकेज्ड पानी"),
    "packaged_food": T("packaged food", "packaged food", "पैकेज्ड फूड"), "flour": T("flour/grain milling", "atta/besan/chakki", "आटा/बेसन/चक्की"), "dairy": T("milk products", "doodh ke product", "दूध के उत्पाद"), "meat": T("meat products", "meat ke product", "मीट के उत्पाद"), "fish": T("fish products", "machhli ke product", "मछली के उत्पाद"),
    "oil": T("edible oil", "khane ka tel", "खाने का तेल"), "slaughter": T("slaughter house", "slaughter house", "स्लॉटर हाउस"), "supplement": T("supplement/nutraceutical", "supplement", "सप्लीमेंट"), "proprietary": T("proprietary food", "proprietary food", "प्रोप्राइटरी फूड"), "novel": T("non-specified food", "non-specified food", "नॉन-स्पेसिफाइड फूड"),
    "ayurveda_aahara": T("Ayurveda Aahara", "Ayurveda Aahara", "आयुर्वेद आहार"), "irradiated": T("irradiated food", "irradiated food", "इरेडिएटेड फूड"), "additive": T("food additive", "food additive", "फूड एडिटिव"), "health": T("health or herbal product", "health ya herbal product", "हेल्थ या हर्बल उत्पाद"),
    "home_based": T("from home", "ghar se", "घर से"), "online": T("you sell online", "online bikri", "ऑनलाइन बिक्री"), "multi_state": T("units in more than one state", "ek se zyada rajya mein unit", "एक से ज़्यादा राज्य में यूनिट"), "export": T("export", "export", "निर्यात"),
    "railway": T("at a railway station", "railway station par", "रेलवे स्टेशन पर"), "airport": T("at an airport/seaport", "airport/bandargah par", "एयरपोर्ट/बंदरगाह पर"), "central_govt": T("at a central government site", "kendra sarkar ke daftar mein", "केंद्र सरकार के दफ्तर में"),
    "proprietorship": T("sole proprietor", "akele maalik (proprietor)", "अकेले मालिक (प्रोपराइटर)"), "partnership": T("partnership", "partnership", "पार्टनरशिप"), "company": T("company", "company", "कंपनी"), "llp": T("LLP", "LLP", "LLP"), "shg_cooperative": T("SHG/cooperative/trust", "SHG/cooperative/trust", "SHG/सहकारी/ट्रस्ट"),
    "groundwater": T("ground water", "borewell ka paani", "बोरवेल का पानी"), "street_vendor_registered": T("Street Vendors Act registration", "Street Vendors Act registration", "स्ट्रीट वेंडर्स एक्ट रजिस्ट्रेशन"),
}


def amount(r):
    """Readable yearly amount for a turnover interval, in three languages."""
    from .numbers import inr
    lo, hi = r["lo"], r["hi"]
    if hi is None:
        en, hg, hi_ = f"more than {inr(lo - 1)}", f"{inr(lo - 1)} se zyada", f"{inr(lo - 1)} से ज़्यादा"
    elif r.get("approx") and r.get("mid"):
        en, hg, hi_ = f"about {inr(r['mid'])}", f"lagbhag {inr(r['mid'])}", f"लगभग {inr(r['mid'])}"
    elif lo == hi:
        en = hg = hi_ = inr(lo)
    elif lo <= 0:
        en, hg, hi_ = f"up to {inr(hi)}", f"{inr(hi)} tak", f"{inr(hi)} तक"
    else:
        en, hg, hi_ = f"{inr(lo)} to {inr(hi)}", f"{inr(lo)} se {inr(hi)}", f"{inr(lo)} से {inr(hi)}"
    return T(en, hg, hi_.replace("crore", "करोड़").replace("lakh", "लाख"))


def fill(msg, **kw):
    """Fill placeholders per language. Values may be plain or {en,hing,hi}."""
    return {l: msg[l].format(**{k: (v[l] if isinstance(v, dict) else v) for k, v in kw.items()}) for l in ("en", "hing", "hi")}


def join(items, n=None, sep=", "):
    items = items[:n] if n else items
    return {l: sep.join(i[l] for i in items) for l in ("en", "hing", "hi")}
