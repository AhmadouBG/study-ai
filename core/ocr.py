# core/ocr.py
# Étape 2 — Extraction multimodale avec Qwen2.5-VL

from dataclasses import dataclass
from typing import Optional

from config.config import OCR_MODEL
import shared.ollama_client as ollama
from core.prompts import ocr_prompts

PROMPT = ocr_prompts 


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
        temperature = 0.1,
        max_tokens  = 2048,
    )
    return _build_result(text)


def _build_result(text: str) -> OCRResult:
    return OCRResult(
        text         = text,
        word_count   = len(text.split()),
        has_formulas = any(s in text for s in ["=", "×", "∫", "Δ", "²", "±"]),
        has_schemas  = "[SCHEMA:" in text,
    )