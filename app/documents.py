"""Reads an uploaded document on this machine: quality check, text, type, and a few fields.

Nothing is sent anywhere. The file is written to a temporary folder for OCR and deleted straight
after. Only the document type, the checked fields and a fingerprint are kept; ID numbers are masked.
"""
from __future__ import annotations

import hashlib
import io
import os
import pathlib
import re
import subprocess
import tempfile
from datetime import date

from PIL import Image, ImageFilter, ImageStat

from .audit import redact
from .numbers import turnover_from

OCR = pathlib.Path(__file__).resolve().parents[1] / "tools" / "ocr.ps1"
MAX_BYTES = 8 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 60_000_000

TYPES = [  # first match wins; every word group must be present
    ("turnover_statement", r"annual turnover|turnover statement|gross receipts|annual sales", r"statement|certificate|profit|account|financial year"),
    ("water_report", r"water", r"analysis|potab|laborator|test report|coliform"),
    ("form_ix", r"form\s*(ix|9)\b", r"nominat"),
    ("possession", r"rent agreement|lease (deed|agreement)|leave and licen|sale deed|electricity bill|tenant|landlord", r""),
    ("constitution_doc", r"partnership deed|memorandum of association|articles of association|self.?declaration", r""),
    ("layout_plan", r"layout|blueprint|floor plan", r"sq|metre|meter|area"),
    ("equipment_list", r"equipment|machinery", r"capacity|hp|horse|list"),
    ("recall_plan", r"recall plan", r""),
    ("iec", r"importer.?exporter code|\biec\b", r""),
    ("photo_id", r"photo identity|identity card|aadhaar|permanent account number|voter|driving licen[cs]e|election commission|photo id", r""),
    ("address_proof", r"address proof|proof of address|property tax|residence certificate", r""),
]


def classify(text):
    t = text.lower()
    if "food safety and standards" in t and "order" in t:
        return None                                    # an FSSAI circular, not the applicant's document
    for name, a, b in TYPES:
        if re.search(a, t) and (not b or re.search(b, t)):
            return name
    return None


def _date(s):
    m = re.search(r"(\d{1,2})[\-/. ](\d{1,2})[\-/. ](\d{4})", s)
    if not m:
        return None
    d, mth, y = map(int, m.groups())
    try:
        return date(y, mth, d)
    except ValueError:
        return None


def fields(text, kind, today=None):
    out, today = {}, today or date.today()
    for line in text.splitlines():
        m = re.match(r"\s*(?:name|applicant(?: name)?|proprietor)\s*[:\-]\s*(.{2,60})$", line, re.I)
        if m and "name" not in out:
            out["name"] = m.group(1).strip()
        if re.search(r"valid (?:till|until|upto|up to)|expir", line, re.I) and (d := _date(line)):
            out["expiry"] = d.strftime("%d-%m-%Y")
            out["expired"] = d < today
        if kind == "turnover_statement" and "turnover" not in out and re.search(r"turnover|gross receipts|annual sales", line, re.I):
            nums = re.sub(r"\b(?:f\.?y\.?|financial year|for the year)?\s*20\d\d\s*[-–]\s*\d{2,4}", " ", line, flags=re.I)
            r, _ = turnover_from(nums, expecting=True)
            if r and r["lo"] == r["hi"]:
                out["turnover"], out["turnover_line"] = r["lo"], line.strip()[:160]
    if kind == "turnover_statement" and "turnover" not in out:        # label and figure on separate OCR lines
        flat = re.sub(r"\b20\d\d\s*[-–]\s*\d{2,4}", " ", " ".join(text.split()))
        m = re.search(r"(?:annual turnover|gross receipts|turnover|annual sales)[^0-9]{0,80}((?:rs\.?|inr|₹)?\s*[\d,.]+\s*(?:lakhs?|crores?)?)", flat, re.I)
        if m:
            r, _ = turnover_from("turnover " + m.group(1), expecting=True)
            if r and r["lo"] == r["hi"]:
                out["turnover"], out["turnover_line"] = r["lo"], m.group(0)[:160]
    return redact(out)


def sharpness(img):
    """Edge contrast on a normalised grey image. Low values mean blur or an empty frame."""
    g = img.convert("L")
    g.thumbnail((1000, 1000))
    edges = g.filter(ImageFilter.Kernel((3, 3), (0, 1, 0, 1, -4, 1, 0, 1, 0), scale=1, offset=128))
    w, h = edges.size
    return round(ImageStat.Stat(edges.crop((2, 2, w - 2, h - 2))).var[0], 1)


