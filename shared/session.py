# shared/session.py
# Identification sans table utilisateur.
# Le session_id est un UUID signé (HMAC-SHA256) — non-forgeable sans la clé secrète.
# Stocké dans localStorage côté client, envoyé dans le header X-Session-ID.

import uuid
import hmac
import hashlib
import os

SECRET = os.getenv("SESSION_SECRET", "studyai-dev-secret-change-in-prod")


def generate() -> str:
    """
    Génère un session_id de la forme : {uuid}.{signature}
    La signature empêche les clients de forger un ID arbitraire.
    """
    raw = str(uuid.uuid4())
    sig = _sign(raw)
    return f"{raw}.{sig}"


def validate(session_id: str) -> bool:
    """Vérifie que le session_id a bien été émis par ce serveur."""
    if not session_id or "." not in session_id:
        return False
    parts = session_id.rsplit(".", 1)
    if len(parts) != 2:
        return False
    raw, sig = parts
    return hmac.compare_digest(sig, _sign(raw))


def _sign(raw: str) -> str:
    return hmac.new(
        SECRET.encode(), raw.encode(), hashlib.sha256
    ).hexdigest()[:16]