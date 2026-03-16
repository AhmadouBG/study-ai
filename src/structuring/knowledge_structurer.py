# src/structuring/knowledge_structurer.py
# Étape 4 — Structuration du texte en knowledge base
#
# Prend le texte nettoyé et le transforme en structure de connaissance :
#   - Détection automatique du type de notes
#   - Extraction des concepts clés, définitions, formules
#   - Identification des relations entre concepts
#
# Le prompt s'adapte au type de notes détecté.

import json
from dataclasses import dataclass, field
from src import ollama_client
from src.config import LLM_MODEL


# ---------------------------------------------------------------------------
# Types de notes supportés
# ---------------------------------------------------------------------------

NOTE_TYPES = {
    "science":   "Sciences (biologie, physique, chimie) — formules, schémas, lois",
    "math":      "Mathématiques — théorèmes, démonstrations, exercices",
    "history":   "Histoire / Géographie — dates, événements, acteurs, lieux",
    "language":  "Langues / Littérature — vocabulaire, grammaire, textes",
    "law":       "Droit / Économie — articles, définitions juridiques, cas",
    "generic":   "Cours généraliste — structure variable",
}


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class KnowledgeStructure:
    note_type:    str                   # type détecté
    title:        str                   # titre du cours
    summary:      str                   # résumé 2-3 phrases
    key_concepts: list[str]             # concepts à retenir (5-8)
    definitions:  dict[str, str]        # terme → définition
    formulas:     list[str]             # formules / lois / règles importantes
    examples:     list[str]             # exemples concrets si présents
    connections:  list[str]             # relations entre concepts ("A cause B")
    raw_text:     str = ""              # texte source (conservé pour traçabilité)


# ---------------------------------------------------------------------------
# Prompts par type de notes
# ---------------------------------------------------------------------------

# Prompt de détection — toujours le premier appel
DETECTION_PROMPT = """Analyze the following student notes and determine the subject type.

TEXT:
{text}

Choose ONE type from this list:
- science   (biology, physics, chemistry — has formulas, diagrams, laws)
- math      (mathematics — has theorems, proofs, equations)
- history   (history, geography — has dates, events, people, places)
- language  (languages, literature — has vocabulary, grammar, texts)
- law       (law, economics — has legal definitions, articles, cases)
- generic   (any other subject)

Reply with ONLY the single word type (e.g.: science)"""


# Prompt de structuration — s'adapte au type
STRUCTURING_PROMPT = """You are an expert study assistant. 
Structure the following {note_type} student notes into a knowledge base.

NOTES:
{text}

Reply with ONLY valid JSON, no markdown, no explanation:

{{
  "title": "precise course title",
  "summary": "2-3 sentence summary of the main topic",
  "key_concepts": [
    "concept 1 — brief definition inline",
    "concept 2 — brief definition inline"
  ],
  "definitions": {{
    "term": "clear and concise definition"
  }},
  "formulas": [
    "formula or law, e.g.: Q = FC × VES (cardiac output = heart rate × stroke volume)"
  ],
  "examples": [
    "concrete example found in the notes"
  ],
  "connections": [
    "relationship between concepts, e.g.: increased heart rate → increased cardiac output"
  ]
}}

Rules:
- key_concepts: 5 to 8 items max
- definitions: only terms explicitly defined in the notes
- formulas: include units and variable meanings if present
- examples: only if genuinely present in the notes, otherwise empty list
- connections: causal or logical links you can infer from the content
- All values in the SAME language as the original notes"""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def detect_note_type(text: str) -> str:
    """
    Détecte automatiquement le type de notes.
    Retourne l'un des types de NOTE_TYPES, 'generic' par défaut.
    """
    prompt = DETECTION_PROMPT.format(text=text[:1500])  # tronqué pour être rapide
    result = ollama_client.generate(
        model       = LLM_MODEL,
        prompt      = prompt,
        temperature = 0.0,
        max_tokens  = 10,
    ).strip().lower()

    detected = result.split()[0] if result else "generic"
    return detected if detected in NOTE_TYPES else "generic"


def structure(cleaned_text: str, note_type: str = None) -> KnowledgeStructure:
    """
    Transforme le texte nettoyé en KnowledgeStructure.

    Paramètres
    ----------
    cleaned_text : texte issu de text_cleaner.clean()
    note_type    : forcer un type (None = détection automatique)

    Retourne
    --------
    KnowledgeStructure prête à être passée aux modules de génération
    """
    # Détection automatique si non fourni
    if not note_type:
        note_type = detect_note_type(cleaned_text)
        print(f"   🔍 Type détecté : {note_type} — {NOTE_TYPES.get(note_type, '')}")

    prompt = STRUCTURING_PROMPT.format(
        note_type = NOTE_TYPES.get(note_type, "generic course"),
        text      = cleaned_text,
    )

    raw = ollama_client.generate(
        model       = LLM_MODEL,
        prompt      = prompt,
        temperature = 0.2,
        max_tokens  = 2048,
    )

    data = _parse_json(raw, context="structuring")

    return KnowledgeStructure(
        note_type    = note_type,
        title        = data.get("title", "Sans titre"),
        summary      = data.get("summary", ""),
        key_concepts = data.get("key_concepts", []),
        definitions  = data.get("definitions", {}),
        formulas     = data.get("formulas", []),
        examples     = data.get("examples", []),
        connections  = data.get("connections", []),
        raw_text     = cleaned_text,
    )


# ---------------------------------------------------------------------------
# JSON parsing
# ---------------------------------------------------------------------------

def _parse_json(raw: str, context: str = "") -> dict:
    """Parse robuste — ignore le texte autour du JSON si le LLM en ajoute."""
    text = raw.strip()

    # Supprimer les balises markdown ```json ... ```
    if text.startswith("```"):
        lines = [l for l in text.splitlines() if not l.strip().startswith("```")]
        text = "\n".join(lines).strip()

    start = text.find("{")
    end   = text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError(
            f"Pas de JSON dans la réponse ({context}).\n"
            f"Réponse brute : {raw[:400]}"
        )

    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"JSON invalide ({context}) : {exc}\n"
            f"Réponse brute : {raw[:400]}"
        )