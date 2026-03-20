# api/routes/jobs.py
# Routes de suivi des jobs, healthcheck, et gestion du cache

import asyncio
import json

import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from typing import AsyncGenerator

from shared.config import OLLAMA_URL, OCR_MODEL, LLM_MODEL
from shared.models import JobStatus
from api import deps
from api.schemas import CacheStats, HealthResponse

router = APIRouter(tags=["jobs"])


# ---------------------------------------------------------------------------
# SSE stream — progression en temps réel
# ---------------------------------------------------------------------------

@router.get(
    "/stream/{job_id}",
    summary     = "SSE — progression en temps réel",
    description = (
        "Retourne un flux Server-Sent Events. Chaque event est un JSON "
        "avec `pct` (0-100), `step`, `status`. "
        "Le dernier event (pct=100) contient le `result` complet.\n\n"
        "```js\n"
        "const es = new EventSource(`/stream/${jobId}`)\n"
        "es.onmessage = e => {\n"
        "  const d = JSON.parse(e.data)\n"
        "  if (d.status === 'done') showResult(d.result)\n"
        "}\n"
        "```"
    ),
)
async def stream(job_id: str):
    if not deps.get_job(job_id):
        raise HTTPException(404, f"Job '{job_id}' introuvable")

    return StreamingResponse(
        _sse_generator(job_id),
        media_type = "text/event-stream",
        headers    = {
            "Cache-Control":    "no-cache",
            "X-Accel-Buffering": "no",   # désactive le buffering nginx
        },
    )


async def _sse_generator(job_id: str) -> AsyncGenerator[str, None]:
    last_pct = -1
    while True:
        # On récupère le job à chaque itération pour avoir les mises à jour en temps réel
        job = deps.get_job(job_id)
        if not job:
            break

        if job.pct != last_pct:
            payload = json.dumps(job.to_progress_event(), ensure_ascii=False)
            yield f"data: {payload}\n\n"
            last_pct = job.pct

        if job.status in (JobStatus.DONE, JobStatus.ERROR):
            break

        await asyncio.sleep(0.5)


# -------------------------------------------------------------------------------------------
# Polling alternatif — pour clients sans support SSE.PUll Updates manually instead of live stream.
# -------------------------------------------------------------------------------------------

@router.get(
    "/result/{job_id}",
    summary = "Résultat final (polling alternatif aux SSE)",
)
async def get_result(job_id: str):
    job = deps.get_job(job_id)
    if not job:
        raise HTTPException(404, f"Job '{job_id}' introuvable")
    if job.status == JobStatus.ERROR:
        raise HTTPException(500, job.error or "Erreur inconnue")
    if job.status != JobStatus.DONE:
        return {"status": job.status, "pct": job.pct, "step": job.step}
    return job.result


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------

@router.get("/cache/stats", response_model=CacheStats, tags=["cache"])
async def cache_stats():
    s = deps.cache_stats()
    active = sum(1 for j in deps.all_jobs().values()
                 if j.status == JobStatus.RUNNING)
    return CacheStats(
        cached_items = s["size"],
        active_jobs  = active,
        keys         = s["keys"],
    )


@router.delete("/cache", tags=["cache"], summary="Vide le cache")
async def clear_cache():
    deps.cache_clear()
    return {"cleared": True}


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@router.get("/health", response_model=HealthResponse, tags=["monitoring"])
async def health():
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f"{OLLAMA_URL}/api/tags")
            models = [m["name"] for m in r.json().get("models", [])]
        return HealthResponse(
            status    = "ok",
            ollama    = "up",
            models    = models,
            ocr_ready = OCR_MODEL in models,
            llm_ready = LLM_MODEL in models,
        )
    except Exception as exc:
        return HealthResponse(
            status = "degraded",
            ollama = "down",
            error  = str(exc),
        )