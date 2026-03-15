# src/pipeline.py
# Orchestrateur principal — assemble les 6 étapes dans l'ordre
#
# Usage minimal :
#   from src.pipeline import run
#   result = run("photo.jpg")
#
# Usage avancé :
#   result = run("photo.jpg", n_cards=15, n_quiz=10, note_type="science")

import time
from dataclasses import dataclass, field
from datetime import datetime

from src import ollama_client
from src.config import OCR_MODEL, LLM_MODEL
from src.preprocessing  import image_processor
from src.ocr            import vision_extractor
from src.cleaning       import text_cleaner
from src.structuring    import knowledge_structurer
from src.generation     import flashcard_generator, quiz_generator


# ---------------------------------------------------------------------------
# Output — tout ce que le pipeline retourne
# ---------------------------------------------------------------------------

@dataclass
class PipelineResult:
    knowledge:  knowledge_structurer.KnowledgeStructure
    deck:       flashcard_generator.FlashcardDeck
    quiz:       quiz_generator.Quiz
    source_image:  str
    note_type:     str
    elapsed_sec:   float
    created_at:    str = field(default_factory=lambda: datetime.now().isoformat())

    @property
    def title(self) -> str:
        return self.knowledge.title

    @property
    def summary(self) -> str:
        return self.knowledge.summary

    def to_dict(self) -> dict:
        """Sérialisation complète pour MongoDB ou JSON."""
        return {
            "title":        self.title,
            "note_type":    self.note_type,
            "source_image": self.source_image,
            "created_at":   self.created_at,
            "elapsed_sec":  self.elapsed_sec,
            "knowledge": {
                "summary":      self.knowledge.summary,
                "key_concepts": self.knowledge.key_concepts,
                "definitions":  self.knowledge.definitions,
                "formulas":     self.knowledge.formulas,
                "examples":     self.knowledge.examples,
                "connections":  self.knowledge.connections,
            },
            "flashcards": [
                {"front": c.front, "back": c.back, "category": c.category, "hint": c.hint}
                for c in self.deck.cards
            ],
            "quiz": [
                {
                    "question":      q.question,
                    "choices":       q.choices,
                    "correct_index": q.correct_index,
                    "explanation":   q.explanation,
                    "difficulty":    q.difficulty,
                    "category":      q.category,
                }
                for q in self.quiz.questions
            ],
        }


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

def run(
    image_path:     str,
    n_cards:        int  = 10,
    n_quiz:         int  = 5,
    note_type:      str  = None,   # None = détection automatique
    semantic_clean: bool = False,  # True = nettoyage LLM (plus lent, meilleure qualité)
) -> PipelineResult:
    """
    Pipeline complet : image → flashcards + quiz.

    Étapes
    ------
    1. Preprocessing  — resize, enhance, encode
    2. OCR / VLM      — extraction avec Qwen2.5-VL
    3. Text cleaning  — nettoyage déterministe (+ LLM si semantic_clean=True)
    4. Structuring    — KnowledgeStructure avec Llama 3.2
    5. Flashcards     — deck de n_cards cartes
    6. Quiz           — n_quiz questions QCM avec difficulté variée
    """
    start = time.time()
    _print_header()

    # ── Warm-up : charge les modèles en RAM avant les vraies requêtes ────
    print("\n🔥 Chargement des modèles…")
    ollama_client.warmup(OCR_MODEL)
    ollama_client.warmup(LLM_MODEL)

    # ── Étape 1 : Preprocessing ──────────────────────────────────────────
    print("\n[1/6] 🖼️  Preprocessing image…")
    processed = image_processor.process(image_path, enhance=True)
    _log(f"Taille: {processed.original_size} → {processed.final_size}"
         + (" (redimensionnée)" if processed.was_resized else ""))

    # ── Étape 2 : OCR / VLM ─────────────────────────────────────────────
    print("\n[2/6] 👁️  Extraction multimodale (Qwen2.5-VL)…")
    extraction = vision_extractor.extract(processed.base64_data)
    _log(f"{extraction.word_count} mots extraits"
         + (" | formules détectées" if extraction.has_formulas else "")
         + (" | schémas détectés"   if extraction.has_schemas   else ""))

    # ── Étape 3 : Nettoyage ──────────────────────────────────────────────
    print("\n[3/6] 🧹 Nettoyage du texte…")
    if semantic_clean or text_cleaner.needs_semantic_cleaning(extraction.text):
        _log("Nettoyage sémantique activé")
        cleaned = text_cleaner.clean_semantic(extraction.text)
    else:
        cleaned = text_cleaner.clean(extraction.text)
    _log(f"{len(cleaned.corrections_made)} correction(s) appliquée(s)")

    # ── Étape 4 : Structuration ──────────────────────────────────────────
    print("\n[4/6] 🧠 Structuration des connaissances (Llama 3.2)…")
    knowledge = knowledge_structurer.structure(cleaned.text, note_type=note_type)
    _log(f"« {knowledge.title} » [{knowledge.note_type}]")
    _log(f"{len(knowledge.key_concepts)} concepts | {len(knowledge.definitions)} définitions | {len(knowledge.formulas)} formules")

    # ── Étape 5 : Flashcards ─────────────────────────────────────────────
    print(f"\n[5/6] 🃏 Génération des flashcards ({n_cards})…")
    deck = flashcard_generator.generate(knowledge, n_cards=n_cards)
    _log(f"{len(deck)} cartes générées")

    # ── Étape 6 : Quiz ───────────────────────────────────────────────────
    print(f"\n[6/6] 📝 Génération du quiz ({n_quiz} questions)…")
    quiz = quiz_generator.generate(knowledge, deck=deck, n_questions=n_quiz)
    _log(f"{len(quiz)} questions | facile: {len(quiz.by_difficulty('easy'))} "
         f"| moyen: {len(quiz.by_difficulty('medium'))} "
         f"| difficile: {len(quiz.by_difficulty('hard'))}")

    elapsed = time.time() - start
    _print_footer(elapsed, knowledge, deck, quiz)

    return PipelineResult(
        knowledge    = knowledge,
        deck         = deck,
        quiz         = quiz,
        source_image = processed.original_path,
        note_type    = knowledge.note_type,
        elapsed_sec  = round(elapsed, 1),
    )


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------

