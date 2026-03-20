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
# key → string (MD5 hash)

# value → StudyCard (dict)

def make_key(image_bytes: bytes) -> str:
    """Hash MD5 de l'image — clé de cache stable et rapide.convert image to hash"""
    return hashlib.md5(image_bytes).hexdigest()

# méthodes d'accès au cache — get/set/delete/clear/stats
def get(key: str) -> Optional[dict]:
    return _store.get(key)

# set un résultat dans le cache— key = hash de l'image, value = dict sérialisé du StudyCard
def set(key: str, value: dict) -> None:
    _store[key] = value

# delete une entrée du cache
def delete(key: str) -> None:
    _store.pop(key, None)

# clear tout le cache
def clear() -> None:
    _store.clear()

# stats du cache (nombre d'entrées, clés, etc.)
def stats() -> dict:
    return {"size": len(_store), "keys": list(_store.keys())}