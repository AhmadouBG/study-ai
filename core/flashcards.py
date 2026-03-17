# core/flashcards.py
# Étape 5 — Génération des flashcards

import json

from shared.config import LLM_MODEL
from shared.models import Flashcard, KnowledgeStructure
import shared.ollama_client as ollama

_STRATEGIES = {
    "science":  "Focus on definitions, mechanisms, formulas, and cause-effect.",
    "math":     "Focus on theorem statements, formula applications, reasoning steps.",
    "history":  "Focus on dates, causes/consequences, key figures, geographic context.",
    "language": "Focus on vocabulary, grammar rules, and usage examples.",
    "law":      "Focus on legal definitions, article numbers, conditions, case applications.",
    "generic":  "Focus on key concepts, definitions, and important relationships.",
}

_PROMPT = """You are a study assistant creating flashcards for {note_type} notes.

KNOWLEDGE BASE:
Title: {title}
Summary: {summary}
Key concepts: {key_concepts}
Definitions: {definitions}
Formulas: {formulas}
Examples: {examples}
Connections: {connections}

Generate {n} flashcards. {strategy}

Rules:
- Front: concise question or term (max 15 words)
- Back: complete answer with formula variables explained if needed
- No repetition across cards

Reply ONLY with valid JSON, no markdown:
{{
  "flashcards": [
    {{"front": "...", "back": "...", "category": "concept|definition|formula|example", "hint": ""}}
  ]
}}

All text in the SAME language as the source notes."""


def _build_prompt(knowledge: KnowledgeStructure, n: int) -> str:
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
        strategy     = _STRATEGIES.get(knowledge.note_type, _STRATEGIES["generic"]),
    )


def _parse_cards(raw: str) -> list[Flashcard]:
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

    cards = []
    for item in data.get("flashcards", []):
        try:
            cards.append(Flashcard(
                front    = item["front"],
                back     = item["back"],
                category = item.get("category", "concept"),
                hint     = item.get("hint", ""),
            ))
        except KeyError:
            continue
    return cards


# Sync
def generate(knowledge: KnowledgeStructure, n: int = 10) -> list[Flashcard]:
    raw = ollama.generate(LLM_MODEL, _build_prompt(knowledge, n),
                          temperature=0.3, max_tokens=2048)
    return _parse_cards(raw)


# Async
async def generate_async(knowledge: KnowledgeStructure, n: int = 10) -> list[Flashcard]:
    raw = await ollama.generate_async(LLM_MODEL, _build_prompt(knowledge, n),
                                      temperature=0.3, max_tokens=2048)
    return _parse_cards(raw)