def _print_header():
    print("\n" + "═" * 55)
    print("🎓  StudyAI — Pipeline de génération")
    print("═" * 55)

def _log(msg: str):
    print(f"   ✅ {msg}")

def _print_footer(elapsed, knowledge, deck, quiz):
    print("\n" + "═" * 55)
    print(f"✅ Pipeline terminé en {elapsed:.1f}s")
    print(f"   Titre      : {knowledge.title}")
    print(f"   Type       : {knowledge.note_type}")
    print(f"   Flashcards : {len(deck)} cartes")
    print(f"   Quiz       : {len(quiz)} questions")
    print("═" * 55)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m src.pipeline <image> [n_cards] [n_quiz] [note_type]")
        print("       python -m src.pipeline photo.jpg 10 5 science")
        sys.exit(1)

    result = run(
        image_path = sys.argv[1],
        n_cards    = int(sys.argv[2]) if len(sys.argv) > 2 else 10,
        n_quiz     = int(sys.argv[3]) if len(sys.argv) > 3 else 5,
        note_type  = sys.argv[4]      if len(sys.argv) > 4 else None,
    )

    # Affichage console
    print(f"\n{'─'*55}")
    print(f"📋 FICHE — {result.title}")
    print(f"{'─'*55}")
    print(f"Résumé : {result.summary}\n")
    for p in result.knowledge.key_concepts:
        print(f"  • {p}")

    if result.knowledge.formulas:
        print(f"\n📐 Formules :")
        for f in result.knowledge.formulas:
            print(f"  {f}")

    print(f"\n{'─'*55}")
    print(f"🃏 FLASHCARDS ({len(result.deck)} cartes)")
    print(f"{'─'*55}")
    for i, card in enumerate(result.deck.cards, 1):
        print(f"\n[{i}] {card.front}")
        print(f"    → {card.back}")
        if card.hint:
            print(f"    💡 {card.hint}")

    print(f"\n{'─'*55}")
    print(f"📝 QUIZ ({len(result.quiz)} questions)")
    print(f"{'─'*55}")
    for i, q in enumerate(result.quiz.questions, 1):
        diff_icon = {"easy": "🟢", "medium": "🟡", "hard": "🔴"}.get(q.difficulty, "⚪")
        print(f"\n{diff_icon} Q{i}. {q.question}")
        for j, choice in enumerate(q.choices):
            marker = "✅" if j == q.correct_index else "  "
            print(f"   {marker} {'ABCD'[j]}) {choice}")
        print(f"   💡 {q.explanation}")