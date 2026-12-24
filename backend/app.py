
import os
import json
import secrets
import subprocess
from pathlib import Path
from typing import Optional

import httpx

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()

app = FastAPI(
    title="EDITOR AI Backend",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

TOKEN = os.getenv("EDITOR_AI_TOKEN", "")

MEDIA_ROOTS = [
    Path(p.strip()).resolve()
    for p in os.getenv(
        "EDITOR_AI_MEDIA_ROOTS", ""
    ).split(";")
    if p.strip()
]

CLOUD_ENABLED = (
    os.getenv("CLOUD_ENABLED", "false").lower() == "true"
)

CLOUD_API_KEY = os.getenv("CLOUD_API_KEY", "")
CLOUD_BASE_URL = os.getenv(
    "CLOUD_BASE_URL", "https://api.openai.com/v1"
).rstrip("/")

CLOUD_MODEL = os.getenv("CLOUD_MODEL", "")


class Clip(BaseModel):
    id: str
    name: str
    path: str
    duration_seconds: float = Field(ge=0)


class PlanRequest(BaseModel):
    prompt: str = Field(min_length=5, max_length=10000)
    project_name: str = "Untitled"
    clips: list[Clip] = Field(min_length=1, max_length=300)


def authenticate(authorization: Optional[str]):
    if not TOKEN:
        raise HTTPException(
            status_code=500,
            detail="EDITOR_AI_TOKEN is not configured."
        )

    expected = f"Bearer {TOKEN}"

    if not authorization or not secrets.compare_digest(
        authorization, expected
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid backend access token."
        )


def validate_media_path(raw_path: str) -> Path:
    path = Path(raw_path).resolve()

    if not MEDIA_ROOTS:
        raise HTTPException(
            status_code=403,
            detail="Configure EDITOR_AI_MEDIA_ROOTS first."
        )

    allowed = False

    for root in MEDIA_ROOTS:
        try:
            path.relative_to(root)
            allowed = True
            break
        except ValueError:
            continue

    if not allowed:
        raise HTTPException(
            status_code=403,
            detail=f"Media path is outside allowed roots: {path}"
        )

    if not path.exists() or not path.is_file():
        raise HTTPException(
            status_code=404,
            detail=f"Media file not found: {path}"
        )

    return path


def probe_media(path: Path) -> dict:
    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries",
        "format=duration,format_name,size",
        "-of", "json",
        str(path)
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=30,
            check=True
        )

        data = json.loads(result.stdout)
        fmt = data.get("format", {})

        return {
            "duration_seconds": float(
                fmt.get("duration", 0)
            ),
            "format": fmt.get("format_name", ""),
            "size_bytes": int(fmt.get("size", 0))
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=500,
            detail="FFprobe is not installed or not in PATH."
        )

    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=408,
            detail=f"Media inspection timed out: {path.name}"
        )

    except Exception as error:
        raise HTTPException(
            status_code=422,
            detail=f"Unable to inspect {path.name}: {error}"
        )


async def cloud_order(prompt: str, clips: list[dict]) -> list[str]:
    if not CLOUD_ENABLED:
        return [clip["id"] for clip in clips]

    if not CLOUD_API_KEY or not CLOUD_MODEL:
        raise HTTPException(
            status_code=500,
            detail="Cloud AI is enabled but API key/model is missing."
        )

    system_prompt = """
You are a professional video editor.

Your task is to order a list of existing video clips
to create a coherent rough-cut sequence.

Return ONLY valid JSON in this format:

{
  "ordered_ids": ["0", "2", "1"],
  "reasoning": "Short explanation"
}

Rules:
- Only use IDs present in the supplied clip list.
- Include every supplied ID exactly once.
- Never create new clip IDs.
- Do not invent media.
- Do not return code or tool instructions.
- Respect the user's creative brief.
"""

    user_content = {
        "editing_prompt": prompt,
        "clips": clips
    }

    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(
            f"{CLOUD_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {CLOUD_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": CLOUD_MODEL,
                "temperature": 0.2,
                "response_format": {
                    "type": "json_object"
                },
                "messages": [
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": json.dumps(user_content)
                    }
                ]
            }
        )

        response.raise_for_status()
        data = response.json()

    content = data["choices"][0]["message"]["content"]
    result = json.loads(content)

    ordered_ids = result.get("ordered_ids")

    if not isinstance(ordered_ids, list):
        raise HTTPException(
            status_code=502,
            detail="Cloud AI returned an invalid edit plan."
        )

    expected = {clip["id"] for clip in clips}

    if (
        len(ordered_ids) != len(expected)
        or set(ordered_ids) != expected
        or len(set(ordered_ids)) != len(ordered_ids)
    ):
        raise HTTPException(
            status_code=502,
            detail="Cloud AI returned unknown or duplicate clip IDs."
        )

    return ordered_ids


@app.get("/api/health")
def health():
    return {
        "status": "online",
        "service": "EDITOR AI",
        "cloud_enabled": CLOUD_ENABLED,
        "media_roots_configured": bool(MEDIA_ROOTS)
    }


@app.post("/api/plan")
async def create_plan(
    request: PlanRequest,
    authorization: Optional[str] = Header(default=None)
):
    authenticate(authorization)

    clips = []

    for clip in request.clips:
        path = validate_media_path(clip.path)
        metadata = probe_media(path)

        clips.append({
            "id": clip.id,
            "name": clip.name,
            "duration_seconds": (
                metadata["duration_seconds"]
                or clip.duration_seconds
            ),
            "format": metadata["format"],
            "size_bytes": metadata["size_bytes"]
        })

    ordered_ids = await cloud_order(
        request.prompt,
        clips
    )

    clip_lookup = {
        clip["id"]: clip
        for clip in clips
    }

    ordered_clips = [
        clip_lookup[clip_id]
        for clip_id in ordered_ids
    ]

    total_duration = sum(
        clip["duration_seconds"]
        for clip in ordered_clips
    )

    return {
        "status": "plan_ready",
        "project_name": request.project_name,
        "editing_prompt": request.prompt,
        "ordered_ids": ordered_ids,
        "clips": ordered_clips,
        "total_duration_seconds": round(
            total_duration, 3
        ),
        "cloud_assisted": CLOUD_ENABLED,
        "editing_method": "full_clip_rough_cut",
        "limitations": [
            "This version assembles full source clips.",
            "It does not trim source in/out points.",
            "It does not remove silence inside clips.",
            "It does not generate captions or effects yet."
        ]
    }
