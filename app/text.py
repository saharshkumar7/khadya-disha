"""Script-neutral matching for Hindi, Hinglish and English.

"achaar", "achar" and "अचार" all reduce to the same consonant key, so one lexicon serves
Devanagari, Roman typing and the spelling noise that speech recognisers add.
"""
import re
import unicodedata
from difflib import SequenceMatcher
from functools import lru_cache

CONS = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ",
                ["k", "kh", "g", "gh", "n", "ch", "chh", "j", "jh", "n", "t", "th", "d", "dh", "n", "t", "th", "d", "dh", "n",
                 "p", "f", "b", "bh", "m", "y", "r", "l", "v", "sh", "sh", "s", "h", "l"]))
VOW = {"अ": "a", "आ": "aa", "इ": "i", "ई": "ii", "उ": "u", "ऊ": "uu", "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o", "ऍ": "e"}
MAT = {"ा": "aa", "ि": "i", "ी": "ii", "ु": "u", "ू": "uu", "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "e"}
DIG = str.maketrans("०१२३४५६७८९", "0123456789")


def translit(w):
    out = []
    for i, c in enumerate(w):
        if c in CONS:
            out.append(CONS[c])
            nxt = w[i + 1] if i + 1 < len(w) else ""
            if nxt not in MAT and nxt != "्":
                out.append("a")
        elif c in VOW:
            out.append(VOW[c])
        elif c in MAT:
            out.append(MAT[c])
        elif c in "ंँ":
            out.append("n")
        elif c not in "्ः":
            out.append(c)
    return "".join(out)


def is_dev(s):
    return any("ऀ" <= c <= "ॿ" for c in s)


@lru_cache(maxsize=20000)
def fold(w):
    """Light folding that keeps vowels. Used for very short words, where the key would collide."""
    if is_dev(w):
        w = translit(w)
    w = w.replace("w", "v").replace("ph", "f").replace("z", "j").replace("q", "k").replace("x", "ks").replace("ck", "k")
    w = w.replace("ee", "i").replace("oo", "u").replace("ii", "i").replace("uu", "u")
    w = w.replace("cch", "ch")
    w = re.sub(r"c(?!h)", "k", w).replace("chh", "ch").replace("sh", "s")
    w = re.sub(r"m(?=[pb])", "n", w)
    w = re.sub(r"(a+|e|o|u)y(?![aeiou])", r"\1i", w)
    return re.sub(r"(.)\1+", r"\1", w)


@lru_cache(maxsize=20000)
def key(w):
    w = fold(w)
    return w[:1] + w[1:].replace("a", "")


def normalise(s):
    s = unicodedata.normalize("NFD", s).replace("़", "")       # drop nukta: ड़ -> ड
    s = unicodedata.normalize("NFC", s).translate(DIG).lower()
    s = s.replace("₹", " rs ").replace("’", "'").replace("n't", "nt ")
    s = re.sub(r"(?<=\d),(?=\d)", "", s)
    s = re.sub(r"(\d)\s*[-–]\s*(\d)", r"\1 se \2", s)
    # Chrome writes "साढ़े सात लाख" as "7:30 लाख", as if it were a clock time. Before a money word it is a fraction.
    s = re.sub(r"(\d+):(15|30|45)(?=\s*(?:हजार|लाख|करोड|hazaar|hazar|thousand|lakh|lac|crore|karod|cr\b))", lambda m: f"{int(m[1]) + int(m[2]) / 60:g}", s)
    s = re.sub(r"(?<=\d)(?=[a-zऄ-ह])|(?<=[a-zऀ-ॿ])(?=\d)", " ", s)
    s = re.sub(r"(?<!\d)\.|\.(?!\d)", " . ", s)
    s = re.sub(r"[।;:!]", " . ", s)
    s = re.sub(r"[,]", " , ", s)
    s = re.sub(r"[?]", " ? ", s)
    return re.sub(r"[^\w\s.,?ऀ-ॿ]", " ", s).strip()


FILLERS = {"umm", "um", "uh", "uhh", "hmm", "aa", "err", "matlab", "woh", "wo", "yaani", "actually", "basically", "उम्म", "मतलब", "वो", "यानी"}


def tokens(s):
    """Words without hesitation sounds. "matlab" stays when it is the question itself ("iska matlab kya hai")."""
    ts = normalise(s).split()
    keep = {"kya", "क्या", "what", "means"} & set(ts)
    return [t for t in ts if t not in FILLERS or (keep and t in ("matlab", "मतलब"))]


class Lexicon:
    """Maps phrases to concepts. Longest phrase wins; long single words also match fuzzily."""

    def __init__(self, table: dict):
        self.exact, self.single = {}, {}
        for concept, phrases in table.items():
            for p in phrases.split("|"):
                ws = normalise(p).split()
                if not ws:
                    continue
                ks = tuple(self._k(w) for w in ws)
                self.exact.setdefault(ks, []).append(concept) if concept not in self.exact.get(ks, []) else None
                if len(ws) == 1 and len(key(ws[0])) >= 5:
                    self.single[key(ws[0])] = concept
        self.max = max(len(k) for k in self.exact)

    @staticmethod
    def _k(w):
        """Short words must match with their vowels and sh/s intact: "fees" is not "fish"."""
        k = key(w)
        return k if len(k) > 3 else "=" + fold(w) + ("~sh" if re.search(r"sh|श|ष", w) else "")

    def find(self, toks):
        """Yield (start, end, concept). Tokens are consumed by the longest match first."""
        ks = [self._k(t) for t in toks]
        for i, t in enumerate(toks):                   # oblique plurals: "masalon ki" -> masala
            m = re.fullmatch(r"(.{3,})(?:on|o|ों|ओं)", t)
            if m and not any(ks[i] in k for k in self.exact):
                ks[i] = next((k for e in ("a", "", "e", "i", "ा", "ी") if (k := self._k(m[1] + e)) and (k,) in self.exact), ks[i])
        used, hits = [False] * len(toks), []
        for n in range(min(self.max, len(toks)), 0, -1):
            for i in range(len(toks) - n + 1):
                if any(used[i:i + n]):
                    continue
                for c in self.exact.get(tuple(ks[i:i + n]), ()):
                    hits.append((i, i + n, c))
                    used[i:i + n] = [True] * n
        for phrase, concepts in self.exact.items():    # multi-word phrases with one slightly misheard word
            n = len(phrase)
            if n < 2 or any(p.startswith("=") and len(p) < 4 for p in phrase):
                continue
            for i in range(len(toks) - n + 1):
                if any(used[i:i + n]):
                    continue
                off = [(a, b) for a, b in zip(phrase, ks[i:i + n]) if a != b]
                if len(off) == 1 and len(off[0][0]) >= 4 and off[0][0][0] == off[0][1][0] and SequenceMatcher(None, *off[0]).ratio() >= 0.8:
                    hits += [(i, i + n, c) for c in concepts]
                    used[i:i + n] = [True] * n
        for i, t in enumerate(toks):
            k = key(t)
            if used[i] or len(k) < 5 or t.isdigit():
                continue
            best = max(((SequenceMatcher(None, k, s).ratio(), c) for s, c in self.single.items() if s[0] == k[0] and abs(len(s) - len(k)) <= 1), default=(0, None))
            if best[0] >= 0.85:
                hits.append((i, i + 1, best[1])); used[i] = True
        return sorted(hits)


def language_of(s):
    """hi = Devanagari, hing = Roman Hindi or mixed, en = English."""
    if sum("ऀ" <= c <= "ॿ" for c in s) > len(re.sub(r"\s", "", s)) * 0.3:
        return "hi"
    hindi = {"hai", "hain", "ka", "ki", "ke", "mein", "main", "hum", "aur", "nahi", "nahin", "haan", "ji", "se", "kya", "mera", "meri", "mere", "karte", "karta", "karti",
             "banate", "banati", "banata", "bechte", "chahiye", "kitna", "kitni", "kaise", "hoga", "ko", "par", "ghar", "saal", "mahine", "kar", "karo", "bhi", "ab", "to", "toh",
             "hu", "hoon", "ho", "lakh", "crore", "karod", "namaste", "theek", "bata", "batao", "wala", "dukaan", "koi", "kuch", "agar", "jaye", "jaaye", "jayega", "gaya", "gayi", "lagegi", "lagenge", "lagega", "padega", "wahi", "sab", "abhi", "kaun", "kab", "kitne", "khud", "akele", "bilkul", "lagbhag", "dedh", "dhai", "sava", "saadhe", "hazaar", "ek", "naya", "pakka", "baaki", "yeh", "woh", "isme", "unit", "paani", "saaf", "photo", "nhi", "banata", "bana", "dikha", "dila", "karna", "chalati", "chalate", "bechti", "bechta", "rakha", "taiyar", "apna", "apni", "wale", "wali", "thela", "pata", "maine", "tha", "thi", "aap"}
    t = re.findall(r"[a-z]+", s.lower())
    strong = [w for w in t if w in hindi and w not in {"lakh", "crore", "to", "main", "par", "ho", "hum", "unit", "photo", "sab", "ab"}]
    if strong:
        return "hing"
    return "en" if len(t) >= 3 else None
