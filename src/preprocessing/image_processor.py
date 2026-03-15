# src/preprocessing/image_processor.py
# Étape 1 — Préparation de l'image avant envoi au modèle
#
# Responsabilités :
#   - Valider le fichier
#   - Redimensionner si trop grand
#   - Améliorer le contraste pour les notes manuscrites
#   - Encoder en base64 pour qwen2.5vl de Ollama

import base64
import io
from pathlib import Path
from dataclasses import dataclass

from PIL import Image, ImageFilter, ImageEnhance

from src.config import MAX_IMAGE_PX

SUPPORTED_FORMATS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}


@dataclass
class ProcessedImage:
    base64_data:   str
    original_path: str
    original_size: tuple[int, int]
    final_size:    tuple[int, int]
    was_resized:   bool
    format:        str


def process(image_path: str, enhance: bool = True) -> ProcessedImage:
    """
    Prépare une image pour l'envoi à Qwen2.5-VL.

    Paramètres
    ----------
    image_path : chemin vers l'image (jpg, png, bmp, tiff, webp)
    enhance    : si True, améliore le contraste — utile pour manuscrit

    Retourne
    --------
    ProcessedImage avec le base64 prêt à envoyer et les métadonnées

    Lève
    ----
    FileNotFoundError si le fichier n'existe pas
    ValueError        si le format n'est pas supporté
    """
    path = Path(image_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Image introuvable : {path.resolve()}\n"
            f"   → Vérifiez le chemin passé à process()"
        )

    if path.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Format non supporté : '{path.suffix}'\n"
            f"   → Formats acceptés : {', '.join(SUPPORTED_FORMATS)}"
        )

    with Image.open(path) as img:
        original_size = img.size

        # ── 1. Convertir en RGB ──────────────────────────────────────────
        # Les modèles multimodaux n'acceptent pas RGBA, L (grayscale), P...
        if img.mode != "RGB":
            img = img.convert("RGB")

        # ── 2. Redimensionner si trop grand ──────────────────────────────
        # Au-delà de MAX_IMAGE_PX, le modèle ralentit sans gain de précision
        was_resized = max(img.size) > MAX_IMAGE_PX
        if was_resized:
            img.thumbnail((MAX_IMAGE_PX, MAX_IMAGE_PX), Image.Resampling.LANCZOS)

        # ── 3. Amélioration pour notes manuscrites ───────────────────────
        if enhance:
            img = _enhance_for_handwriting(img)

        final_size = img.size

        # ── 4. Encoder en base64 JPEG ────────────────────────────────────
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=92)
        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")

    return ProcessedImage(
        base64_data   = b64,
        original_path = str(path.resolve()),
        original_size = original_size,
        final_size    = final_size,
        was_resized   = was_resized,
        format        = path.suffix.lower(),
    )


def _enhance_for_handwriting(img: Image.Image) -> Image.Image:
    """
    Améliore la lisibilité pour l'OCR sur notes manuscrites :
      - Contraste légèrement augmenté (encre claire → plus nette)
      - Netteté légèrement augmentée (écriture floue → mieux définie)

    Note : on reste volontairement subtil (1.3 / 1.2).
    Une valeur trop haute crée des artefacts qui trompent le modèle.
    """
    img = ImageEnhance.Contrast(img).enhance(1.3)
    img = ImageEnhance.Sharpness(img).enhance(1.2)
    return img