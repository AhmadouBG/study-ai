# tests/test_api.py
# Tests d'intégration de api/ — utilise TestClient de FastAPI.
# Le pipeline est mocké : on teste que les routes HTTP fonctionnent
# correctement sans avoir besoin d'Ollama.

import io
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from api.app import create_app
from shared.models import JobStatus, StudyCard, KnowledgeStructure

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def client():
    app = create_app()
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def sample_image_bytes() -> bytes:
    """Image JPEG minimale valide pour les tests."""
    buf = io.BytesIO()
    Image.new("RGB", (100, 100), color=(200, 200, 200)).save(buf, format="JPEG")
    return buf.getvalue()


@pytest.fixture
def mock_study_card() -> StudyCard:
    return StudyCard(
        knowledge = KnowledgeStructure(
            title        = "Test cours",
            summary      = "Résumé test",
            note_type    = "science",
            key_concepts = ["Concept A"],
            definitions  = {"terme": "définition"},
            formulas     = ["F = ma"],
        ),
        flashcards  = [],
        quiz        = [],
        elapsed_sec = 1.0,
    )


# ---------------------------------------------------------------------------
# POST /generate
# ---------------------------------------------------------------------------

class TestGenerate:

    def test_returns_job_id(self, client, sample_image_bytes, mock_study_card):
        with patch("api.routes.generate.run_async",
                   new=AsyncMock(return_value=mock_study_card)):
            r = client.post("/generate",
                            files={"image": ("test.jpg", sample_image_bytes, "image/jpeg")},
                            data={"n_cards": "5", "n_quiz": "3"})
        assert r.status_code == 200
        assert "job_id" in r.json()

    def test_rejects_empty_image(self, client):
        r = client.post("/generate",
                        files={"image": ("test.jpg", b"", "image/jpeg")})
        assert r.status_code == 400

    def test_rejects_unsupported_format(self, client, sample_image_bytes):
        r = client.post("/generate",
                        files={"image": ("test.pdf", sample_image_bytes, "application/pdf")})
        assert r.status_code == 415

    def test_cache_hit_returns_done_immediately(self, client, sample_image_bytes, mock_study_card):
        from shared import cache
        from shared.cache import make_key
        cache.clear()
        key = make_key(sample_image_bytes)
        cache.set(key, mock_study_card.to_dict())

        r = client.post("/generate",
                        files={"image": ("test.jpg", sample_image_bytes, "image/jpeg")})
        assert r.status_code == 200
        assert r.json()["status"] == "done"
        cache.clear()


# ---------------------------------------------------------------------------
# GET /result/{job_id}
# ---------------------------------------------------------------------------

class TestResult:

    def test_unknown_job_returns_404(self, client):
        r = client.get("/result/nonexistent-id")
        assert r.status_code == 404

    def test_pending_job_returns_status(self, client, sample_image_bytes, mock_study_card):
        with patch("api.routes.generate.run_async",
                   new=AsyncMock(return_value=mock_study_card)):
            post = client.post(
                "/generate",
                files={"image": ("test.jpg", sample_image_bytes, "image/jpeg")},
            )
        job_id = post.json()["job_id"]
        r = client.get(f"/result/{job_id}")
        # Le job peut être pending ou done selon la vitesse d'exécution
        assert r.status_code in (200, 200)
        assert "status" in r.json() or "title" in r.json()


# ---------------------------------------------------------------------------
# GET /health
# ---------------------------------------------------------------------------

class TestHealth:

    def test_health_degraded_when_ollama_down(self, client):
        with patch("api.routes.jobs.httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=Exception("connection refused")
            )
            r = client.get("/health")
        assert r.status_code == 200
        data = r.json()
        assert data["ollama"] == "down"
        assert data["status"] == "degraded"


# ---------------------------------------------------------------------------
# GET /cache/stats + DELETE /cache
# ---------------------------------------------------------------------------

class TestCache:

    def test_stats_returns_counts(self, client):
        r = client.get("/cache/stats")
        assert r.status_code == 200
        assert "cached_items" in r.json()

    def test_clear_returns_cleared(self, client):
        r = client.delete("/cache")
        assert r.status_code == 200
        assert r.json()["cleared"] is True