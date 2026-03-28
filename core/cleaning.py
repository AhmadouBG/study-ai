# core/cleaning.py
# Étape 3 — Nettoyage du texte OCR

import re
from dataclasses import dataclass

from shared.config import LLM_MODEL
import shared.ollama_client as ollama

SEMANTIC_PROMPT = """You are a text correction assistant for student notes.

The following text was extracted via OCR and may contain errors.

ORIGINAL TEXT:
{text}

Fix:
1. Obvious OCR errors (e.g. "dcbit" → "débit")
2. Missing accented characters (e.g. "etudiant" → "étudiant")
3. Broken words split across lines (e.g. "car-\\ndiaque" → "cardiaque")

Do NOT add content, summarize, or restructure.
Return ONLY the corrected text, preserving all structure."""


@dataclass
class CleaningResult:
    text:            str
    corrections:     list[str]


def clean(raw_text: str) -> CleaningResult:
    """Nettoyage déterministe — rapide, sans LLM."""
    text        = raw_text
    corrections = []

    before = text
    text = re.sub(r"[|]{2,}", "", text)
    text = re.sub(r"^\s*[-–]\s*$", "", text, flags=re.MULTILINE)
    if text != before:
        corrections.append("Suppression artefacts OCR")

    before = text
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r" +\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    if text != before:
        corrections.append("Normalisation espaces")

    before = text
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    if text != before:
        corrections.append("Reconstruction mots coupés")

    before = text
    text = text.replace(" ,", ",").replace(" .", ".")
    text = text.replace(",,", ",").replace("..", ".")
    if text != before:
        corrections.append("Normalisation ponctuation")

    return CleaningResult(text=text.strip(), corrections=corrections)


async def clean_semantic_async(raw_text: str) -> CleaningResult:
    """Nettoyage LLM — pour textes de mauvaise qualité OCR."""
    base = clean(raw_text)
    corrected = await ollama.generate_async(
        model       = LLM_MODEL,
        prompt      = SEMANTIC_PROMPT.format(text=base.text),
        temperature = 0.1,
        max_tokens  = 1048,
    )
    return CleaningResult(
        text        = corrected,
        corrections = base.corrections + ["Correction sémantique LLM"],
    )


def needs_semantic(text: str) -> bool:
    """Heuristique — vaut-il la peine d'appeler le LLM pour nettoyer ? true used LLM for cleaning, false used deterministic cleaning only."""
    if not text or len(text) < 20:
        return False
    words = text.split()
    if not words:
        return False
    #too many short words or non-ASCII chars → nettoyage sémantique recommandé
    short_ratio = sum(1 for w in words if len(w) < 2) / len(words)
    # wierd chars ratio (non-ASCII, excluding common accented chars) → nettoyage sémantique recommandé
    bad_chars = sum(1 for c in text
                      if ord(c) > 127
                      and c not in "àâäéèêëîïôùûüçœæÀÂÄÉÈÊËÎÏÔÙÛÜÇŒÆ°²³")
    bad_ratio = bad_chars / len(text)
    return short_ratio > 0.25 or bad_ratio > 0.05