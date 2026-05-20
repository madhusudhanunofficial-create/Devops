from __future__ import annotations

import os
import sys
import uuid
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import aiofiles
from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

# Allow running as `uvicorn main:app` from the `backend/` folder.
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from backend.celery_app import run_verification
from backend.database import (
    ensure_indexes,
    get_document,
    get_public_verification,
    get_verification,
    patch_document,
    upsert_document,
    upsert_verification,
)
from backend.models import DocumentRecord, ExtractedFields, ModuleState, StatusResponse, UploadResponse, VerifyRequest, VerifyResponse
from backend.multilingual.translator import IndicTranslator
from backend.nlp.processor import NLPProcessor
from backend.ocr.extractor import DocumentExtractor
from backend.report.generator import ReportGenerator


load_dotenv()

# Order must match ModuleState / dashboard module list (9 steps).
_PROGRESS_MODULE_KEYS = (
    "ocr",
    "nlp",
    "llm",
    "court_trail",
    "encumbrance",
    "family_tree",
    "risk_score",
    "blockchain",
    "report",
)


def verification_progress_pct(modules: dict[str, Any]) -> int:
    """
    Weighted completion: a module in ``processing`` counts as half done so the
    progress bar moves during long-running work instead of appearing stuck.
    """
    if not isinstance(modules, dict):
        return 0
    total = len(_PROGRESS_MODULE_KEYS)
    acc = 0.0
    for key in _PROGRESS_MODULE_KEYS:
        v = str(modules.get(key) or "pending").lower()
        if v in ("done", "error"):
            acc += 1.0
        elif v == "processing":
            acc += 0.5
    return int(min(100, round(100.0 * acc / total)))


app = FastAPI(title="BhoomiScan PropChain Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _utc_now() -> str:
    return datetime.utcnow().isoformat()


def _upload_root() -> Path:
    # Windows-friendly temp directory ("/tmp/..." is not reliable on Windows)
    base = os.getenv("PROPCHAIN_UPLOAD_DIR", "").strip() or os.path.join(tempfile.gettempdir(), "propchain")
    return Path(base)


@app.on_event("startup")
async def _startup() -> None:
    try:
        await ensure_indexes()
    except Exception:
        # Mongo may not be available at startup; endpoints will still run and retry.
        pass


@app.post("/api/upload", response_model=UploadResponse)
async def upload(
    files: list[UploadFile] = File(...),
    language: str = Form(...),
    property_id: Optional[str] = Form(None),
) -> Any:
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")

    session_id = str(uuid.uuid4())
    document_id = str(uuid.uuid4())

    root = _upload_root() / session_id
    root.mkdir(parents=True, exist_ok=True)

    saved_paths: list[str] = []
    deed_path = ""
    for i, f in enumerate(files):
        if not (f.filename or "").lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are accepted")
        out = root / f.filename
        async with aiofiles.open(out, "wb") as wf:
            content = await f.read()
            await wf.write(content)
        saved_paths.append(str(out))
        if i == 0:
            deed_path = str(out)

    extractor = DocumentExtractor()
    extracted = extractor.extract(deed_path)
    extracted_fields = ExtractedFields(**extracted)

    nlp = NLPProcessor()
    _ = nlp.extract_entities(extracted_fields.raw_text)  # module 2 run for completeness
    translator = IndicTranslator()
    detected_lang = translator.detect_language(extracted_fields.raw_text)

    rec = DocumentRecord(
        document_id=document_id,
        session_id=session_id,
        deed_pdf_path=deed_path,
        uploaded_files=saved_paths,
        extracted_fields=extracted_fields,
        detected_language=detected_lang,
        requested_language=language,
    ).model_dump()
    if property_id:
        rec["property_id"] = property_id
    else:
        rec["property_id"] = property_id or extracted_fields.survey_number or document_id

    try:
        await upsert_document(rec)
    except Exception:
        # If Mongo is down, still return uploaded response (demo will rely on worker/mongo though).
        pass

    return UploadResponse(
        document_id=document_id,
        session_id=session_id,
        extracted_fields=extracted_fields,
        detected_language=detected_lang,
        requested_language=language,
        page_count=extracted_fields.page_count,
        status="uploaded",
    )


@app.post("/api/verify/{document_id}", response_model=VerifyResponse)
async def verify(
    document_id: str,
    body: VerifyRequest,
    background_tasks: BackgroundTasks,
) -> Any:
    verification_id = str(uuid.uuid4())
    modules = ModuleState(ocr="done", nlp="done").model_dump()

    verification = {
        "verification_id": verification_id,
        "document_id": document_id,
        "requested_language": body.language,
        "status": "processing",
        "modules": {
            **modules,
            "llm": "pending",
            "court_trail": "pending",
            "encumbrance": "pending",
            "family_tree": "pending",
            "risk_score": "pending",
            "blockchain": "pending",
            "report": "pending",
        },
        "started_at": _utc_now(),
        "module_timestamps": {"ocr": _utc_now(), "nlp": _utc_now()},
    }
    try:
        await upsert_verification(verification)
    except Exception:
        pass

    # Keep document in sync with the language selected when starting verification.
    try:
        await patch_document(document_id, {"requested_language": body.language})
    except Exception:
        pass

    # Dispatch Celery task; if broker/worker is unavailable, run the same task after
    # responding so the client does not hang (axios default was timing out at 60s).
    try:
        run_verification.delay(verification_id, document_id)
    except Exception:
        background_tasks.add_task(run_verification, verification_id, document_id)

    return VerifyResponse(verification_id=verification_id, status="processing")


@app.get("/api/status/{verification_id}", response_model=StatusResponse)
async def status(verification_id: str) -> Any:
    rec = None
    try:
        rec = await get_verification(verification_id)
    except Exception:
        rec = None
    if not rec:
        raise HTTPException(status_code=404, detail="Verification not found")

    modules = rec.get("modules", {})
    pct = verification_progress_pct(modules)
    return StatusResponse(
        verification_id=verification_id,
        status=rec.get("status", "processing"),
        modules=ModuleState(**modules),
        percentage_complete=pct,
        module_timestamps=rec.get("module_timestamps") or {},
    )


@app.get("/api/results/{verification_id}")
async def results(verification_id: str) -> Any:
    rec = None
    try:
        rec = await get_verification(verification_id)
    except Exception:
        rec = None
    if not rec:
        raise HTTPException(status_code=404, detail="Verification not found")

    if rec.get("status") != "completed":
        return {"verification_id": verification_id, "status": rec.get("status", "processing"), "modules": rec.get("modules", {})}, 202

    res = rec.get("results") or {}
    return res


@app.get("/api/report/{verification_id}")
async def report(verification_id: str) -> Any:
    rec = None
    try:
        rec = await get_verification(verification_id)
    except Exception:
        rec = None
    if not rec:
        raise HTTPException(status_code=404, detail="Verification not found")
    if rec.get("status") != "completed":
        raise HTTPException(status_code=202, detail="Verification still processing")
    res = rec.get("results") or {}
    pdf_bytes = ReportGenerator().generate(res)

    return StreamingResponse(
        iter([pdf_bytes]),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=propchain_{verification_id}.pdf"},
    )


@app.get("/api/verify-qr/{tx_hash}")
async def verify_qr(tx_hash: str) -> Any:
    rec = None
    try:
        rec = await get_public_verification(tx_hash)
    except Exception:
        rec = None
    if not rec:
        raise HTTPException(status_code=404, detail="Certificate not found")
    return rec

