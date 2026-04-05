# core/structuring.py
# Étape 4 — Structuration des connaissances

import json
from typing import Optional

from config.config import LLM_MODEL
from shared.models import KnowledgeStructure
import shared.ollama_client as ollama

from core.prompts import get_structuring_prompt

# ---------------------------------------------------------------------------
# Sync
# ---------------------------------------------------------------------------

def structure(text: str, note_type: Optional[str] = None) -> KnowledgeStructure:
    # On ignore note_type s'il est combiné, sauf si l'utilisateur veut forcer
    prompt = get_structuring_prompt(text)
    
    data = _parse(ollama.generate(
        model       = LLM_MODEL,
        prompt      = prompt,
        temperature = 0.2,
        max_tokens  = 1024,
        top_k=40,
        top_p=0.8
    ))
    
    # Si l'utilisateur a forcé un type, on le garde, sinon on prend celui détecté par le LLM
    final_type = note_type or data.get("note_type", "generic")
    return _to_model(data, final_type)


# ---------------------------------------------------------------------------
# Async
# ---------------------------------------------------------------------------

async def structure_async(text: str, note_type: Optional[str] = None) -> KnowledgeStructure:
    prompt = get_structuring_prompt(text)

    data = _parse(await ollama.generate_async(
        model       = LLM_MODEL,
        prompt      = prompt,
        temperature = 0.2,
        max_tokens  = 1024,
        top_k=40,
        top_p=0.8
    ))
    
    final_type = note_type or data.get("note_type", "generic")
    return _to_model(data, final_type)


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