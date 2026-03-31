# core/preprocessing.py
# Étape 1 — Préparation de l'image avant envoi au VLM

import base64
import io
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageEnhance

from config.config import MAX_IMAGE_PX

SUPPORTED = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}


@dataclass
class ProcessedImage:
    base64_data:   str
    original_path: str
    original_size: tuple[int, int]
    final_size:    tuple[int, int]
    was_resized:   bool


def from_path(image_path: str, enhance: bool = True) -> ProcessedImage:
    """Charge une image depuis le disque, la prépare et retourne le base64."""
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image introuvable : {path.resolve()}")
    if path.suffix.lower() not in SUPPORTED:
        raise ValueError(f"Format non supporté : '{path.suffix}'")

    with Image.open(path) as img:
        original_size = img.size
        img = _prepare(img, enhance)
        b64 = _encode(img)

    return ProcessedImage(
        base64_data   = b64,
        original_path = str(path.resolve()),
        original_size = original_size,
        final_size    = img.size if not isinstance(img, str) else original_size,
        was_resized   = max(original_size) > MAX_IMAGE_PX,
    )


def from_bytes(image_bytes: bytes, enhance: bool = True) -> ProcessedImage:
    """Charge une image depuis des bytes (upload HTTP)."""
    with Image.open(io.BytesIO(image_bytes)) as img:
        original_size = img.size
        img = _prepare(img, enhance)
        b64 = _encode(img)

    return ProcessedImage(
        base64_data   = b64,
        original_path = "<upload>",
        original_size = original_size,
        final_size    = img.size,
        was_resized   = max(original_size) > MAX_IMAGE_PX,
    )


def _prepare(img: Image.Image, enhance: bool) -> Image.Image:
    if img.mode != "RGB":
        img = img.convert("RGB")
    if max(img.size) > MAX_IMAGE_PX:
        img.thumbnail((MAX_IMAGE_PX, MAX_IMAGE_PX), Image.Resampling.LANCZOS)
    if enhance:
        img = ImageEnhance.Contrast(img).enhance(1.3)
        img = ImageEnhance.Sharpness(img).enhance(1.2)
    return img


def _encode(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return base64.b64encode(buf.getvalue()).decode("utf-8")