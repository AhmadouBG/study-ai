# api/deps.py
# Dépendances FastAPI — état partagé entre les routes.
#
# Pourquoi ce fichier ?
# FastAPI utilise l'injection de dépendances pour partager des ressources
# (stores, connexions DB, config) sans variables globales dans chaque route.
# Ici on expose le job store et le cache comme dépendances injectables.

import uuid
from shared.models import Job, JobStatus
from shared import cache as _cache_module


# ---------------------------------------------------------------------------
# Job store — dict en RAM (remplacer par Redis en production)
# ---------------------------------------------------------------------------

_jobs: dict[str, Job] = {}


def create_job() -> Job:
    job = Job(id=str(uuid.uuid4()))
    _jobs[job.id] = job
    return job


def get_job(job_id: str) -> Job | None:
    return _jobs.get(job_id)


def update_job(job_id: str, **kwargs) -> None:
    job = _jobs.get(job_id)
    if not job:
        return
    for k, v in kwargs.items():
        if hasattr(job, k):
            setattr(job, k, v)


def all_jobs() -> dict[str, Job]:
    return _jobs


# ---------------------------------------------------------------------------
# Cache — délègue à shared/cache.py
# ---------------------------------------------------------------------------

def cache_get(key: str) -> dict | None:
    return _cache_module.get(key)


def cache_set(key: str, value: dict) -> None:
    _cache_module.set(key, value)


def cache_clear() -> None:
    _cache_module.clear()


def cache_stats() -> dict:
    return _cache_module.stats()