# core/quiz.py
# Étape 6 — Génération du quiz QCM

import json

from config.config import LLM_MODEL
from shared.models import QuizQuestion, KnowledgeStructure
import shared.ollama_client as ollama

_FOCUS = {
    "science":  "Mix: definition recall, formula application, mechanism explanation.",
    "math":     "Mix: theorem recall, formula selection, calculation steps.",
    "history":  "Mix: date/event matching, cause/consequence, actor identification.",
    "language": "Mix: vocabulary, grammar rule application, error correction.",
    "law":      "Mix: definition, article recall, case application.",
    "generic":  "Mix: definition recall, concept application, relationship identification.",
}

_DIFFICULTY = {
    "easy":   "Test basic recall — definitions, simple facts.",
    "medium": "Test understanding — explain mechanisms, choose correct formula.",
    "hard":   "Test application — multi-step reasoning, connections between concepts.",
}

_PROMPT = """You are an expert educator creating a quiz for {note_type} notes.

KNOWLEDGE BASE:
Title: {title} | Summary: {summary}
Key concepts: {key_concepts}
Definitions: {definitions}
Formulas: {formulas}
Examples: {examples}
Connections: {connections}

Generate {n} MCQ questions. {focus}

Difficulty: {n_easy} easy, {n_medium} medium, {n_hard} hard.

Rules:
1. Exactly 4 choices per question
2. One correct answer, 3 plausible distractors
3. Vary correct answer position (not always index 0)
4. Explanation: why correct AND briefly why others are wrong

Reply ONLY with valid JSON, no markdown:
{{
  "questions": [
    {{
      "question": "...",
      "choices": ["A", "B", "C", "D"],
      "correct_index": 0,
      "explanation": "...",
      "difficulty": "easy|medium|hard",
      "category": "concept|definition|formula|application"
    }}
  ]
}}

All text in the SAME language as the source notes."""


def _build_prompt(knowledge: KnowledgeStructure, n: int) -> str:
    n_easy   = max(1, n // 3)
    n_hard   = max(1, n // 4)
    n_medium = n - n_easy - n_hard
    return _PROMPT.format(
        note_type    = knowledge.note_type,
        title        = knowledge.title,
        summary      = knowledge.summary,
        key_concepts = "\n".join(f"- {c}" for c in knowledge.key_concepts),
        definitions  = "\n".join(f"- {k}: {v}" for k, v in knowledge.definitions.items()) or "none",
        formulas     = "\n".join(f"- {f}" for f in knowledge.formulas) or "none",
        examples     = "\n".join(f"- {e}" for e in knowledge.examples) or "none",
        connections  = "\n".join(f"- {c}" for c in knowledge.connections) or "none",
        n            = n,
        focus        = _FOCUS.get(knowledge.note_type, _FOCUS["generic"]),
        n_easy       = n_easy, n_medium=n_medium, n_hard=n_hard,
    )


def _parse_questions(raw: str) -> list[QuizQuestion]:
    text = raw.strip()
    if text.startswith("```"):
        text = "\n".join(l for l in text.splitlines()
                         if not l.strip().startswith("```")).strip()
    s, e = text.find("{"), text.rfind("}")
    if s == -1 or e == -1:
        return []
    try:
        data = json.loads(text[s:e + 1])
    except json.JSONDecodeError:
        return []

    questions = []
    for q in data.get("questions", []):
        try:
            questions.append(QuizQuestion(
                question      = q["question"],
                choices       = q["choices"][:4],
                correct_index = int(q["correct_index"]) % 4,
                explanation   = q.get("explanation", ""),
                difficulty    = q.get("difficulty", "medium"),
                category      = q.get("category", "concept"),
            ))
        except (KeyError, ValueError, TypeError):
            continue
    return questions


# Sync
def generate(knowledge: KnowledgeStructure, n: int = 5) -> list[QuizQuestion]:
    raw = ollama.generate(LLM_MODEL, _build_prompt(knowledge, n),
                          temperature=0.4, max_tokens=1048)
    return _parse_questions(raw)


# Async
async def generate_async(knowledge: KnowledgeStructure, n: int = 5) -> list[QuizQuestion]:
    raw = await ollama.generate_async(LLM_MODEL, _build_prompt(knowledge, n),
                                      temperature=0.4, max_tokens=1048)
    return _parse_questions(raw)