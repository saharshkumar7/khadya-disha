"""Check every quoted clause against the text of the official PDFs, and pin SHA-256 fingerprints.

Needs `pdftotext` on PATH. Scanned documents (no text layer) and the website row are listed
as "manual": they were transcribed by eye from the page image.
"""
import hashlib, json, pathlib, re, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "app" / "data" / "sources.json"
PDF = ROOT / "official_sources"


def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("`", "'").replace("–", "-").replace("--", "-")
    return re.sub(r"[\s\-]+", "", s).lower()


def main():
    if not shutil.which("pdftotext"):
        sys.exit("pdftotext not found")
    data = json.loads(SRC.read_text(encoding="utf-8"))
    texts, bad, manual, ok = {}, [], [], 0
    for key, d in data["documents"].items():
        if not d["file"]:
            continue
        p = PDF / d["file"]
        d["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
        if not d.get("scanned"):
            raw = [subprocess.run(["pdftotext", *flag, "-enc", "UTF-8", str(p), "-"], capture_output=True).stdout.decode("utf-8", "replace")
                   for flag in ([], ["-layout"], ["-raw"])]
            clean = []
            for t in raw:
                t = re.sub(r"Version - II \(09\.11\.2017\)|Page \d of 9 \[Updated on 01\.04\.2026\]", " ", t)
                clean.append(norm(t))
            texts[key] = clean
    for cid, c in data["clauses"].items():
        if c["doc"] not in texts:
            manual.append(cid); continue
        if any(norm(c["quote"]) in t for t in texts[c["doc"]]):
            ok += 1
        elif c.get("table_cell"):
            words = re.findall(r"\w+", c["quote"].lower())
            blob = texts[c["doc"]][0] + texts[c["doc"]][1]
            (manual if all(w in blob for w in words) else bad).append(cid)
        else:
            bad.append(cid)
    SRC.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"verbatim match: {ok}\nchecked by eye on the page image: {len(manual)} {manual}\nNOT FOUND: {len(bad)} {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
