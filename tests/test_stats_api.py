# tests/test_stats_api.py
# Tests d'intégration pour api/routes/stats.py
# Utilise FastAPI TestClient — aucun MongoDB requis (routes testées sans DB).

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock

from shared.session import generate, validate


# ---------------------------------------------------------------------------
# App minimale pour les tests (sans warm-up Ollama ni MongoDB)
# ---------------------------------------------------------------------------

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import stats as stats_router

def make_test_app():
    app = FastAPI()
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
    app.include_router(stats_router.router)
    return app

@pytest.fixture
def client():
    app = make_test_app()
    with TestClient(app) as c:
        yield c


# ---------------------------------------------------------------------------
# POST /stats/session
# ---------------------------------------------------------------------------

class TestCreateSession:

    def test_returns_session_id(self, client):
        r = client.post("/stats/session")
        assert r.status_code == 200
        data = r.json()
        assert "session_id" in data

    def test_session_id_is_valid(self, client):
        r = client.post("/stats/session")
        sid = r.json()["session_id"]
        assert validate(sid), f"session_id invalide : {sid}"

    def test_two_sessions_are_different(self, client):
        s1 = client.post("/stats/session").json()["session_id"]
        s2 = client.post("/stats/session").json()["session_id"]
        assert s1 != s2

    def test_session_format(self, client):
        sid = client.post("/stats/session").json()["session_id"]
        parts = sid.rsplit(".", 1)
        assert len(parts) == 2
        raw, sig = parts
        assert len(raw) == 36   # UUID v4
        assert len(sig) == 16   # HMAC tronqué


# ---------------------------------------------------------------------------
# POST /stats/event
# ---------------------------------------------------------------------------

class TestTrackEvent:

    def test_valid_card_event(self, client):
        sid = client.post("/stats/session").json()["session_id"]

        with patch("api.routes.stats.get_db") as mock_db:
            mock_col = AsyncMock()
            mock_col.insert_one = AsyncMock(return_value=None)
            mock_db.return_value.events = mock_col

            r = client.post("/stats/event", json={
                "event_type": "card_created",
                "session_id": sid,
                "data": {
                    "card_id":     "card-001",
                    "note_type":   "science",
                    "n_concepts":  5,
                    "n_formulas":  2,
                    "elapsed_sec": 12.5,
                }
            })
        assert r.status_code == 200
        assert r.json()["ok"] is True

    def test_valid_quiz_event(self, client):
        sid = client.post("/stats/session").json()["session_id"]

        with patch("api.routes.stats.get_db") as mock_db:
            mock_col = AsyncMock()
            mock_col.insert_one = AsyncMock(return_value=None)
            mock_db.return_value.events = mock_col

            r = client.post("/stats/event", json={
                "event_type": "quiz_answered",
                "session_id": sid,
                "data": {
                    "question_idx":  0,
                    "question_text": "Qu'est-ce que l'entropie ?",
                    "category":      "definition",
                    "note_type":     "science",
                    "difficulty":    "medium",
                    "correct":       True,
                    "time_spent_ms": 4500,
                }
            })
        assert r.status_code == 200

    def test_invalid_session_rejected(self, client):
        r = client.post("/stats/event", json={
            "event_type": "card_created",
            "session_id": "fake-session-id",
            "data": {}
        })
        assert r.status_code == 400

    def test_missing_session_rejected(self, client):
        r = client.post("/stats/event", json={
            "event_type": "card_created",
            "data": {}
        })
        assert r.status_code == 400

    def test_unknown_event_type_rejected(self, client):
        sid = client.post("/stats/session").json()["session_id"]
        r = client.post("/stats/event", json={
            "event_type": "unknown_event",
            "session_id": sid,
            "data": {}
        })
        assert r.status_code == 400

    def test_all_valid_event_types(self, client):
        sid = client.post("/stats/session").json()["session_id"]
        valid_types = ["card_created", "quiz_answered", "flashcard_reviewed"]

        for evt in valid_types:
            with patch("api.routes.stats.get_db") as mock_db:
                mock_col = AsyncMock()
                mock_col.insert_one = AsyncMock(return_value=None)
                mock_db.return_value.events = mock_col

                r = client.post("/stats/event", json={
                    "event_type": evt,
                    "session_id": sid,
                    "data": {"card_id": "x", "note_type": "science", "known": True}
                })
            assert r.status_code == 200, f"Event type '{evt}' rejeté : {r.json()}"


# ---------------------------------------------------------------------------
# GET /stats/{session_id}
# ---------------------------------------------------------------------------

class TestGetStats:

    def _mock_stats(self):
        return {
            "session_id":        "test-sid",
            "cards_created":     5,
            "concepts_mastered": 12,
            "quiz_avg_score":    75.0,
            "avg_answer_ms":     4200,
            "time_saved_min":    225.0,
            "total_questions":   20,
            "correct_answers":   15,
            "weaknesses":        [],
            "computed_at":       "2024-01-01T00:00:00",
            "from_cache":        False,
        }

    def test_invalid_session_returns_400(self, client):
        r = client.get("/stats/invalid-session-id")
        assert r.status_code == 400

    def test_valid_session_returns_stats(self, client):
        sid = client.post("/stats/session").json()["session_id"]

        with patch("api.routes.stats.stats_cache.get", return_value=None), \
             patch("api.routes.stats.stats_cache.set"), \
             patch("api.routes.stats.calculator.compute_all", new=AsyncMock(return_value=type('S', (), {'to_dict': lambda self: self._mock_stats()})())):

            # Simplification : mock compute_all pour retourner un dict directement
            mock_result = type('R', (), {'to_dict': lambda self: {
                "session_id": sid, "cards_created": 3,
                "concepts_mastered": 7, "quiz_avg_score": 80.0,
                "avg_answer_ms": 3000, "time_saved_min": 135.0,
                "total_questions": 10, "correct_answers": 8,
                "weaknesses": [], "computed_at": "2024-01-01T00:00:00",
                "from_cache": False,
            }})()

            with patch("api.routes.stats.calculator.compute_all", new=AsyncMock(return_value=mock_result)), \
                 patch("api.routes.stats.get_db"):
                r = client.get(f"/stats/{sid}")

        assert r.status_code == 200
        data = r.json()
        assert "cards_created" in data or "from_cache" in data

    def test_cache_hit_returns_immediately(self, client):
        sid = client.post("/stats/session").json()["session_id"]
        cached = {"cards_created": 99, "from_cache": True}

        with patch("api.routes.stats.stats_cache.get", return_value=cached):
            r = client.get(f"/stats/{sid}")

        assert r.status_code == 200
        data = r.json()
        assert data.get("cards_created") == 99
        assert data.get("from_cache") is True


# ---------------------------------------------------------------------------
# Cache invalidation
# ---------------------------------------------------------------------------

class TestCacheInvalidation:

    def test_delete_cache_valid_session(self, client):
        sid = client.post("/stats/session").json()["session_id"]
        with patch("api.routes.stats.stats_cache.invalidate") as mock_inv:
            r = client.delete(f"/stats/{sid}/cache")
        assert r.status_code == 200
        assert r.json()["ok"] is True
        mock_inv.assert_called_once_with(sid)

    def test_delete_cache_invalid_session(self, client):
        r = client.delete("/stats/bad-session/cache")
        assert r.status_code == 400