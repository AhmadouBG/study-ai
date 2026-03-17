# shared/config.py
# Toutes les constantes du projet — importé par core/ ET api/
# Ne contient aucune logique métier, seulement des valeurs.

import os

# ── Ollama ────────────────────────────────────────────────────────────────
OLLAMA_URL      = os.getenv("OLLAMA_URL",   "http://localhost:11434")
OCR_MODEL       = os.getenv("OCR_MODEL",    "qwen2.5vl:latest")
LLM_MODEL       = os.getenv("LLM_MODEL",    "llama2:latest")

# ── Timeouts ─────────────────────────────────────────────────────────────
TIMEOUT_CONNECT = float(os.getenv("TIMEOUT_CONNECT", "10"))
TIMEOUT_READ    = float(os.getenv("TIMEOUT_READ",    "300"))
WARMUP_TIMEOUT  = float(os.getenv("WARMUP_TIMEOUT",  "180"))

# ── Image ─────────────────────────────────────────────────────────────────
MAX_IMAGE_PX    = int(os.getenv("MAX_IMAGE_PX", "1024"))

# ── MongoDB (pour plus tard) ──────────────────────────────────────────────
MONGO_URI       = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB        = os.getenv("MONGO_DB",  "studyai")