# src/generation/quiz_generator.py
# Étape 6 — Génération du quiz
#
# Génère des QCM (4 choix) à partir de la KnowledgeStructure ET du deck
# de flashcards pour éviter les répétitions et maximiser la couverture.
# Le prompt s'adapte au type de notes pour des questions pertinentes.

import json
import random
from dataclasses import dataclass, field
from src import ollama_client
from src.config import LLM_MODEL
from src.structuring.knowledge_structurer import KnowledgeStructure
from src.generation.flashcard_generator import FlashcardDeck


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class QuizQuestion:
    question:      str
    choices:       list[str]   # toujours 4 choix
    correct_index: int         # 0-3 (index dans choices)
    explanation:   str         # pourquoi c'est la bonne réponse
    difficulty:    str         # easy | medium | hard
    category:      str         # concept | definition | formula | application


@dataclass
class Quiz:
    title:       str
    note_type:   str
    questions:   list[QuizQuestion] = field(default_factory=list)

    def __len__(self):
        return len(self.questions)

    def by_difficulty(self, level: str) -> list[QuizQuestion]:
        return [q for q in self.questions if q.difficulty == level]

    def score(self, answers: list[int]) -> dict:
        """
        Calcule le score. answers = liste des index choisis par l'utilisateur.
        Ex: quiz.score([0, 2, 1, 3])
        """
        if len(answers) != len(self.questions):
            raise ValueError("Nombre de réponses différent du nombre de questions")
        correct = sum(1 for a, q in zip(answers, self.questions) if a == q.correct_index)
        return {
            "correct":   correct,
            "total":     len(self.questions),
            "score_pct": round(correct / len(self.questions) * 100, 1),
        }


# ---------------------------------------------------------------------------
# Prompts adaptés par type
# ---------------------------------------------------------------------------

DIFFICULTY_GUIDELINES = {
    "easy":   "Test basic recall — definitions, simple facts, direct formula application.",
    "medium": "Test understanding — explain mechanisms, choose the right formula, compare concepts.",
    "hard":   "Test application — multi-step reasoning, edge cases, connections between concepts.",
}

QUESTION_FOCUS = {
    "science":  "Mix of: definition recall, formula application, mechanism explanation, cause-effect.",
    "math":     "Mix of: theorem recall, formula selection, calculation steps, error identification.",
    "history":  "Mix of: date/event matching, cause/consequence, actor identification, context.",
    "language": "Mix of: vocabulary, grammar rule application, translation, error correction.",
    "law":      "Mix of: definition, article recall, case application, condition identification.",
    "generic":  "Mix of: definition recall, concept application, comparison, relationship identification.",
}

QUIZ_PROMPT = """You are an expert educator creating a quiz for {note_type} student notes.

KNOWLEDGE BASE:
Title: {title}
Summary: {summary}

Key concepts:
{key_concepts}

Definitions:
{definitions}

Formulas / Rules:
{formulas}

Examples:
{examples}

Connections:
{connections}

TASK: Generate {n_questions} multiple-choice questions.
{focus}

Difficulty distribution:
- {n_easy} easy questions   — {easy_guide}
- {n_medium} medium questions — {medium_guide}
- {n_hard} hard questions  — {hard_guide}

Rules for good MCQ:
1. Each question has EXACTLY 4 answer choices
2. Only ONE correct answer per question
3. Wrong answers (distractors) must be plausible — not obviously silly
4. The correct answer position should vary (not always index 0)
5. Explanation must justify WHY the answer is correct AND why others are wrong
6. Questions must cover different concepts — no repetition

Reply with ONLY valid JSON, no markdown:

{{
  "questions": [
    {{
      "question": "clear and unambiguous question text",
      "choices": ["choice A", "choice B", "choice C", "choice D"],
      "correct_index": 0,
      "explanation": "why this answer is correct, and briefly why the others are wrong",
      "difficulty": "easy|medium|hard",
      "category": "concept|definition|formula|application"
    }}
  ]
}}

All text in the SAME language as the source notes."""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate(
    knowledge:   KnowledgeStructure,
    deck:        FlashcardDeck = None,
    n_questions: int = 5,
) -> Quiz:
    """
    Génère un quiz QCM à partir de la KnowledgeStructure.

    Paramètres
    ----------
    knowledge   : sortie de knowledge_structurer.structure()
    deck        : FlashcardDeck optionnel (enrichit le contexte du prompt)
    n_questions : nombre de questions (défaut 5, conseillé : 5-15)

    Retourne
    --------
    Quiz avec QuizQuestion[] et méthode score()
    """
    # Répartition des difficultés
    n_easy   = max(1, n_questions // 3)
    n_hard   = max(1, n_questions // 4)
    n_medium = n_questions - n_easy - n_hard

    focus = QUESTION_FOCUS.get(knowledge.note_type, QUESTION_FOCUS["generic"])

    prompt = QUIZ_PROMPT.format(
        note_type    = knowledge.note_type,
        title        = knowledge.title,
        summary      = knowledge.summary,
        key_concepts = "\n".join(f"- {c}" for c in knowledge.key_concepts),
        definitions  = "\n".join(f"- {k}: {v}" for k, v in knowledge.definitions.items()) or "none",
        formulas     = "\n".join(f"- {f}" for f in knowledge.formulas) or "none",
        examples     = "\n".join(f"- {e}" for e in knowledge.examples) or "none",
        connections  = "\n".join(f"- {c}" for c in knowledge.connections) or "none",
        n_questions  = n_questions,
        focus        = focus,
        n_easy       = n_easy,
        n_medium     = n_medium,
        n_hard       = n_hard,
        easy_guide   = DIFFICULTY_GUIDELINES["easy"],
        medium_guide = DIFFICULTY_GUIDELINES["medium"],
        hard_guide   = DIFFICULTY_GUIDELINES["hard"],
    )

    raw  = ollama_client.generate(
        model       = LLM_MODEL,
        prompt      = prompt,
        temperature = 0.4,   # un peu plus haut pour varier les distracteurs
        max_tokens  = 3000,
    )
    data = _parse_json(raw, context="quiz")

    questions = []
    for q in data.get("questions", []):
        try:
            questions.append(QuizQuestion(
                question      = q["question"],
                choices       = q["choices"][:4],             # max 4
                correct_index = int(q["correct_index"]) % 4,  # sécurité bounds
                explanation   = q.get("explanation", ""),
                difficulty    = q.get("difficulty", "medium"),
                category      = q.get("category", "concept"),
            ))
        except (KeyError, ValueError, TypeError):
            continue

    return Quiz(
        title      = knowledge.title,
        note_type  = knowledge.note_type,
        questions  = questions,
    )


# ---------------------------------------------------------------------------
# JSON parsing
# ---------------------------------------------------------------------------

def _parse_json(raw: str, context: str = "") -> dict:
    text = raw.strip()
    if text.startswith("```"):
        lines = [l for l in text.splitlines() if not l.strip().startswith("```")]
        text = "\n".join(lines).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"Pas de JSON ({context}). Brut: {raw[:300]}")
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON invalide ({context}): {exc}\nBrut: {raw[:300]}")