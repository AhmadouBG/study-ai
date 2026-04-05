from dataclasses import dataclass
from typing import Union, List, Optional
from config.config import OCR_MODEL
import shared.ollama_client as ollama
from core.prompts import get_ocr_prompt

@dataclass
class OCRResult:
    text:         str
    word_count:   int
    has_formulas: bool
    has_schemas:  bool

def extract(image_source: Union[str, List[str]], custom_prompt: Optional[str] = None) -> OCRResult:
    """Sync — pour CLI et tests. Supporte une ou plusieurs images."""
    images = [image_source] if isinstance(image_source, str) else image_source
    prompt = custom_prompt or get_ocr_prompt(images)
    
    final_texts = []
    for i, img_b64 in enumerate(images, 1):
        text = ollama.generate(
            model       = OCR_MODEL,
            prompt      = prompt,
            image_b64   = img_b64,
            temperature = 0.0,
            max_tokens  = 1048,
            top_k       = 5,
            top_p       = 0.5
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
    prompt = custom_prompt or get_ocr_prompt(images)
    
    final_texts = []
    for i, img_b64 in enumerate(images, 1):
        text = await ollama.generate_async(
            model       = OCR_MODEL,
            prompt      = prompt,
            image_b64   = img_b64,
            temperature = 0.0,
            max_tokens  = 1024,
            top_k       = 5,
            top_p       = 0.5,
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