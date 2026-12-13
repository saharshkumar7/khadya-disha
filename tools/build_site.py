"""Build the serverless version for GitHub Pages into docs/.   python -X utf8 tools/build_site.py"""
import io
import json
import pathlib
import shutil
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import documents  # noqa: E402
from app.engine import SOURCES, table_rows  # noqa: E402
from app.scenarios import SCENARIOS  # noqa: E402

OUT = ROOT / "docs"
shutil.copytree(ROOT / "static", OUT / "static", dirs_exist_ok=True, ignore=shutil.ignore_patterns("kitchen_noise.wav", "speech.html", "index.html"))
shutil.copytree(ROOT / "sample_docs", OUT / "samples", dirs_exist_ok=True)
shutil.copy(ROOT / "web" / "local.js", OUT / "static" / "local.js")
shutil.copy(ROOT / "eval" / "speech" / "summary.json", OUT / "static" / "speech-summary.json")
(OUT / ".nojekyll").write_text("")

# absolute /static/ paths do not work under /khadya-disha/
for name, page in (("index.html", "index.html"), ("speech.html", "speech-test.html")):
    h = (ROOT / "static" / name).read_text(encoding="utf-8").replace('"/static/', '"static/').replace('href="/"', 'href="./"')
    h = h.replace('<script src="static/strings.js">', '<script src="static/local.js"></script>\n<script src="static/strings.js">') if name == "index.html" else h.replace('<script src="static/listen.js">', '<script src="static/local.js"></script>\n<script src="static/listen.js">')
    assert "static/local.js" in h and '"/static' not in h
    (OUT / page).write_text(h, encoding="utf-8")
for css in (OUT / "static").rglob("*.css"):
    up = "./" if css.parent.name == "fonts" else ""
    t = css.read_text(encoding="utf-8")
    css.write_text(t.replace("/static/fonts/", up) if up else t.replace("/static/", ""), encoding="utf-8")

(OUT / "static" / "info.json").write_text(json.dumps({"sources": SOURCES, "table_rows": table_rows(), "scenarios": SCENARIOS, "model_fallback": False}, ensure_ascii=False), encoding="utf-8")

samples = {}
for p in sorted((ROOT / "sample_docs").glob("*.png")):
    r = documents.read(p.name, p.read_bytes())
    assert "ocr_unavailable" not in r["issues"], "build on Windows, where the OCR engine is available"
    samples[r["sha256"]] = r
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    for n in ("__init__", "audit", "dialogue", "engine", "extract", "messages", "numbers", "pack", "requirements", "text", "topics"):
        z.write(ROOT / "app" / f"{n}.py", f"app/{n}.py")
    for n in ("kob.json", "sources.json"):
        z.write(ROOT / "app" / "data" / n, f"app/data/{n}")
    z.writestr("app/llm.py", '"""Not available in the web build."""\n\n\ndef enabled():\n    return False\n\n\ndef propose(text, question):\n    return None\n')
    z.write(ROOT / "web" / "browser.py", "browser.py")
    z.writestr("samples.json", json.dumps(samples, ensure_ascii=False))
(OUT / "static" / "app.zip").write_bytes(buf.getvalue())
print("docs/ built:", round(sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) / 1e6, 1), "MB,", len(samples), "sample documents")
