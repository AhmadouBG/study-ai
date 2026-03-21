# core/stats/cache.py
# Cache des stats calculées.
# Actuellement : dict en mémoire (TTL manuel).
# Pour Redis : remplacer get/set/invalidate par redis.get/setex/delete.

import json
import time
from typing import Optional

TTL_SECONDS = 300   # 5 minutes

# { session_id: (timestamp, data_dict) }
_store: dict[str, tuple[float, dict]] = {}


def get(session_id: str) -> Optional[dict]:
    """Retourne les stats en cache si elles sont encore fraîches."""
    entry = _store.get(session_id)
    if not entry:
        return None
    ts, data = entry
    if time.time() - ts > TTL_SECONDS:
        del _store[session_id]
        return None
    return data


def set(session_id: str, data: dict) -> None:
    """Met en cache les stats pour TTL_SECONDS."""
    _store[session_id] = (time.time(), data)


def invalidate(session_id: str) -> None:
    """
    Supprime le cache d'un session.
    Appelé à chaque nouvel event — force le recalcul au prochain GET /stats.
    """
    _store.pop(session_id, None)


def clear_all() -> None:
    _store.clear()


# ---------------------------------------------------------------------------
# Remplacement Redis (pour plus tard)
# ---------------------------------------------------------------------------
#
# import redis.asyncio as redis
# r = redis.from_url("redis://localhost")
#
# async def get(session_id):
#     raw = await r.get(f"stats:{session_id}")
#     return json.loads(raw) if raw else None
#
# async def set(session_id, data):
#     await r.setex(f"stats:{session_id}", TTL_SECONDS, json.dumps(data))
#
# async def invalidate(session_id):
#     await r.delete(f"stats:{session_id}")