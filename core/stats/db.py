# core/stats/db.py
# Connexion MongoDB et création des index pour le module stats.
# Utilise motor (driver async) — même pattern que le reste du projet.

import motor.motor_asyncio
from shared.config import MONGO_URI, MONGO_DB

_client: motor.motor_asyncio.AsyncIOMotorClient = None


def get_client() -> motor.motor_asyncio.AsyncIOMotorClient:
    global _client
    if _client is None:
        _client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_URI)
    return _client


def get_db():
    return get_client()[MONGO_DB]


async def setup_indexes():
    """
    Crée les index nécessaires au démarrage de l'app.
    Idempotent — safe à appeler plusieurs fois.
    """
    db = get_db()

    # ── Collection events ────────────────────────────────────────────
    # Index principal pour les aggregations par session
    await db.events.create_index(
        [("session_id", 1), ("event_type", 1), ("timestamp", -1)],
        name="session_type_time",
    )

    # TTL : suppression automatique après 30 jours
    await db.events.create_index(
        [("timestamp", 1)],
        expireAfterSeconds=30 * 24 * 3600,
        name="ttl_30days",
    )

    # ── Collection stats_snapshots ───────────────────────────────────
    await db.stats_snapshots.create_index(
        [("session_id", 1), ("computed_at", -1)],
        name="session_snapshot",
    )

    print("✅ MongoDB indexes créés (stats module)")