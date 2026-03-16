# src/generation/flashcard_generator.py
# Étape 5 — Génération des flashcards
#
# Crée des flashcards de type "question → réponse" à partir de la
# KnowledgeStructure. Le prompt s'adapte au type de notes pour générer
# des questions pertinentes selon la discipline.

import json
from dataclasses import dataclass, field
from src import ollama_client
from src.config import LLM_MODEL
from src.structuring.knowledge_structurer import KnowledgeStructure


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class Flashcard:
    front:    str          # question / terme
    back:     str          # réponse / définition
    category: str          # concept | definition | formula | example
    hint:     str = ""     # indice optionnel


@dataclass
class FlashcardDeck:
    title:      str
    note_type:  str
    cards:      list[Flashcard] = field(default_factory=list)

    def __len__(self):
        return len(self.cards)

    def by_category(self, category: str) -> list[Flashcard]:
        return [c for c in self.cards if c.category == category]


# ---------------------------------------------------------------------------
# Prompts adaptés par type de notes
# ---------------------------------------------------------------------------

# Stratégies de questions selon la discipline
QUESTION_STRATEGIES = {
    "science":  "Focus on definitions, mechanisms, formulas, and cause-effect relationships.",
    "math":     "Focus on theorem statements, formula applications, and step-by-step reasoning.",
    "history":  "Focus on dates, causes/consequences, key figures, and geographic context.",
    "language": "Focus on vocabulary, grammar rules, and usage examples.",
    "law":      "Focus on legal definitions, article numbers, conditions, and case applications.",
    "generic":  "Focus on key concepts, definitions, and important relationships.",
}

FLASHCARD_PROMPT = """You are a study assistant creating flashcards for {note_type} notes.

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

TASK: Generate {n_cards} flashcards. {strategy}

Each flashcard must be:
- Self-contained (understandable without context)
- Concise on the front (clear question or term, max 15 words)
- Complete on the back (full answer, formula with variables explained, etc.)

Reply with ONLY valid JSON, no markdown:

{{
  "flashcards": [
    {{
      "front": "question or term",
      "back": "complete answer or definition",
      "category": "concept|definition|formula|example",
      "hint": "optional short hint (or empty string)"
    }}
  ]
}}

All text in the SAME language as the source notes."""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate(knowledge: KnowledgeStructure, n_cards: int = 10) -> FlashcardDeck:
    """
    Génère un deck de flashcards à partir d'une KnowledgeStructure.

    Paramètres
    ----------
    knowledge : sortie de knowledge_structurer.structure()
    n_cards   : nombre de flashcards à générer (défaut : 10)

    Retourne
    --------
    FlashcardDeck itérable
    """
    strategy = QUESTION_STRATEGIES.get(knowledge.note_type, QUESTION_STRATEGIES["generic"])

    prompt = FLASHCARD_PROMPT.format(
        note_type    = knowledge.note_type,
        title        = knowledge.title,
        summary      = knowledge.summary,
        key_concepts = "\n".join(f"- {c}" for c in knowledge.key_concepts),
        definitions  = "\n".join(f"- {k}: {v}" for k, v in knowledge.definitions.items()) or "none",
        formulas     = "\n".join(f"- {f}" for f in knowledge.formulas) or "none",
        examples     = "\n".join(f"- {e}" for e in knowledge.examples) or "none",
        connections  = "\n".join(f"- {c}" for c in knowledge.connections) or "none",
        n_cards      = n_cards,
        strategy     = strategy,
    )

    raw  = ollama_client.generate(
        model       = LLM_MODEL,
        prompt      = prompt,
        temperature = 0.3,   # légère créativité pour varier les formulations
        max_tokens  = 3000,
    )
    data = _parse_json(raw, context="flashcards")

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
            continue  # ignorer les cartes malformées

    return FlashcardDeck(
        title     = knowledge.title,
        note_type = knowledge.note_type,
        cards     = cards,
    )


# ---------------------------------------------------------------------------
# JSON parsing (dupliqué pour éviter la dépendance circulaire)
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