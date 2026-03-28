# api/schemas.py
# Modèles Pydantic pour la validation des requêtes et réponses HTTP.
# Séparé de shared/models.py (dataclasses domaine) pour ne pas
# coupler la logique ML aux contraintes HTTP.

from typing import Optional
from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    """Paramètres du formulaire multipart POST /generate."""
    #n_cards:   int           = Field(10,  ge=1,  le=30,  description="Nombre de flashcards")
    n_quiz:    int           = Field(5,   ge=1,  le=20,  description="Nombre de questions")
    note_type: Optional[str] = Field(None, description="science|math|history|language|law|generic")


class JobResponse(BaseModel):
    """Réponse immédiate après POST /generate."""
    job_id: str
    status: str = "pending"


class ProgressEvent(BaseModel):
    """Format d'un event SSE."""
    job_id:     str
    status:     str
    step:       str
    pct:        int
    detail:     str     = ""
    result:     Optional[dict] = None
    elapsed:    Optional[float] = None
    from_cache: Optional[bool]  = None
    error:      Optional[str]   = None


class CacheStats(BaseModel):
    cached_items: int
    active_jobs:  int
    keys:         list[str]


class HealthResponse(BaseModel):
    status:    str
    ollama:    str
    models:    list[str]  = []
    ocr_ready: bool       = False
    llm_ready: bool       = False
    error:     Optional[str] = None