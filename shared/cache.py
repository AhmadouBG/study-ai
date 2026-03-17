# shared/cache.py
# Cache MD5(image_bytes) → StudyCard dict
#
# Actuellement : dict en RAM (simple, sans dépendance)
# Pour passer à Redis plus tard, seul ce fichier change —
# api/ et core/ continuent d'appeler get/set sans modification.

import hashlib
from typing import Optional

# ---------------------------------------------------------------------------
# Store (remplacer par redis.Redis() pour la production)
# ---------------------------------------------------------------------------
_store: dict[str, dict] = {}


def make_key(image_bytes: bytes) -> str:
    """Hash MD5 de l'image — clé de cache stable et rapide."""
    return hashlib.md5(image_bytes).hexdigest()


def get(key: str) -> Optional[dict]:
    return _store.get(key)


def set(key: str, value: dict) -> None:
    _store[key] = value


def delete(key: str) -> None:
    _store.pop(key, None)


def clear() -> None:
    _store.clear()


def stats() -> dict:
    return {"size": len(_store), "keys": list(_store.keys())}