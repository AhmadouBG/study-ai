# core/pipeline.py
# Orchestrateur — assemble les 6 étapes dans l'ordre.
#
# Deux versions :
#   run()       → sync  (CLI, tests, scripts)
#   run_async() → async (appelé par api/routes/generate.py)
#
# core/ n'importe JAMAIS api/ — la dépendance va dans un seul sens.

import asyncio
import time
from typing import Callable, Optional

from shared.models import StudyCard
import shared.ollama_client as ollama
from shared.config import LLM_MODEL, OCR_MODEL

from core import preprocessing, ocr, cleaning, structuring, flashcards, quiz


# ---------------------------------------------------------------------------
# Sync — pour CLI / scripts
# ---------------------------------------------------------------------------

def run(
    image_path:     str,
    n_cards:        int            = 10,
    n_quiz:         int            = 5,
    note_type:      Optional[str]  = None,
    semantic_clean: bool           = False,
) -> StudyCard:
    """Pipeline complet synchrone. Usage : python main.py photo.jpg"""
    start = time.time()

    print("\n🔥 Chargement des modèles…")
    ollama.warmup(OCR_MODEL)
    ollama.warmup(LLM_MODEL)

    print("\n[1/6] 🖼️  Preprocessing…")
    processed = preprocessing.from_path(image_path)
    _log(f"{processed.original_size} → {processed.final_size}")

    print("\n[2/6] 👁️  OCR (Qwen2.5-VL)…")
    ocr_result = ocr.extract(processed.base64_data)
    _log(f"{ocr_result.word_count} mots")

    print("\n[3/6] 🧹 Nettoyage…")
    clean_result = cleaning.clean(ocr_result.text)
    _log(f"{len(clean_result.corrections)} correction(s)")

    print("\n[4/6] 🧠 Structuration (Llama 3.2)…")
    knowledge = structuring.structure(clean_result.text, note_type)
    _log(f"« {knowledge.title} » [{knowledge.note_type}]")

    print(f"\n[5/6] 🃏 Flashcards ({n_cards})…")
    cards = flashcards.generate(knowledge, n_cards)
    _log(f"{len(cards)} cartes")

    print(f"\n[6/6] 📝 Quiz ({n_quiz})…")
    questions = quiz.generate(knowledge, n_quiz)
    _log(f"{len(questions)} questions")

    card = StudyCard(
        knowledge    = knowledge,
        flashcards   = cards,
        quiz         = questions,
        source_image = processed.original_path,
        elapsed_sec  = round(time.time() - start, 1),
    )
    _print_footer(card)
    return card


# ---------------------------------------------------------------------------
# Async — appelé par api/routes/generate.py
# ---------------------------------------------------------------------------
# Le paramètre `on_progress` permet à la route SSE de recevoir les mises à
# jour d'étape en temps réel, sans que core/ ne connaisse FastAPI.

ProgressCallback = Callable[[str, int, str], None]   # (step, pct, detail)


async def run_async(
    image_bytes:    bytes,
    n_cards:        int                       = 10,
    n_quiz:         int                       = 5,
    note_type:      Optional[str]             = None,
    semantic_clean: bool                      = False,
    on_progress:    Optional[ProgressCallback] = None,
) -> StudyCard:
    """
    Pipeline complet asynchrone.
    - Flashcards et quiz tournent en parallèle (asyncio.gather).
    - on_progress(step, pct, detail) est appelé à chaque étape
      pour alimenter les SSE côté API.
    """
    def progress(step: str, pct: int, detail: str = ""):
        if on_progress:
            on_progress(step, pct, detail)

    start = time.time()

    progress("preprocessing", 5, "Prétraitement image…")
    processed = preprocessing.from_bytes(image_bytes)

    progress("ocr", 15, "Extraction OCR (Qwen2.5-VL)…")
    ocr_result = await ocr.extract_async(processed.base64_data)

    progress("cleaning", 30, "Nettoyage du texte…")
    if semantic_clean or cleaning.needs_semantic(ocr_result.text):
        clean_result = await cleaning.clean_semantic_async(ocr_result.text)
    else:
        clean_result = cleaning.clean(ocr_result.text)

    progress("detecting", 38, "Détection du type…")
    detected = note_type or await structuring.detect_type_async(clean_result.text)

    progress("structuring", 48, f"Structuration [{detected}]…")
    knowledge = await structuring.structure_async(clean_result.text, detected)

    # ── Flashcards + quiz en parallèle ────────────────────────────────
    progress("generating", 65, "Génération flashcards + quiz en parallèle…")
    cards, questions = await asyncio.gather(
        flashcards.generate_async(knowledge, n_cards),
        quiz.generate_async(knowledge, n_quiz)
    )
    

    progress("done", 100, "Terminé")

    return StudyCard(
        knowledge    = knowledge,
        flashcards   = cards,
        quiz         = questions,
        source_image = processed.original_path,
        elapsed_sec  = round(time.time() - start, 1),
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _log(msg: str):
    print(f"   ✅ {msg}")


def _print_footer(card: StudyCard):
    print(f"\n{'═'*50}")
    print(f"✅ Pipeline terminé en {card.elapsed_sec}s")
    print(f"   {card.title} [{card.note_type}]")
    print(f"   {len(card.flashcards)} flashcards  |  {len(card.quiz)} questions")
    print(f"{'═'*50}")