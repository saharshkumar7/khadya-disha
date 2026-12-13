"""Indian money expressions -> annual rupee interval.

Handles: "dedh crore", "sava do karod", "1 crore 20 lakh", "mahine ka 8 lakh", "10-12 lakh",
"50 lakh se kam", "lagbhag 90 lakh", "रोज़ का पांच हज़ार", "6 mahine mein 40 lakh".
Always returns an interval plus a note of how it was worked out, so the app can read it back.
"""
from __future__ import annotations

import math
import re

from difflib import SequenceMatcher

from .text import fold, is_dev, tokens

_HI = ("shunya|ek|do|teen,tin|char,chaar|paanch,panch|chhe,chhah,che,chah,chai,chey|saat|aath|nau,no|das,dus|gyarah,gyara|barah,baarah,bara|terah,tera|chaudah,chauda|pandrah,pandra|solah,sola|satrah,satra|atharah,attharah,athara|unnis|bees,bis|"
       "ikkis|bais,baais|teis|chaubis|pachees,pachis|chhabbis|sattais|atthais,athais|untis,unatis|tees,tis|ikattis,iktis|battis|taintis,tentis|chauntis|paintis|chhattis|saintis|adtis,artis|"
       "untalis,untalees|chalis,chalees|iktalis|bayalis|taintalis|chavalis|paintalis,paintalees|chhiyalis|saintalis|adtalis|unchas|pachas,pachaas|ikyavan|bavan|tirpan|chauvan|pachpan|chhappan|sattavan|"
       "atthavan|unsath|saath,saathh,sath|iksath|basath|tirsath|chausath|painsath|chhiyasath|sadsath|adsath|unhattar|sattar|ikhattar|bahattar|tihattar|chauhattar|pachhattar,pichhattar,pachattar|chhihattar|"
       "satattar|athattar|unasi|assi|ikyasi|bayasi|tirasi|chaurasi|pachasi,pichasi|chhiyasi|satasi|athasi|navasi|nabbe,nabe|ikyanave|banave|tiranave|chauranave|pachanave,pichanave,panchanave|chhiyanave|"
       "satanave|atthanave|ninyanave")
_DEV = ("शून्य|एक|दो|तीन|चार|पांच,पाँच,पाच|छह,छः,छे,छ|सात|आठ|नौ|दस|ग्यारह|बारह|तेरह|चौदह|पंद्रह,पन्द्रह|सोलह|सत्रह|अठारह|उन्नीस|बीस|इक्कीस|बाईस,बाइस|तेईस,तेइस|चौबीस|पच्चीस|छब्बीस|सत्ताईस,सत्ताइस|अट्ठाईस,अठाईस|"
        "उनतीस|तीस|इकतीस|बत्तीस|तैंतीस|चौंतीस|पैंतीस|छत्तीस|सैंतीस|अड़तीस|उनतालीस|चालीस|इकतालीस|बयालीस|तैंतालीस|चवालीस|पैंतालीस|छियालीस|सैंतालीस|अड़तालीस|उनचास|पचास|इक्यावन|बावन|तिरपन|चौवन|पचपन|छप्पन|"
        "सत्तावन|अट्ठावन|उनसठ|साठ|इकसठ|बासठ|तिरसठ|चौंसठ|पैंसठ|छियासठ|सड़सठ|अड़सठ|उनहत्तर|सत्तर|इकहत्तर|बहत्तर|तिहत्तर|चौहत्तर|पचहत्तर|छिहत्तर|सतहत्तर|अठहत्तर|उनासी|अस्सी|इक्यासी|बयासी|तिरासी|चौरासी|पचासी|"
        "छियासी|सत्तासी|अट्ठासी|नवासी|नब्बे|इक्यानवे|बानवे|तिरानवे|चौरानवे|पचानवे,पंचानवे|छियानवे|सत्तानवे|अट्ठानवे|निन्यानवे")
_EN = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
_TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}


def _clean(w):
    return "".join(tokens(w)) if is_dev(w) else w


WORDS = {}
for _table in (_HI, _DEV):
    _rows = _table.split("|")
    assert len(_rows) == 100, len(_rows)
    for _i, _r in enumerate(_rows):
        for _w in _r.split(","):
            WORDS.setdefault(_clean(_w) if is_dev(_w) else fold(_w), _i)
