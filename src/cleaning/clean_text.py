# src/cleaning/text_cleaner.py
# Étape 3 — Nettoyage du texte brut extrait par l'OCR
#
# Deux types de nettoyage :
#   A. Nettoyage déterministe (regex / règles) — rapide, sans LLM
#   B. Nettoyage sémantique (LLM)             — corrige les erreurs OCR complexes
#
# Pour StudyAI on fait A par défaut, B en option si la qualité est faible.

import re
from dataclasses import dataclass
from src import ollama_client
from src.config import LLM_MODEL


@dataclass
class CleaningResult:
    text:             str
    original_length:  int
    cleaned_length:   int
    corrections_made: list[str]   # log des transformations appliquées


# ---------------------------------------------------------------------------
# Prompt pour nettoyage sémantique (optionnel)
# ---------------------------------------------------------------------------

SEMANTIC_CLEANING_PROMPT = """You are a text correction assistant for student notes.

The following text was extracted via OCR from a handwritten image and may contain errors.

ORIGINAL TEXT:
{text}

Your task:
1. Fix obvious OCR errors (e.g. "dcbit" → "débit", "couur" → "coeur")
2. Restore accented characters that OCR missed (e.g. "etudiant" → "étudiant")
3. Fix broken words split across lines (e.g. "car-\ndiac" → "cardiaque")
4. Do NOT change scientific terms, formulas, or proper nouns unless clearly wrong
5. Do NOT add content, summarize, or restructure — only fix errors

Return ONLY the corrected text, preserving all original structure and line breaks."""


# ---------------------------------------------------------------------------
# Déterministe — rapide, sans LLM
# ---------------------------------------------------------------------------

def clean(raw_text: str) -> CleaningResult:
    """
    Nettoyage déterministe du texte OCR.
    Applique une série de règles dans l'ordre et log chaque transformation.
    """
    text = raw_text
    corrections: list[str] = []

    # ── 1. Supprimer les artefacts courants de l'OCR ──────────────────────
    # Caractères parasites récurrents en fin/début de ligne
    before = text
    text = re.sub(r"[|]{2,}", "", text)          # double pipe résiduel
    text = re.sub(r"^\s*[-–]\s*$", "", text, flags=re.MULTILINE)  # tirets seuls
    if text != before:
        corrections.append("Suppression artefacts OCR (pipes, tirets isolés)")

    # ── 2. Normaliser les espaces ─────────────────────────────────────────
    before = text
    text = re.sub(r"[ \t]{2,}", " ", text)       # espaces multiples → un seul
    text = re.sub(r" +\n", "\n", text)            # espace avant saut de ligne
    text = re.sub(r"\n{3,}", "\n\n", text)        # plus de 2 lignes vides → 2
    if text != before:
        corrections.append("Normalisation des espaces et sauts de ligne")

    # ── 3. Rejoindre les mots coupés par un tiret de fin de ligne ─────────
    before = text
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    if text != before:
        corrections.append("Reconstruction mots coupés (tiret de fin de ligne)")

    # ── 4. Normaliser la ponctuation OCR ─────────────────────────────────
    before = text
    text = text.replace(" ,", ",").replace(" .", ".")
    text = text.replace(",,", ",").replace("..", ".")
    if text != before:
        corrections.append("Normalisation ponctuation")

    # ── 5. Supprimer les lignes entièrement vides au début / fin ─────────
    text = text.strip()

    return CleaningResult(
        text             = text,
        original_length  = len(raw_text),
        cleaned_length   = len(text),
        corrections_made = corrections,
    )


# ---------------------------------------------------------------------------
# Sémantique — corrige les fautes OCR complexes via LLM (optionnel)
# ---------------------------------------------------------------------------

def clean_semantic(raw_text: str) -> CleaningResult:
    """
    Nettoyage sémantique via Llama 3.2 — à utiliser si le texte extrait
    contient beaucoup d'erreurs (écriture très stylisée, image floue, etc.)

    Plus lent (~10-15s) mais corrige des erreurs que les regex ne peuvent pas.
    """
    # D'abord le nettoyage déterministe
    base = clean(raw_text)

    prompt = SEMANTIC_CLEANING_PROMPT.format(text=base.text)
    corrected = ollama_client.generate(
        model       = LLM_MODEL,
        prompt      = prompt,
        temperature = 0.1,
        max_tokens  = 2048,
    )

    return CleaningResult(
        text             = corrected,
        original_length  = len(raw_text),
        cleaned_length   = len(corrected),
        corrections_made = base.corrections_made + ["Correction sémantique LLM"],
    )


# ---------------------------------------------------------------------------
# Détection de qualité — décide si on a besoin du nettoyage sémantique
# ---------------------------------------------------------------------------

def needs_semantic_cleaning(text: str) -> bool:
    """
    Heuristiques simples pour détecter un texte OCR de mauvaise qualité.
    Retourne True si le nettoyage sémantique est conseillé.
    """
    if not text or len(text) < 20:
        return False

    words = text.split()
    if not words:
        return False

    # Ratio de "mots" très courts (< 2 chars) — signe d'artefacts
    short_word_ratio = sum(1 for w in words if len(w) < 2) / len(words)

    # Ratio de caractères non-ASCII suspects
    non_ascii = sum(1 for c in text if ord(c) > 127 and c not in "àâäéèêëîïôùûüçœæÀÂÄÉÈÊËÎÏÔÙÛÜÇŒÆ°²³")
    non_ascii_ratio = non_ascii / len(text)

    return short_word_ratio > 0.25 or non_ascii_ratio > 0.05