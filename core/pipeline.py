# core/pipeline.py
# Orchestrateur — assemble les 6 étapes dans l'ordre.
#
# Deux versions :
#   run()       → sync  (CLI, tests, scripts)
#   run_async() → async (appelé par api/routes/generate.py)
#
# core/ n'importe JAMAIS api/ — la dépendance va dans un seul sens.

import time
from typing import Callable, Optional

from shared.models import StudyCard
import shared.ollama_client as ollama
from config.config import LLM_MODEL, OCR_MODEL

from core import preprocessing, ocr, cleaning, structuring, quiz


# ---------------------------------------------------------------------------
# Sync — pour CLI / scripts
# ---------------------------------------------------------------------------

def run(
    image_path:     str,
    n_quiz:         int            = 5,
    note_type:      Optional[str]  = None,
    semantic_clean: bool           = False,
) -> StudyCard:
    """Pipeline complet synchrone. Usage : python main.py photo.jpg"""
    start = time.time()

    print("\n🔥 Chargement des modèles…")
    ollama.warmup(OCR_MODEL)
    ollama.warmup(LLM_MODEL)

    print("\n[1/5] 🖼️  Preprocessing…")
    processed = preprocessing.from_path(image_path)
    _log(f"{processed.original_size} → {processed.final_size}")

    print("\n[2/5] 👁️  OCR (Qwen2.5-VL)…")
    ocr_result = ocr.extract(processed.base64_data)
    _log(f"{ocr_result.word_count} mots")

    print("\n[3/5] 🧹 Nettoyage…")
    clean_result = cleaning.clean(ocr_result.text)
    _log(f"{len(clean_result.corrections)} correction(s)")

    print("\n[4/5] 🧠 Structuration (Llama 3.2)…")
    knowledge = structuring.structure(clean_result.text, note_type)
    _log(f"« {knowledge.title} » [{knowledge.note_type}]")

    print(f"\n[5/5] 📝 Quiz ({n_quiz})…")
    questions = quiz.generate(knowledge, n_quiz)
    _log(f"{len(questions)} questions")

    card = StudyCard(
        knowledge    = knowledge,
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
    n_quiz:         int                       = 5,
    note_type:      Optional[str]             = None,
    semantic_clean: bool                      = False,
    on_progress:    Optional[ProgressCallback] = None,
) -> StudyCard:
    """
    Pipeline complet asynchrone.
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

    # ── Quiz ─────────────────────────────────────────────────────────
    progress("generating", 65, "Génération du quiz…")
    questions = await quiz.generate_async(knowledge, n_quiz)

    progress("done", 100, "Terminé")

    return StudyCard(
        knowledge    = knowledge,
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
    k = card.knowledge
    sep = "═" * 55

    print(f"\n{sep}")
    print(f"✅ Pipeline terminé en {card.elapsed_sec}s")
    print(f"{sep}")

    # ── Knowledge structure ───────────────────────────────────────
    print(f"\n📚 STRUCTURE  —  {k.title}  [{k.note_type}]")
    print(f"\n  Résumé :\n    {k.summary}")

    if k.key_concepts:
        print(f"\n  Concepts clés ({len(k.key_concepts)}) :")
        for c in k.key_concepts:
            print(f"    • {c}")

    if k.definitions:
        print(f"\n  Définitions ({len(k.definitions)}) :")
        for term, defn in k.definitions.items():
            print(f"    {term} : {defn}")

    if k.formulas:
        print(f"\n  Formules ({len(k.formulas)}) :")
        for f in k.formulas:
            print(f"    ∴ {f}")

    if k.examples:
        print(f"\n  Exemples ({len(k.examples)}) :")
        for ex in k.examples:
            print(f"    → {ex}")

    if k.connections:
        print(f"\n  Connexions ({len(k.connections)}) :")
        for cn in k.connections:
            print(f"    ↔ {cn}")

    # ── Quiz ──────────────────────────────────────────────────────
    icons = {"easy": "🟢", "medium": "🟡", "hard": "🔴"}
    print(f"\n{sep}")
    print(f"📝 QUIZ  —  {len(card.quiz)} question(s)")
    for i, q in enumerate(card.quiz, 1):
        diff = icons.get(q.difficulty, "⚪")
        print(f"\n  [{i}] {diff} {q.question}")
        for j, choice in enumerate(q.choices):
            marker = "✓" if j == q.correct_index else " "
            print(f"       {marker} {chr(65+j)}) {choice}")
        print(f"       💡 {q.explanation}")

    print(f"\n{sep}")