EN_WORDS = {**_EN, **_TENS}
UNITS = {}
for _v, _ws in {100: "sau,hundred,सौ", 1e3: "hazaar,hazar,hajar,hajaar,thousand,k,हजार,थाउजेंड", 1e5: "lakh,lac,lacs,lakhs,laakh,lack,लाख,लैक", 1e7: "crore,crores,cr,karod,karor,caror,croe,करोड,क्रोर,करोर", 1e9: "arab,अरब"}.items():
    for _w in _ws.split(","):
        UNITS[_clean(_w) if is_dev(_w) else fold(_w)] = _v


def _set(s):
    return {_clean(w) if is_dev(w) else fold(w) for w in s.split(",")}


APPROX = _set("lagbhag,lagbhagh,kareeb,karib,qareeb,around,approx,approximately,about,roughly,takreeban,andazan,almost,nearly,लगभग,करीब,तकरीबन,अंदाजन,तकरीबन")
MONTH = _set("mahina,mahine,maheena,maheene,mahino,month,monthly,months,महीना,महीने,महीनों,माह,मंथली,मंथ")
DAY = _set("roz,roj,rozana,rojana,daily,din,day,रोज,रोजाना,दिन,डेली,प्रतिदिन")
WEEK = _set("hafta,hafte,week,weekly,हफ्ता,हफ्ते,सप्ताह")
YEAR = _set("saal,sal,salana,saalana,year,yearly,annual,annually,varsh,वर्ष,साल,सालाना,वार्षिक,ईयर")
SALES = _set("turnover,turn,bikri,sale,sales,revenue,turnovers,टर्नओवर,बिक्री,सेल,सेल्स,रेवेन्यू,receipts")
PROFIT = _set("profit,munafa,munafaa,margin,bachat,faayda,fayda,मुनाफा,प्रॉफिट,मार्जिन,बचत,फायदा")
OTHER = _set("loan,machine,machinery,investment,invest,nivesh,lagaya,lagaye,lagat,kiraya,rent,subsidy,salary,tankhwah,udhaar,karz,karza,fee,fees,fine,penalty,लोन,मशीन,निवेश,लगाया,लगाए,लागत,किराया,सब्सिडी,कर्ज,कर्जा,फीस,जुर्माना")
LESS = _set("kam,neeche,niche,under,below,less,within,tak,upto,max,maximum,कम,नीचे,तक,अंडर")
MORE = _set("zyada,jyada,zyaada,upar,above,over,more,adhik,plus,ज्यादा,ऊपर,अधिक,पार,paar")
TO = _set("se,to,ya,से,या")
NEG = _set("nahi,nahin,nhi,not,nai,नहीं,नही")


SLIGHT = _set("thoda,thodi,thoda sa,sa,bit,little,slightly,kaafi,bahut,थोडा,थोडी,सा,काफी,बहुत")
NEAR_UNITS = {"crore": 1e7, "karod": 1e7, "lakh": 1e5, "hazaar": 1e3}
KNOWN = MONTH | DAY | WEEK | YEAR | SALES | PROFIT | OTHER | APPROX | TO | NEG | _set("kg,kilo,gram,litre,liter,log,worker,workers,unit,units,dukaan,shop,shops,state,states,rajya,percent,baje,number,no,ton,tonne,packet,packets,din,age,umar,किलो,लोग,राज्य,यूनिट,पैकेट,लीटर,bar,baar,बार")


def _f(t):
    return t if is_dev(t) else fold(t)


def _unit(ts, j):
    """The unit at j. After a number, a slightly misheard one ("croore", "lakhh") still counts."""
    if j >= len(ts):
        return None
    if (u := UNITS.get(_f(ts[j]))):
        return u
    w = ts[j]
    if j and 4 <= len(w) <= 8 and w.isascii() and w.isalpha() and _f(w) not in KNOWN:
        r, u = max((SequenceMatcher(None, w, n).ratio(), v) for n, v in NEAR_UNITS.items())
        return u if r >= 0.8 else None
    return None


def _num(ts, i):
    """Parse a bare number at i. Returns (value, next_i) or None."""
    t = ts[i]
    if re.fullmatch(r"\d+(\.\d+)?", t):
        v, j = float(t), i + 1
        if j + 1 < len(ts) and _f(ts[j]) in _set("point,पॉइंट,दशमलव,dashamlav"):
            n = _num(ts, j + 1)
            if n and n[0] < 100:
                return float(f"{int(v)}.{int(n[0])}"), n[1]
        return v, j
    w = _f(t)
    if t in EN_WORDS:
        v, j = EN_WORDS[t], i + 1
        if t in _TENS and j < len(ts) and ts[j] in _EN and 0 < _EN[ts[j]] < 10:
            v += _EN[ts[j]]; j += 1
    elif w in WORDS:
        v, j = WORDS[w], i + 1
    else:
        return None
    if j + 1 < len(ts) and _f(ts[j]) in _set("point,पॉइंट,दशमलव,dashamlav"):
        n = _num(ts, j + 1)
        if n and n[0] < 100:
            return float(f"{int(v)}.{int(n[0])}"), n[1]
    return float(v), j


