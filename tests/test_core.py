# tests/test_core.py
# Tests unitaires de core/ — aucun serveur, aucun Ollama requis.
# On mock ollama_client pour tester la logique pure.

from unittest.mock import AsyncMock, patch
import pytest

from shared.models import KnowledgeStructure
from core import cleaning, preprocessing


# ---------------------------------------------------------------------------
# core/cleaning.py
# ---------------------------------------------------------------------------

class TestCleaning:

    def test_removes_double_pipes(self):
        result = cleaning.clean("texte || artefact")
        assert "||" not in result.text

    def test_collapses_multiple_spaces(self):
        result = cleaning.clean("mot1    mot2")
        assert "    " not in result.text
        assert "mot1 mot2" in result.text

    def test_rejoins_hyphenated_words(self):
        result = cleaning.clean("car-\ndiaque")
        assert "cardiaque" in result.text

    def test_normalises_punctuation(self):
        result = cleaning.clean("bonjour ,monde .")
        assert "bonjour," in result.text

    def test_no_changes_on_clean_text(self):
        text = "Le débit cardiaque Q = FC × VES"
        result = cleaning.clean(text)
        assert result.text == text
        assert result.corrections == []

    def test_needs_semantic_clean_short(self):
        assert cleaning.needs_semantic("ok") is False

    def test_needs_semantic_clean_many_short_words(self):
        # Simule un texte plein d'artefacts OCR (caractères isolés)
        noisy = " ".join(list("abcdefghijklmnopqrstuvwxyz") * 4)
        assert cleaning.needs_semantic(noisy) is True


# ---------------------------------------------------------------------------
# core/preprocessing.py — test sans image réelle
# ---------------------------------------------------------------------------

class TestPreprocessing:

    def test_from_bytes_invalid_raises(self):
        with pytest.raises(Exception):
            preprocessing.from_bytes(b"not_an_image")

    def test_from_path_missing_raises(self):
        with pytest.raises(FileNotFoundError):
            preprocessing.from_path("nonexistent.jpg")

    def test_from_path_bad_format_raises(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("hello")
        with pytest.raises(ValueError, match="Format non supporté"):
            preprocessing.from_path(str(f))


# ---------------------------------------------------------------------------
# core/structuring.py — mock ollama
# ---------------------------------------------------------------------------

MOCK_STRUCTURE_JSON = """{
  "title": "Le débit cardiaque",
  "summary": "Le débit cardiaque est le volume de sang éjecté par le cœur par minute.",
  "key_concepts": ["Débit cardiaque — volume/min"],
  "definitions": {"FC": "Fréquence cardiaque"},
  "formulas": ["Q = FC × VES"],
  "examples": [],
  "connections": ["Augmentation FC → augmentation Q"]
}"""

class TestStructuring:

    @pytest.mark.asyncio
    async def test_structure_async_parses_correctly(self):
        with patch("shared.ollama_client.generate_async",
                   new=AsyncMock(return_value=MOCK_STRUCTURE_JSON)):
            from core import structuring
            result = await structuring.structure_async(
                "Q = FC × VES", note_type="science"
            )
        assert result.title == "Le débit cardiaque"
        assert result.note_type == "science"
        assert "Q = FC × VES" in result.formulas
        assert "FC" in result.definitions

    @pytest.mark.asyncio
    async def test_detect_type_returns_valid_type(self):
        with patch("shared.ollama_client.generate_async",
                   new=AsyncMock(return_value="science")):
            from core import structuring
            t = await structuring.detect_type_async("formule chimique")
        assert t == "science"

    @pytest.mark.asyncio
    async def test_detect_type_falls_back_to_generic(self):
        with patch("shared.ollama_client.generate_async",
                   new=AsyncMock(return_value="unknown_type")):
            from core import structuring
            t = await structuring.detect_type_async("texte quelconque")
        assert t == "generic"


# ---------------------------------------------------------------------------
# shared/cache.py
# ---------------------------------------------------------------------------

class TestCache:

    def test_set_and_get(self):
        from shared import cache
        cache.clear()
        cache.set("key1", {"data": 42})
        assert cache.get("key1") == {"data": 42}

    def test_get_missing_returns_none(self):
        from shared import cache
        cache.clear()
        assert cache.get("nonexistent") is None

    def test_make_key_deterministic(self):
        from shared import cache
        b = b"image bytes"
        assert cache.make_key(b) == cache.make_key(b)

    def test_make_key_different_for_different_bytes(self):
        from shared import cache
        assert cache.make_key(b"image1") != cache.make_key(b"image2")

    def test_clear_empties_store(self):
        from shared import cache
        cache.set("x", {})
        cache.clear()
        assert cache.stats()["size"] == 0