# api/app.py
# Création de l'app FastAPI — uniquement middleware, routers, startup.
# Zéro logique métier ici.

import asyncio

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shared.config import OCR_MODEL, LLM_MODEL
from shared.ollama_client import warmup_async
from api.routes import generate, jobs, stats


def create_app() -> FastAPI:
    app = FastAPI(
        title       = "StudyAI API",
        description = "Photo de notes → Flashcards + Quiz (Qwen2.5-VL + Llama 3.2)",
        version     = "2.0.0",
        docs_url    = "/docs",
        redoc_url   = "/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins  = ["*"],   # restreindre en production
        allow_methods  = ["*"],
        allow_headers  = ["*"],
    )

    app.include_router(generate.router)
    app.include_router(jobs.router)
    app.include_router(stats.router)
    
    @app.on_event("startup")
    async def _startup():
        """Warm-up des deux modèles au démarrage du serveur."""
        print("🔥 Warming up models…")
        results = await asyncio.gather(
            warmup_async(OCR_MODEL),
            warmup_async(LLM_MODEL),
            return_exceptions=True,
        )
        for model, ok in zip([OCR_MODEL, LLM_MODEL], results):
            icon = "✅" if ok is True else "⚠️"
            print(f"   {icon} {model}")

    return app


# Instance utilisée par uvicorn
app = create_app()