HALF = _set("saadhe,sadhe,saade,sade,साढे")
QUART = _set("sava,sawa,savaa,सवा")
LESSQ = _set("paune,pone,पौने")
DEDH = _set("dedh,derh,ded,डेढ")
DHAI = _set("dhai,dhaai,adhai,ढाई,अढाई")
AADHA = _set("aadha,adha,half,आधा")


def _amount(ts, i):
    """Parse one number with its unit, e.g. 'sava do crore'. Returns (rupees, next_i, had_unit)."""
    w = _f(ts[i])
    unit = lambda j: _unit(ts, j)
    if w in DEDH and unit(i + 1):
        return 1.5 * unit(i + 1), i + 2, True
    if w in DHAI and unit(i + 1):
        return 2.5 * unit(i + 1), i + 2, True
    if w in AADHA and unit(i + 1):
        return 0.5 * unit(i + 1), i + 2, True
    if w in QUART and unit(i + 1):
        return 1.25 * unit(i + 1), i + 2, True
    if w in LESSQ and unit(i + 1):
        return 0.75 * unit(i + 1), i + 2, True
    off = 0.5 if w in HALF else 0.25 if w in QUART else -0.25 if w in LESSQ else 0
    n = _num(ts, i + 1 if off else i) if i + (1 if off else 0) < len(ts) else None
    if not n:
        return None
    v, j = n[0] + off, n[1]
    if unit(j) == 100 and unit(j + 1):           # "do sau crore"
        return v * 100 * unit(j + 1), j + 2, True
    if unit(j):
        return v * unit(j), j + 1, True
    return (v, j, False) if not off else None


def _compound(ts, i):
    a = _amount(ts, i)
    if not a or not a[2]:
        return a
    v, j, scale = a[0], a[1], None
    while j < len(ts):                             # "1 crore 20 lakh 50 hazaar"
        b = _amount(ts, j)
        if not b or not b[2] or b[0] >= _unit_of(ts, j - 1):
            break
        v += b[0]; j = b[1]
    return v, j, True


def _unit_of(ts, j):
    return _unit(ts, j) or 1


