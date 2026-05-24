"""FastAPI service exposing the multi-agent pipeline."""
from __future__ import annotations

import asyncio
import logging
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from core.orchestrator import run_batch, run_pipeline
from core.schemas import JobApplicationPackage

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(title="Multi-Agent Job Application Engine", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# In-memory job store (swap for Redis in prod)
_JOBS: dict[str, dict[str, Any]] = {}


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/run")
async def run(
    jd: str = Form(..., description="JD text or URL"),
    resume_text: str | None = Form(None),
    resume_file: UploadFile | None = File(None),
) -> JobApplicationPackage:
    resume_source = await _resolve_resume(resume_text, resume_file)
    return await run_pipeline(jd, resume_source)


@app.post("/batch")
async def batch(
    jds: list[str] = Form(..., description="One JD URL/text per item"),
    resume_text: str | None = Form(None),
    resume_file: UploadFile | None = File(None),
    max_concurrent: int = Form(3),
) -> dict:
    """Submit a batch and return job_id. Poll /batch/{job_id} for status."""
    resume_source = await _resolve_resume(resume_text, resume_file)
    job_id = uuid.uuid4().hex[:12]
    _JOBS[job_id] = {"status": "running", "total": len(jds), "results": []}
    asyncio.create_task(_run_batch_bg(job_id, jds, resume_source, max_concurrent))
    return {"job_id": job_id, "status": "running", "total": len(jds)}


@app.get("/batch/{job_id}")
def batch_status(job_id: str) -> dict:
    job = _JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


async def _run_batch_bg(job_id: str, jds: list[str], resume_source: str, max_concurrent: int) -> None:
    try:
        results = await run_batch(jds, resume_source, max_concurrent=max_concurrent)
        _JOBS[job_id] = {
            "status": "done",
            "total": len(jds),
            "results": [r.model_dump() for r in results],
        }
    except Exception as e:
        _JOBS[job_id] = {"status": "error", "error": str(e)}


async def _resolve_resume(resume_text: str | None, resume_file: UploadFile | None) -> str:
    if resume_file:
        suffix = Path(resume_file.filename or "resume.txt").suffix or ".txt"
        target = UPLOAD_DIR / f"{uuid.uuid4().hex}{suffix}"
        target.write_bytes(await resume_file.read())
        return str(target)
    if resume_text:
        return resume_text
    raise HTTPException(400, "Provide resume_text or resume_file")
