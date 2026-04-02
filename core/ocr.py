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


from typing import Union, List, Optional

def extract(image_source: Union[str, List[str]], custom_prompt: Optional[str] = None) -> OCRResult:
    """Sync — pour CLI et tests. Supporte une ou plusieurs images."""
    images = [image_source] if isinstance(image_source, str) else image_source
    
    final_texts = []
    for i, img_b64 in enumerate(images, 1):
        text = ollama.generate(
            model       = OCR_MODEL,
            prompt      = custom_prompt or PROMPT,
            image_b64   = img_b64,
            temperature = 0.3,
            max_tokens  = 2048,
        )
        if len(images) > 1:
            final_texts.append(f"[IMAGE {i}]\n{text}")
        else:
            final_texts.append(text)
            
    merged_text = "\n\n--- SEPARATEUR ---\n\n".join(final_texts)
    return _build_result(merged_text)


async def extract_async(image_source: Union[str, List[str]], custom_prompt: Optional[str] = None) -> OCRResult:
    """Async — pour FastAPI. Supporte une ou plusieurs images."""
    images = [image_source] if isinstance(image_source, str) else image_source
    
    final_texts = []
    for i, img_b64 in enumerate(images, 1):
        text = await ollama.generate_async(
            model       = OCR_MODEL,
            prompt      = custom_prompt or PROMPT,
            image_b64   = img_b64,
            temperature = 0.1,
            max_tokens  = 2048,
        )
        if len(images) > 1:
            final_texts.append(f"[IMAGE {i}]\n{text}")
        else:
            final_texts.append(text)
            
    merged_text = "\n\n--- SEPARATEUR ---\n\n".join(final_texts)
    return _build_result(merged_text)


def _build_result(text: str) -> OCRResult:
    return OCRResult(
        text         = text,
        word_count   = len(text.split()),
        has_formulas = any(s in text for s in ["=", "×", "∫", "Δ", "²", "±"]),
        has_schemas  = "[SCHEMA:" in text,
    )