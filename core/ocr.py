# core/ocr.py
# Étape 2 — Extraction multimodale avec Qwen2.5-VL

from dataclasses import dataclass
from typing import Optional

from shared.config import OCR_MODEL
import shared.ollama_client as ollama

PROMPT = """You are an expert OCR assistant for student notes.

Analyze this image and extract ALL content:

TEXT EXTRACTION:
- Extract every word, number, and symbol exactly as written
- Preserve the original language (French, English, etc.)
- Keep original line breaks and paragraph structure
- Maintain indentation to reflect hierarchy (titles > subtitles > content)

SPECIAL CONTENT:
- Mathematical / scientific formulas: preserve all symbols (=, ×, ÷, ±, ², ₂, ∫, Δ)
- Arrows and relationships: represent as → or ←
- Underlined or circled words: mark as [IMPORTANT: word]
- Tables: preserve structure using | separators
- Diagrams or schemas: describe as [SCHEMA: description]

Return ONLY the extracted content. No introduction, no commentary."""


@dataclass
class OCRResult:
    text:         str
    word_count:   int
    has_formulas: bool
    has_schemas:  bool


def extract(image_b64: str, custom_prompt: Optional[str] = None) -> OCRResult:
    """Sync — pour CLI et tests."""
    text = ollama.generate(
        model       = OCR_MODEL,
        prompt      = custom_prompt or PROMPT,
        image_b64   = image_b64,
        temperature = 0.05,
        max_tokens  = 1024,
    )
    return _build_result(text)


async def extract_async(image_b64: str, custom_prompt: Optional[str] = None) -> OCRResult:
    """Async — pour FastAPI."""
    text = await ollama.generate_async(
        model       = OCR_MODEL,
        prompt      = custom_prompt or PROMPT,
        image_b64   = image_b64,
        temperature = 0.05,
        max_tokens  = 1024,
    )
    return _build_result(text)


def _build_result(text: str) -> OCRResult:
    return OCRResult(
        text         = text,
        word_count   = len(text.split()),
        has_formulas = any(s in text for s in ["=", "×", "∫", "Δ", "²", "±"]),
        has_schemas  = "[SCHEMA:" in text,
    )