def parse_money(text, expecting=False):
    """Return a list of readings: {lo, hi, period, kind, approx, quote, basis}. hi None = no upper limit."""
    ts = tokens(text)
    out, i, stray = [], 0, None
    while i < len(ts):
        # Shared unit: "10 se 12 lakh", "das barah lakh", "dedh se do crore"
        a = _num(ts, i) or next(((v, i + 1) for s, v in ((DEDH, 1.5), (DHAI, 2.5)) if _f(ts[i]) in s), None)
        rng = None
        if a and a[1] < len(ts):
            j = a[1] + (1 if _f(ts[a[1]]) in TO else 0)
            b = _num(ts, j) if j < len(ts) else None
            if b and b[1] < len(ts) and _unit(ts, b[1]) and (b[0] > a[0] or a[0] - b[0] == 1 and j == a[1]) and (j > a[1] or not ts[i].isdigit()):
                u = _unit(ts, b[1])
                rng = (min(a[0], b[0]) * u, max(a[0], b[0]) * u, b[1] + 1)      # also "do ek lakh"
        if rng:
            lo, hi, j = rng
        else:
            c = _compound(ts, i)
            if not c:
                i += 1; continue
            lo = hi = c[0]; j = c[1]
            if not c[2]:
                bare_ok = lo >= 10000 and lo < 1e10 and (expecting or _rupee(ts, i, j))
                if not bare_ok:
                    if lo < 1000 and not (j < len(ts) and _f(ts[j]) in KNOWN | {",", ".", "?"}):
                        stray = j                      # a number whose unit was not heard
                    i = j; continue
            if j < len(ts) and _f(ts[j]) in TO and j + 1 < len(ts):
                d = _compound(ts, j + 1)
                if d and d[2] and d[0] > lo:
                    hi, j = d[0], d[1]
        left = max((x[1] for x in [(0, 0)] + [(o["_i"], o["_j"]) for o in out]), default=0)
        pre, post = ts[max(left, i - 7):i], ts[j:j + 6]
        cut = next((n for n, t in enumerate(post) if t in {".", ",", "?"} or t in {"aur", "lekin", "और", "लेकिन", "but", "and"} or t[0].isdigit()), len(post))
        post_c = post[:cut]
        fpre, fpost = [_f(t) for t in pre], [_f(t) for t in post_c if _f(t) not in SLIGHT]      # "1.5 crore se thoda zyada"
        if fpost[:1] and fpost[0] in NEG and not any(_f(t) in _set("hai,tha,है,था") for t in post_c[1:2]):
            i = j; continue                        # "2 crore nahi, 1 crore"
        approx = any(w in APPROX for w in fpre[-3:] + fpost[:2]) or "aas" in post_c or "आसपास" in post_c or "aaspaas" in post_c
        lo_, hi_ = lo, hi
        if len(fpost) > 1 and fpost[0] in TO and fpost[1] in LESS or fpost[:1] and fpost[0] in LESS or fpre[-1:] and fpre[-1] in (LESS | _set("than")) and fpre[-1] not in MORE and "more" not in pre[-2:]:
            lo_ = 0
        elif len(fpost) > 1 and fpost[0] in TO and fpost[1] in MORE or fpost[:1] and fpost[0] in MORE or fpre[-1:] and (fpre[-1] in MORE or pre[-2:] == ["more", "than"]):
            lo_, hi_ = lo + 1, math.inf
        period, div = "year", 1
        near = [(abs(n - len(fpre)) + 1, t, n, "pre") for n, t in enumerate(fpre)] + [(n + 1, t, n, "post") for n, t in enumerate(fpost)]
        for _, t, n, side in sorted(near):
            if t in YEAR:
                period = "year"; break
            if t in MONTH:
                period = "month"
                seq = pre if side == "pre" else post_c
                prev = _num(seq, n - 1) if n > 0 else None
                if prev and 1 < prev[0] <= 12:
                    div = prev[0]
                break
            if t in WEEK:
                period = "week"; break
            if t in DAY:
                period = "day"; break
        ctx = fpre + fpost
        sales = any(t in SALES for t in ctx)
        kind = "sales" if sales else "profit" if any(t in PROFIT for t in ctx) else "other" if any(t in OTHER for t in ctx) else "money"
        if any(t in PROFIT for t in fpost[:3] + fpre[-3:]) and not any(t in SALES for t in fpost[:3] + fpre[-3:]):
            kind = "profit"
        mul = {"year": (1, 1), "month": (12 / div, 12 / div), "week": (52, 52), "day": (300, 365)}[period]
        A, B = lo_ * mul[0], (hi_ * mul[1] if hi_ != math.inf else math.inf)
        if approx and hi_ != math.inf and lo_ > 0:
            A, B = A * 0.9, B * 1.1
        out.append({"lo": round(A), "hi": None if B == math.inf else round(B), "period": period, "kind": kind, "approx": approx,
                    "quote": " ".join(ts[max(0, i):j]), "said": round(lo) if lo == hi else None, "garbled": stray is not None and 0 <= i - stray <= 2, "_i": i, "_j": j})
        i = j
    for o in out:
        o.pop("_i"); o.pop("_j")
    return out


def _rupee(ts, i, j):
    near = ts[max(0, i - 1):i] + ts[j:j + 1]
    return any(_f(t) in _set("rs,rupee,rupees,rupaye,rupay,rupya,inr,रुपये,रुपए,रुपया") for t in near)


def turnover_from(text, expecting=False):
    """Pick the reading that is the turnover. Returns (reading | None, problem | None)."""
    r = parse_money(text, expecting)
    sales = [x for x in r if x["kind"] == "sales"] or [x for x in r if x["kind"] == "money"]
    if sales:
        yearly = [x for x in sales if x["period"] == "year"]
        explicit = [x for x in yearly if x["kind"] == "sales"]
        pick = (explicit or yearly or sales)[-1]
        return (None, "garbled") if pick["garbled"] else (pick, None)
    if any(x["kind"] == "profit" for x in r):
        return None, "profit"
    return None, None


def inr(n):
    """Short form only when it is exact: Rs 1,50,40,000 must never be shown as "1.5 crore"."""
    if n is None:
        return "no limit"
    for u, name in ((1e7, "crore"), (1e5, "lakh")):
        if n >= u and (u == 1e7 or n < 1e7) and abs(round(n / u, 2) * u - n) < 0.5:
            return f"₹{n / u:.2f}".rstrip("0").rstrip(".") + f" {name}"
    d = str(int(n))
    if len(d) > 3:
        head, tail = d[:-3], d[-3:]
        d = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head) + "," + tail
    return "₹" + d
