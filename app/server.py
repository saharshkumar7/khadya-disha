"""Local web server. Binds to this computer only and keeps sessions in memory."""
from __future__ import annotations

import json
import pathlib
import threading
import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import documents, llm, speechtest
from .audit import verify
from .dialogue import BOOL_Q, Session
from .engine import SOURCES, table_rows
from .pack import build_pack, to_html
from .scenarios import SCENARIOS

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAX_SESSIONS, IDLE = 200, 2 * 3600
app = FastAPI(title="Khadya Disha", docs_url=None, redoc_url=None, openapi_url=None)
sessions: dict[str, Session] = {}
lock = threading.Lock()
CSP = "default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"


@app.middleware("http")
async def guard(request: Request, call_next):
    host = request.headers.get("host", "").rsplit(":", 1)[0]
    if host not in ("127.0.0.1", "localhost", "testserver"):
        return JSONResponse({"detail": "This app only answers on this computer."}, 403)
    origin = request.headers.get("origin")
    if request.method != "GET" and origin and origin.split("//")[-1] != request.headers.get("host"):
        return JSONResponse({"detail": "Cross-site request refused."}, 403)
    r = await call_next(request)
    r.headers.update({"Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Permissions-Policy": "microphone=(self), camera=(), geolocation=()", "Cache-Control": "no-store"})
    return r


class NewSession(BaseModel):
    lang: str = Field("hing", pattern="^(hi|hing|en)$")
    auto_lang: bool = True


class Alt(BaseModel):
    text: str = Field(max_length=2000)
    confidence: float = Field(0, ge=0, le=1)


class Turn(BaseModel):
    alternatives: list[Alt] = Field(min_length=1, max_length=8)
    mode: str = Field("text", pattern="^(voice|text|tap)$")


class DocStatus(BaseModel):
    document: str
    status: str = Field(pattern="^(have|missing|unset)$")


class Attempt(BaseModel):
    speaker: str = Field(pattern=r"^S\d{1,3}$")
    home: str
    condition: str
    prompt: str
    alternatives: list[Alt] = Field(max_length=8)
    ms: int | None = Field(None, ge=0, le=120_000)
    room_db: int | None = Field(None, ge=-120, le=10)
    browser: str = Field("", max_length=300)


class AttemptId(BaseModel):
    id: str


class Name(BaseModel):
    name: str


def get(sid):
    s = sessions.get(sid)
    if not s:
        raise HTTPException(404, "Session not found. Start again.")
    return s


@app.post("/api/session")
def new_session(b: NewSession):
    now = time.time()
    with lock:
        for k in [k for k, s in sessions.items() if now - s.touched > IDLE]:
            del sessions[k]
        if len(sessions) >= MAX_SESSIONS:
            del sessions[min(sessions, key=lambda k: sessions[k].touched)]
        s = Session(b.lang, b.auto_lang)
        sessions[s.id] = s
    return s.start()


@app.post("/api/session/{sid}/turn")
def turn(sid: str, b: Turn):
    s = get(sid)
    with lock:
        return s.handle([a.model_dump() for a in b.alternatives], b.mode)


@app.post("/api/session/{sid}/language")
def language(sid: str, b: NewSession):
    s = get(sid)
    with lock:
        s.lang, s.auto_lang = b.lang, b.auto_lang
        return s._reply(s._ask(repeat=True) if s.pending else [])


@app.post("/api/session/{sid}/document")
async def document(sid: str, request: Request, name: str = "document"):
    s = get(sid)
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > documents.MAX_BYTES:
            raise HTTPException(413, "File is larger than 8 MB.")
    if not data:
        raise HTTPException(400, "The file is empty.")
    result = await run_in_threadpool(documents.read, name, bytes(data))
    with lock:
        return s.add_document(result)


@app.post("/api/session/{sid}/doc-status")
def doc_status(sid: str, b: DocStatus):
    s = get(sid)
    with lock:
        return s.tick_doc(b.document, b.status)


@app.post("/api/session/{sid}/clear")
def clear(sid: str, b: Name):
    s = get(sid)
    if b.name not in {"activities", "products", "turnover", "constitution", "business_name", "applicant_name", "address", "home_based", "multi_state", "premises", "export", "online", *BOOL_Q.values()}:
        raise HTTPException(400, "That fact can't be cleared.")
    with lock:
        return s.clear(b.name)


@app.delete("/api/session/{sid}")
def delete(sid: str):
    with lock:
        sessions.pop(sid, None)
    return {"deleted": True}


@app.get("/api/session/{sid}/pack.json")
def pack_json(sid: str):
    s = get(sid)
    with lock:
        body = json.dumps(build_pack(s), ensure_ascii=False, indent=1)
    return Response(body, media_type="application/json", headers={"Content-Disposition": f'attachment; filename="decision-pack-{sid[:8]}.json"'})


@app.get("/api/session/{sid}/pack", response_class=HTMLResponse)
def pack_html(sid: str):
    s = get(sid)
    with lock:
        return to_html(build_pack(s))


@app.get("/api/session/{sid}/audit.json")
def audit(sid: str):
    s = get(sid)
    with lock:
        body = json.dumps({"chain_valid": verify(s.audit.events), "events": s.audit.events}, ensure_ascii=False, indent=1)
    return Response(body, media_type="application/json", headers={"Content-Disposition": f'attachment; filename="audit-{sid[:8]}.json"'})


@app.get("/speech-test", response_class=HTMLResponse)
def speech_page():
    return (ROOT / "static" / "speech.html").read_text(encoding="utf-8")


@app.get("/api/speech/setup")
def speech_setup():
    return {"prompts": [{k: p[k] for k in ("id", "group", "kind", "text")} for p in speechtest.PROMPTS.values()], "conditions": speechtest.CONDITIONS, "home_languages": speechtest.HOME_LANGUAGES}


@app.post("/api/speech/attempt")
def speech_attempt(b: Attempt):
    if b.prompt not in speechtest.PROMPTS or b.condition not in speechtest.CONDITIONS or b.home not in speechtest.HOME_LANGUAGES:
        raise HTTPException(400, "Unknown sentence, condition or language.")
    return speechtest.record(b.speaker, b.home, b.condition, b.prompt, [a.model_dump() for a in b.alternatives], b.ms, b.room_db, b.browser)


@app.post("/api/speech/misread")
def speech_misread(b: AttemptId):
    if not speechtest.mark_misread(b.id):
        raise HTTPException(404, "Attempt not found.")
    return {"ok": True}


@app.get("/api/speech/recorded")
def speech_recorded():
    p = speechtest.FILE.parent / "summary.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"sets": {}}


@app.get("/api/speech/report")
def speech_report():
    return speechtest.report()


@app.get("/api/info")
def info():
    return {"sources": SOURCES, "table_rows": table_rows(), "scenarios": SCENARIOS, "model_fallback": llm.enabled()}


@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "static" / "index.html").read_text(encoding="utf-8")


app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
app.mount("/samples", StaticFiles(directory=ROOT / "sample_docs"), name="samples")
