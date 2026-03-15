# src/ocr/vision_extractor.py
# Étape 2 — Extraction multimodale avec Qwen2.5-VL
#
# Ce module reçoit une image prétraitée et retourne le texte brut extrait.
# Le prompt est volontairement générique pour fonctionner sur tous types de notes :
#   - Cours scientifiques (formules, schémas)
#   - Cours de lettres / histoire (texte dense, tirets)
#   - Cours de maths (équations, tableaux)
#   - Mind maps, schémas annotés

from dataclasses import dataclass
from src import ollama_client
from src.config import OCR_MODEL

# ---------------------------------------------------------------------------
# Prompt générique — fonctionne sur tout type de notes
# ---------------------------------------------------------------------------
# Pourquoi en anglais : Qwen2.5-VL a été entraîné majoritairement en anglais
# pour les instructions système. Les notes elles-mêmes peuvent être en français,
# le modèle les retranscrit correctement quelle que soit la langue du prompt.

EXTRACTION_PROMPT = """You are an expert OCR assistant for student notes.

Analyze this image and extract ALL content following these rules:

TEXT EXTRACTION:
- Extract every word, number, and symbol exactly as written
- Preserve the original language (French, English, etc.)
- Keep original line breaks and paragraph structure
- Maintain indentation to reflect hierarchy (titles > subtitles > content)

SPECIAL CONTENT:
- Mathematical / scientific formulas: preserve all symbols (=, ×, ÷, ±, ², ₂, ∫, Δ, etc.)
- Arrows and relationships: represent as → or ←
- Underlined or circled words: mark with [IMPORTANT: word]
- Tables: preserve structure using | separators
- Diagrams or schemas: describe what is drawn in [SCHEMA: description]

OUTPUT FORMAT:
Return ONLY the extracted content, structured exactly as it appears in the image.
No introduction, no commentary, no summary — raw extracted content only."""


@dataclass
class ExtractionResult:
    text:        str    # texte brut extrait
    model:       str    # modèle utilisé
    word_count:  int
    has_formulas: bool  # contient des formules détectées
    has_schemas:  bool  # contient des schémas décrits


def extract(image_b64: str, custom_prompt: str = None) -> ExtractionResult:
    """
    Envoie l'image à Qwen2.5-VL et retourne le texte extrait.

    Paramètres
    ----------
    image_b64     : image encodée en base64 (depuis image_processor.process())
    custom_prompt : prompt alternatif si le cas d'usage est très spécifique

    Retourne
    --------
    ExtractionResult avec le texte et quelques métadonnées utiles
    """
    prompt = custom_prompt or EXTRACTION_PROMPT

    raw_text = ollama_client.generate(
        model      = OCR_MODEL,
        prompt     = prompt,
        image_b64  = image_b64,
        temperature= 0.05,   # très bas — on veut de la précision, pas de créativité
        max_tokens = 2048,
    )

    return ExtractionResult(
        text         = raw_text,
        model        = OCR_MODEL,
        word_count   = len(raw_text.split()),
        has_formulas = any(s in raw_text for s in ["=", "×", "∫", "Δ", "²", "±"]),
        has_schemas  = "[SCHEMA:" in raw_text,
    )