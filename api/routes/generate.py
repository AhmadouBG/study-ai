# api/routes/generate.py
# Route POST /generate — lance le pipeline en background et retourne un job_id

import asyncio

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from typing import Optional

from shared import cache as cache_module
from shared.config import OCR_MODEL, LLM_MODEL
from api import deps
from api.schemas import JobResponse
from core.pipeline import run_async
from shared.models import JobStatus

router = APIRouter(tags=["generation"])

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp", "image/bmp"}


@router.post(
    "/generate",
    response_model = JobResponse,
    summary        = "Lance la génération — retourne un job_id immédiatement",
    description    = (
        "Upload une image de notes. Retourne un `job_id` en < 100ms. "
        "Suivre la progression via `GET /stream/{job_id}`."
    ),
)
async def generate(
    image:     UploadFile        = File(...),
    n_cards:   int               = Form(10),
    n_quiz:    int               = Form(5),
    note_type: Optional[str]     = Form(None),
):
    # ── Validation ────────────────────────────────────────────────────
    if image.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code = 415,
            detail      = f"Format non supporté : {image.content_type}. "
                          f"Acceptés : {', '.join(ALLOWED_CONTENT_TYPES)}"
        )

    img_bytes = await image.read()
    if len(img_bytes) == 0:
        raise HTTPException(400, "Image vide")
    if len(img_bytes) > 20 * 1024 * 1024:
        raise HTTPException(413, "Image trop grande (max 20 MB)")

    # ── Cache check ───────────────────────────────────────────────────
    # Si la même image a déjà été traitée, on crée un job qui se termine
    # immédiatement avec le résultat en cache.
    cache_key    = cache_module.make_key(img_bytes)
    cached_result = deps.cache_get(cache_key)

    job = deps.create_job()

    if cached_result:
        job.status     = JobStatus.DONE
        job.pct        = 100
        job.step       = "cache_hit"
        job.detail     = "Résultat trouvé en cache"
        job.result     = cached_result
        job.from_cache = True
        job.elapsed    = 0.0
        return JobResponse(job_id=job.id, status="done")

    # ── Lancement du pipeline en arrière-plan ─────────────────────────
    asyncio.create_task(
        _run_and_store(job.id, img_bytes, cache_key, n_cards, n_quiz, note_type)
    )

    return JobResponse(job_id=job.id, status="pending")


# ---------------------------------------------------------------------------
# Background task
# ---------------------------------------------------------------------------

async def _run_and_store(
    job_id:    str,
    img_bytes: bytes,
    cache_key: str,
    n_cards:   int,
    n_quiz:    int,
    note_type: Optional[str],
) -> None:
    """Exécute le pipeline et met à jour le job à chaque étape."""

    def on_progress(step: str, pct: int, detail: str = ""):
        deps.update_job(job_id,
                        status = JobStatus.RUNNING,
                        step   = step,
                        pct    = pct,
                        detail = detail)

    try:
        deps.update_job(job_id, status=JobStatus.RUNNING)

        card = await run_async(
            image_bytes    = img_bytes,
            n_cards        = n_cards,
            n_quiz         = n_quiz,
            note_type      = note_type,
            on_progress    = on_progress,
        )

        result = card.to_dict()
        deps.cache_set(cache_key, result)

        deps.update_job(job_id,
                        status     = JobStatus.DONE,
                        pct        = 100,
                        step       = "done",
                        result     = result,
                        elapsed    = card.elapsed_sec,
                        from_cache = False)

    except Exception as exc:
        deps.update_job(job_id,
                        status = JobStatus.ERROR,
                        error  = str(exc),
                        pct    = 0)
        raise