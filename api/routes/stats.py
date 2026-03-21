# api/routes/stats.py
# Routes du module stats :
#   POST /stats/session          → crée un nouveau session_id
#   POST /stats/event            → enregistre un événement
#   GET  /stats/{session_id}     → retourne les métriques calculées
#   GET  /stats/{session_id}/weaknesses → points faibles uniquement

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from shared.session import generate, validate
from shared.models_stats import Event, EventType
from core.stats import calculator, cache as stats_cache
from core.stats.db import get_db

router = APIRouter(prefix="/stats", tags=["stats"])


# ---------------------------------------------------------------------------
# Schemas Pydantic
# ---------------------------------------------------------------------------

class EventPayload(BaseModel):
    event_type: str
    data:       dict
    session_id: Optional[str] = None


class SessionResponse(BaseModel):
    session_id: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _require_session(session_id: str) -> str:
    """Valide le session_id ou lève une 400."""
    if not validate(session_id):
        raise HTTPException(
            status_code=400,
            detail="session_id invalide ou expiré. Appelez POST /stats/session pour en obtenir un nouveau.",
        )
    return session_id


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post(
    "/session",
    response_model=SessionResponse,
    summary="Crée un nouveau session_id",
    description=(
        "À appeler au premier lancement du frontend. "
        "Retourne un session_id signé à stocker dans localStorage. "
        "Pas de table utilisateur — identification anonyme."
    ),
)
async def create_session():
    return {"session_id": generate()}


@router.post(
    "/event",
    summary="Enregistre un événement utilisateur",
    description=(
        "Reçoit un event (card_created, quiz_answered, flashcard_reviewed) "
        "et l'insère dans MongoDB. Invalide le cache stats du session."
    ),
)
async def track_event(payload: EventPayload):
    sid = payload.session_id
    if not sid or not validate(sid):
        raise HTTPException(400, "session_id manquant ou invalide")

    if payload.event_type not in [e.value for e in EventType]:
        raise HTTPException(
            400,
            f"event_type inconnu: '{payload.event_type}'. "
            f"Valeurs acceptées: {[e.value for e in EventType]}"
        )

    db    = get_db()
    event = Event(
        session_id = sid,
        event_type = payload.event_type,
        payload    = payload.data,
        timestamp  = datetime.utcnow(),
    )
    await db.events.insert_one(event.to_doc())

    # Invalider le cache — le prochain GET /stats recalculera
    stats_cache.invalidate(sid)

    return {"ok": True, "event_type": payload.event_type}


@router.get(
    "/{session_id}",
    summary="Retourne toutes les métriques",
    description=(
        "Calcul hybride : "
        "1. Cherche dans le cache (5min TTL). "
        "2. Si miss → MongoDB aggregation pipeline. "
        "3. Met en cache le résultat."
    ),
)
async def get_stats(session_id: str):
    _require_session(session_id)

    # ── 1. Cache hit ──────────────────────────────────────────────────
    cached = stats_cache.get(session_id)
    if cached:
        return {**cached, "from_cache": True}

    # ── 2. Cache miss → calcul MongoDB ───────────────────────────────
    db     = get_db()
    result = await calculator.compute_all(db, session_id)
    data   = result.to_dict()

    # ── 3. Mise en cache ──────────────────────────────────────────────
    stats_cache.set(session_id, data)

    return data


@router.get(
    "/{session_id}/weaknesses",
    summary="Points faibles uniquement",
    description="Retourne les catégories avec taux d'erreur >40% sur les 100 dernières réponses.",
)
async def get_weaknesses(session_id: str):
    _require_session(session_id)
    db         = get_db()
    weaknesses = await calculator._detect_weaknesses(db, session_id)
    return {
        "session_id": session_id,
        "weaknesses": [
            {
                "category":   w.category,
                "note_type":  w.note_type,
                "difficulty": w.difficulty,
                "error_rate": w.error_rate,
                "total_seen": w.total_seen,
                "severity":   w.severity,
                "slow":       w.slow,
                "tip":        w.tip,
            }
            for w in weaknesses
        ],
    }


@router.delete(
    "/{session_id}/cache",
    summary="Invalide le cache d'un session",
    description="Force le recalcul au prochain GET /stats. Utile pour les tests.",
)
async def invalidate_cache(session_id: str):
    _require_session(session_id)
    stats_cache.invalidate(session_id)
    return {"ok": True, "invalidated": session_id}