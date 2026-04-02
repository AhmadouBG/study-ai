# core/structuring.py
# Étape 4 — Structuration des connaissances

import json
from typing import Optional

from config.config import LLM_MODEL
from shared.models import KnowledgeStructure
import shared.ollama_client as ollama

NOTE_TYPES = {
    "science":  "Sciences (biology, physics, chemistry) — formulas, diagrams, laws",
    "math":     "Mathematics — theorems, proofs, equations",
    "history":  "History / Geography — dates, events, people, places",
    "language": "Languages / Literature — vocabulary, grammar, texts",
    "law":      "Law / Economics — legal definitions, articles, cases",
    "generic":  "General course — variable structure",
}

from prompts.prompt_manager import PromptManager

# ---------------------------------------------------------------------------
# Sync
# ---------------------------------------------------------------------------

def detect_type(text: str) -> str:
    prompt = PromptManager.get_prompt("detect_note_type", text=text[:1500])
    result = ollama.generate(
        model=LLM_MODEL,
        prompt=prompt,
        temperature=0.0,
        max_tokens=5,
    ).strip().lower().split()[0]
    return result if result in NOTE_TYPES else "generic"


def structure(text: str, note_type: Optional[str] = None) -> KnowledgeStructure:
    if not note_type:
        note_type = detect_type(text)
    
    note_type_desc = NOTE_TYPES.get(note_type, "generic")
    prompt = PromptManager.get_prompt("structuring_notes", note_type_desc=note_type_desc, text=text)
    
    data = _parse(ollama.generate(
        model       = LLM_MODEL,
        prompt      = prompt,
        temperature = 0.2,
        max_tokens  = 2048,
    ))
    return _to_model(data, note_type)


# ---------------------------------------------------------------------------
# Async
# ---------------------------------------------------------------------------

async def detect_type_async(text: str) -> str:
    prompt = PromptManager.get_prompt("detect_note_type", text=text[:1500])
    result = (await ollama.generate_async(
        model=LLM_MODEL,
        prompt=prompt,
        temperature=0.2,
        max_tokens=1024,
    )).strip().lower().split()[0]
    return result if result in NOTE_TYPES else "generic"


async def structure_async(text: str, note_type: Optional[str] = None) -> KnowledgeStructure:
    if not note_type:
        note_type = await detect_type_async(text)
    
    note_type_desc = NOTE_TYPES.get(note_type, "generic")
    prompt = PromptManager.get_prompt("structuring_notes", note_type_desc=note_type_desc, text=text)

    data = _parse(await ollama.generate_async(
        model       = LLM_MODEL,
        prompt      = prompt,
        temperature = 0.2,
        max_tokens  = 2048,
    ))
    return _to_model(data, note_type)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _to_model(data: dict, note_type: str) -> KnowledgeStructure:
    return KnowledgeStructure(
        title        = data.get("title", "Sans titre"),
        summary      = data.get("summary", ""),
        note_type    = note_type,
        key_concepts = data.get("key_concepts", []),
        definitions  = data.get("definitions", {}),
        formulas     = data.get("formulas", []),
        examples     = data.get("examples", []),
        connections  = data.get("connections", []),
    )


def _parse(raw: str) -> dict:
    text = raw.strip()
    if text.startswith("```"):
        text = "\n".join(l for l in text.splitlines()
                         if not l.strip().startswith("```")).strip()
    s, e = text.find("{"), text.rfind("}")
    if s == -1 or e == -1:
        raise ValueError(f"Pas de JSON dans la réponse.\nBrut: {raw[:300]}")
    chunk = text[s:e + 1]
    # Fast path — well-formed JSON
    try:
        return json.loads(chunk)
    except json.JSONDecodeError:
        pass
    # Fallback — let json_repair fix unescaped quotes, newlines, trailing commas…
    from json_repair import repair_json
    repaired = repair_json(chunk, return_objects=True)
    if isinstance(repaired, dict):
        return repaired
    raise ValueError(f"JSON invalide même après réparation.\nBrut: {raw[:300]}")