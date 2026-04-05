# shared/ollama_client.py
# Client Ollama unique — utilisé par core/ (sync) et api/ (async)
# Deux interfaces :
#   generate()       → sync  (pour scripts, tests, CLI)
#   generate_async() → async (pour FastAPI, parallélisme)

import time
from typing import Optional

import httpx
import requests

from config.config import (
    OLLAMA_URL, TIMEOUT_CONNECT, TIMEOUT_READ, WARMUP_TIMEOUT
)

# ---------------------------------------------------------------------------
# Sync (utilisé par core/pipeline.py en mode CLI)
# ---------------------------------------------------------------------------

def generate(
    model:       str,
    prompt:      str,
    image_b64:   Optional[str] = None,
    temperature: float         = 0.2,
    max_tokens:  int           = 1024,
    top_k:       Optional[int] = 40,
    top_p:       Optional[float] = 0.9,
) -> str:
    payload = _build_payload(model, prompt, image_b64, temperature, max_tokens, top_k, top_p)
    try:
        r = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json    = payload,
            timeout = (TIMEOUT_CONNECT, TIMEOUT_READ),
        )
       
        r.raise_for_status()
        return r.json().get("response", "").strip()
    except requests.Timeout:
        raise RuntimeError(f"Timeout sur '{model}' ({TIMEOUT_READ}s)")
    except requests.RequestException as e:
        raise RuntimeError(f"Ollama sync error ({model}): {e}")


def warmup(model: str) -> None:
    """Charge le modèle en RAM (sync). Utilisé au démarrage CLI."""
    print(f"   ⏳ Chargement de '{model}'…")
    payload = {
        "model": model, "prompt": "ok", "stream": True,
        "keep_alive": -1, "options": {"num_predict": 1, "temperature": 0},
    }
    #👉 Keep alive model in memory indefinitely
    deadline = time.time() + WARMUP_TIMEOUT
    while time.time() < deadline:
        try:
            with requests.post(
                f"{OLLAMA_URL}/api/generate",
                json=payload, stream=True,
                timeout=(TIMEOUT_CONNECT, WARMUP_TIMEOUT),
            ) as r:
                if r.status_code == 200:
                    for _ in r.iter_lines():
                        print(f"   ✅ '{model}' prêt")
                        return
        except requests.RequestException:
            pass
        time.sleep(3)
    raise RuntimeError(f"'{model}' n'a pas répondu en {WARMUP_TIMEOUT}s")

# Useful for: debugging, UI dropdowns returning list of available models, etc.
def list_models() -> list[str]:
    try:
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=10)
        r.raise_for_status()
        return [m["name"] for m in r.json().get("models", [])]
    except requests.RequestException:
        return []


# ---------------------------------------------------------------------------
# Async (utilisé par api/ — ne bloque pas le thread FastAPI)
# ---------------------------------------------------------------------------

_async_timeout = httpx.Timeout(
    connect = TIMEOUT_CONNECT,
    read    = TIMEOUT_READ,
    write   = 30.0,
    pool    = 5.0,
)


async def generate_async(
    model:       str,
    prompt:      str,
    image_b64:   Optional[str] = None,
    temperature: float         = 0.2,
    max_tokens:  int           = 1024,
    top_k:       Optional[int] = 40,
    top_p:       Optional[float] = 0.9,
) -> str:
    payload = _build_payload(model, prompt, image_b64, temperature, max_tokens, top_k, top_p)
    async with httpx.AsyncClient(timeout=_async_timeout) as client:
        #👉 Non-blocking HTTP client
        try:
            r = await client.post(f"{OLLAMA_URL}/api/generate", json=payload)
            if r.status_code==404:
            # C'est ici que vous verrez le vrai message (ex: "model does not support images")
                print(f"----DÉTAIL ERREUR OLLAMA----: {r.text}") 
            #don’t block the server
            r.raise_for_status()
            return r.json().get("response", "").strip()
        except httpx.TimeoutException:
            raise RuntimeError(f"Timeout async sur '{model}' ({TIMEOUT_READ}s)")
        except httpx.HTTPError as e:
            raise RuntimeError(f"Ollama async error ({model}): {e}")


async def warmup_async(model: str) -> bool:
    """Charge le modèle en RAM (async). Utilisé au démarrage FastAPI."""
    payload = {
        "model": model, "prompt": "ok", "stream": False,
        "keep_alive": -1, "options": {"num_predict": 1, "temperature": 0},
    }
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(WARMUP_TIMEOUT)
        ) as client:
            r = await client.post(f"{OLLAMA_URL}/api/generate", json=payload)
            return r.status_code == 200
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _build_payload(
    model: str, prompt: str,
    image_b64: Optional[str],
    temperature: float,
    max_tokens: int,
    top_k: Optional[int] = 40,
    top_p: Optional[float] = 0.9,
) -> dict:
    payload: dict = {
        "model":      model,
        "prompt":     prompt,
        "stream":     False,
        "keep_alive": -1,
        "options": {
            "temperature": temperature,
            "num_predict": max_tokens,
            "top_k": top_k,
            "top_p": top_p,
        },
    }
    if image_b64:
        payload["images"] = [image_b64]
    return payload