def without_commas(img):
    """Windows OCR drops numbers grouped the Indian way (90,00,000). Blank out the commas so it reads "90 00 000".

    Only marks that hang below the baseline are erased. A decimal point sits on the baseline, so
    "2.2 crore" can never become "22 crore".
    """
    w, h = img.size
    dark = bytearray(img.convert("L").point(lambda v: 1 if v < 140 else 0).tobytes())
    comps, i = [], dark.find(1)
    while i != -1:                                     # flood-fill each dark mark, clearing it as we go
        stack, x0, y0, x1, y1 = [i], w, h, 0, 0
        dark[i] = 0
        while stack:
            j = stack.pop()
            y, x = divmod(j, w)
            x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
            for dy in (-w, 0, w):
                for dx in (-1, 0, 1):
                    n = j + dy + dx
                    if 0 <= n < len(dark) and dark[n] and 0 <= x + dx < w:
                        dark[n] = 0
                        stack.append(n)
        comps.append((x0, y0, x1, y1))
        i = dark.find(1, i)
    out = img.convert("RGB")
    tall = [c for c in comps if 10 <= c[3] - c[1] <= h / 6 and c[2] - c[0] <= h / 6]
    for c in comps:
        ch, cw = c[3] - c[1], c[2] - c[0]
        left = [t for t in tall if t[2] <= c[0] + 1 and c[0] - t[2] < (t[3] - t[1]) * 0.5 and t[1] < c[1] <= t[3] + 1]
        right = [t for t in tall if t[0] >= c[2] - 1 and t[0] - c[2] < (t[3] - t[1]) * 0.5 and t[1] < c[1] <= t[3] + 1]
        if not left or not right:
            continue
        base, size = min(left[-1][3], right[0][3]), left[-1][3] - left[-1][1]
        if ch < size * 0.45 and cw < size * 0.35 and c[1] > base - size * 0.3 and c[3] >= base + size * 0.08:
            out.paste((255, 255, 255), (c[0] - 1, c[1] - 1, c[2] + 2, c[3] + 2))
    return out


BLUR_LIMIT = 60.0


def _fit(img):
    img = img.convert("RGB")
    if max(img.size) > 2600:
        img.thumbnail((2600, 2600))
    elif max(img.size) < 1400:
        img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)
    return img


def _ocr(img):
    if os.name != "nt" or not OCR.exists():
        return None
    img = _fit(img)
    with tempfile.TemporaryDirectory(prefix="khadya_") as d:
        p = pathlib.Path(d) / "page.png"
        img.save(p)
        try:
            r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(OCR), "-Path", str(p)],
                               capture_output=True, timeout=40, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.TimeoutExpired):
            return None
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None


def read(name, data, today=None):
    """Returns {file, readable, type, fields, issues, quality, sha256}. Never raises on bad input."""
    out = {"file": redact(re.sub(r"[^\w .\-()\u0900-\u097f]", "_", name))[:80], "readable": False, "type": None, "fields": {}, "issues": [], "quality": {}, "sha256": hashlib.sha256(data).hexdigest()}
    text = ""
    if data[:5] == b"%PDF-":
        try:
            import PyPDF2
            pages = PyPDF2.PdfReader(io.BytesIO(data)).pages
            text = "\n".join((pages[i].extract_text() or "") for i in range(min(len(pages), 5)))
        except Exception:
            out["issues"].append("damaged_pdf")
        if not text.strip() and not out["issues"]:
            out["issues"].append("scanned_pdf_send_photo")
    else:
        try:
            img = Image.open(io.BytesIO(data))
            img.load()
        except Exception:
            out["issues"].append("not_an_image_or_pdf")
            return out
        out["quality"] = {"width": img.width, "height": img.height, "sharpness": sharpness(img)}
        if out["quality"]["sharpness"] < BLUR_LIMIT:
            out["issues"].append("blurred_or_blank")
            return out
        text = _ocr(img)
        if text is None:
            out["issues"].append("ocr_unavailable")
            return out
    words = re.findall(r"[A-Za-z\u0900-\u097f]{3,}", text)
    out["quality"]["words"] = len(words)
    if len(words) < 5:
        out["issues"].append("too_little_text")
        return out
    out["readable"] = True
    out["type"] = classify(text)
    out["fields"] = fields(text, out["type"], today)
    if out["type"] == "turnover_statement" and "turnover" not in out["fields"]:
        if data[:5] != b"%PDF-" and (again := _ocr(without_commas(_fit(img)))):
            again = re.sub(r"(?<![\d.])(\d{1,2}(?: \d\d){0,3} \d{3})(?!\d)", lambda m: m.group().replace(" ", ""), again)
            out["fields"] = {**fields(again, out["type"], today), **out["fields"]}
        if "turnover" not in out["fields"]:
            out["issues"].append("figure_not_read")
    return out
