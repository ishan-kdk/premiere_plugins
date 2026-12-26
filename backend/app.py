from __future__ import annotations

import json
import os
import secrets
import shutil
import subprocess
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

import engine

APP_DIR = Path(__file__).resolve().parent
MEDIA_ROOTS = [Path(p.strip()).resolve() for p in os.getenv("EDITOR_AI_MEDIA_ROOTS", "").split(";") if p.strip()]
WORK_ROOT = Path(os.getenv("EDITOR_AI_WORKSPACE", str(APP_DIR.parent / "work"))).resolve()
EXPORT_ROOT = Path(os.getenv("EDITOR_AI_EXPORT_ROOT", str(APP_DIR.parent / "exports"))).resolve()
TOKEN = os.getenv("EDITOR_AI_TOKEN", "")
CLOUD_ENABLED = os.getenv("CLOUD_ENABLED", "false").lower() == "true"

app = FastAPI(title="EDITOR AI Backend", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])
executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="editor-ai")
JOBS: dict[str, dict[str, Any]] = {}
LOCK = threading.RLock()

class JobClip(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")
    path: str = Field(min_length=1, max_length=4096)

class JobRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: str = Field(default="Create a coherent professional rough cut", max_length=8000)
    clips: list[JobClip] = Field(min_length=1, max_length=60)
    ratio: str = "16:9"
    fps: int = Field(default=25, ge=24, le=30)
    target_seconds: float | None = Field(default=None, ge=1, le=600)
    remove_silence: bool = False
    split_scenes: bool = False
    captions: bool = False
    level_audio: bool = False
    cloud: bool = False

class ReviewRequest(BaseModel):
    snapshot: str = Field(min_length=2, max_length=2000000)
    preset: str = Field(min_length=1, max_length=4096)

class ApprovalRequest(ReviewRequest):
    confirmed: bool = True


def authenticate(authorization: str | None) -> None:
    if not TOKEN:
        raise HTTPException(500, "EDITOR_AI_TOKEN is not configured in backend/.env")
    if not authorization or not secrets.compare_digest(authorization, f"Bearer {TOKEN}"):
        raise HTTPException(401, "Invalid backend access token")


def job_or_404(job_id: str) -> dict[str, Any]:
    with LOCK:
        job = JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Editing job not found")
    return job


def update_job(job_id: str, **values: Any) -> None:
    with LOCK:
        if job_id in JOBS:
            JOBS[job_id].update(values)


def run_job(job_id: str, payload: JobRequest) -> None:
    update_job(job_id, state="PROCESSING", progress="Starting media analysis")
    try:
        request = engine.Request(
            prompt=payload.prompt,
            clips=[{"id": c.id, "path": c.path} for c in payload.clips],
            ratio=payload.ratio,
            fps=payload.fps,
            target_seconds=payload.target_seconds,
            remove_silence=payload.remove_silence,
            split_scenes=payload.split_scenes,
            captions=payload.captions,
            level_audio=payload.level_audio,
            cloud=bool(payload.cloud and CLOUD_ENABLED),
        )
        directory = WORK_ROOT / job_id
        result = engine.process(request, MEDIA_ROOTS, directory, update=lambda msg: update_job(job_id, progress=msg))
        update_job(job_id, state="READY", progress="Editing plan ready", plan=result, plan_file=str(directory / "edit-plan.json"))
    except Exception as exc:
        update_job(job_id, state="FAILED", progress="Editing job failed", error=f"{type(exc).__name__}: {exc}")


def ensure_export_path(job_id: str) -> Path:
    EXPORT_ROOT.mkdir(parents=True, exist_ok=True)
    target = (EXPORT_ROOT / f"EDITOR_AI_{job_id}.mp4").resolve()
    if not target.is_relative_to(EXPORT_ROOT):
        raise HTTPException(400, "Invalid export destination")
    return target


@app.get("/api/health")
def health(authorization: str | None = Header(default=None)):
    authenticate(authorization)
    return {"status": "online", "service": "EDITOR AI", "cloud_enabled": CLOUD_ENABLED,
            "freellm_base_url": os.getenv("CLOUD_BASE_URL", ""),
            "media_roots_configured": bool(MEDIA_ROOTS), "ffmpeg_available": shutil.which("ffmpeg") is not None,
            "ffprobe_available": shutil.which("ffprobe") is not None}


@app.get("/api/token")
def get_token():
    if not TOKEN:
        raise HTTPException(500, "EDITOR_AI_TOKEN is not configured in backend/.env")
    return {"token": TOKEN}

@app.post("/api/jobs")
def create_job(payload: JobRequest, authorization: str | None = Header(default=None)):
    authenticate(authorization)
    if not MEDIA_ROOTS:
        raise HTTPException(500, "Set EDITOR_AI_MEDIA_ROOTS in backend/.env to the folders containing source videos")
    if payload.ratio not in {"16:9", "9:16", "1:1", "4:5"}:
        raise HTTPException(422, "ratio must be 16:9, 9:16, 1:1, or 4:5")
    if payload.fps not in {24, 25, 30}:
        raise HTTPException(422, "fps must be 24, 25, or 30")
    job_id = uuid.uuid4().hex
    with LOCK:
        JOBS[job_id] = {"id": job_id, "state": "QUEUED", "progress": "Queued", "created_at": __import__("time").time(),
                        "plan": None, "error": None, "review": None, "approved": False,
                        "export_authorized": False, "export_output": None, "verification_error": None}
    executor.submit(run_job, job_id, payload)
    return Response(content=json.dumps({"id": job_id, "state": "QUEUED", "progress": "Editing job queued"}),
                    media_type="application/json", status_code=202)

@app.get("/api/jobs/{job_id}")
def get_job(job_id: str, authorization: str | None = Header(default=None)):
    authenticate(authorization)
    job = job_or_404(job_id)
    return {k: job.get(k) for k in ("id", "state", "progress", "error", "plan", "plan_file")}

@app.post("/api/jobs/{job_id}/review")
def review_job(job_id: str, payload: ReviewRequest, authorization: str | None = Header(default=None)):
    authenticate(authorization)
    job = job_or_404(job_id)
    if job["state"] != "READY":
        raise HTTPException(409, "Job must be READY before review")
    preset = Path(payload.preset)
    if preset.suffix.lower() != ".epr" or not preset.is_file():
        raise HTTPException(422, "Select a valid existing Premiere .epr export preset")
    with LOCK:
        job.update(review={"snapshot": payload.snapshot, "preset": str(preset.resolve())}, approved=False, export_authorized=False, export_output=None)
    return {"state": "REVIEW_READY", "approval_required": True}

@app.post("/api/jobs/{job_id}/reject")
def reject_job(job_id: str, authorization: str | None = Header(default=None)):
    authenticate(authorization)
    job = job_or_404(job_id)
    with LOCK:
        job.update(review=None, approved=False, export_authorized=False, export_output=None)
    return {"state": "REJECTED"}

@app.post("/api/jobs/{job_id}/approve")
def approve_job(job_id: str, payload: ApprovalRequest, authorization: str | None = Header(default=None)):
    authenticate(authorization)
    job = job_or_404(job_id)
    review = job.get("review")
    if not review or review != {"snapshot": payload.snapshot, "preset": str(Path(payload.preset).resolve())}:
        raise HTTPException(409, "Review does not match the current timeline and preset; review again")
    if payload.confirmed is not True:
        raise HTTPException(409, "Explicit user confirmation is required")
    with LOCK:
        job.update(approved=True, export_authorized=False, export_output=None)
    return {"state": "APPROVED"}

@app.post("/api/jobs/{job_id}/authorize-export")
def authorize_export(job_id: str, payload: ReviewRequest, authorization: str | None = Header(default=None)):
    authenticate(authorization)
    job = job_or_404(job_id)
    review = job.get("review")
    if not job.get("approved") or not review:
        raise HTTPException(409, "Export is locked until explicit approval")
    if job.get("export_authorized"):
        raise HTTPException(409, "Export already authorized")
    if review != {"snapshot": payload.snapshot, "preset": str(Path(payload.preset).resolve())}:
        raise HTTPException(409, "Timeline or preset changed after review")
    output = ensure_export_path(job_id)
    with LOCK:
        job.update(export_authorized=True, export_output=str(output), state="EXPORT_AUTHORIZED")
    return {"state": "EXPORT_AUTHORIZED", "output": str(output)}

@app.post("/api/jobs/{job_id}/export-failed")
def export_failed(job_id: str, authorization: str | None = Header(default=None)):
    authenticate(authorization)
    job = job_or_404(job_id)
    with LOCK:
        job.update(export_authorized=False, approved=False, state="EXPORT_FAILED", progress="Export marked failed")
    return {"state": "EXPORT_FAILED"}

@app.post("/api/jobs/{job_id}/verify-export")
def verify_export(job_id: str, authorization: str | None = Header(default=None)):
    authenticate(authorization)
    job = job_or_404(job_id)
    output = job.get("export_output")
    if not job.get("export_authorized") or not output:
        raise HTTPException(403, "No authorized export exists for this job")
    path = Path(output)
    if not path.is_file():
        return {"state": "EXPORTING", "progress": "Export file not found yet; wait for Premiere to finish", "output": str(path), "qc": None}
    try:
        cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration,format_name,size:stream=codec_type,codec_name,width,height", "-of", "json", str(path)]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=True)
        info = json.loads(proc.stdout)
        fmt = info.get("format", {})
        streams = info.get("streams", [])
        video = next((s for s in streams if s.get("codec_type") == "video"), None)
        if not video or float(fmt.get("duration", 0)) <= 0:
            raise ValueError("No valid video stream or duration")
        qc = {"duration_seconds": float(fmt["duration"]), "size_bytes": int(fmt.get("size", 0)),
              "format": fmt.get("format_name"), "video_codec": video.get("codec_name"),
              "width": video.get("width"), "height": video.get("height"), "has_audio": any(s.get("codec_type") == "audio" for s in streams)}
        update_job(job_id, state="COMPLETED", progress="Export verification passed", qc=qc)
        return {"state": "COMPLETED", "progress": "Export verification passed", "output": str(path), "qc": qc}
    except Exception as exc:
        update_job(job_id, state="FAILED", verification_error=f"{type(exc).__name__}: {exc}")
        return {"state": "FAILED", "progress": "Export verification failed", "output": str(path), "qc": None, "verification_error": f"{type(exc).__name__}: {exc}"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8765)

