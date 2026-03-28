# api/app.py
# Création de l'app FastAPI — uniquement middleware, routers, startup.
# Zéro logique métier ici.

import asyncio

from fastapi import FastAPI
from fastapi.concurrency import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware

from config.config import LLM_MODEL, OCR_MODEL
from shared.ollama_client import warmup_async
from api.routes import generate, jobs, stats


def create_app() -> FastAPI:
    app = FastAPI(
        title       = "StudyAI API",
        description = "Photo de notes → Quiz (Qwen2.5-V)",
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
    
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # --- LOGIQUE DE STARTUP (Avant le yield) ---
        print("🔥 Warming up models…")
        
        # Exécution du warm-up des modèles
        import asyncio
        results = await asyncio.gather(
            warmup_async(OCR_MODEL),
            warmup_async(LLM_MODEL)
        )
        
        # Affichage des résultats
        for model, ok in zip([OCR_MODEL, LLM_MODEL], results):
            icon = "✅" if ok else "⚠️"
            print(f" {icon} {model}")

        yield  # Le serveur tourne et accepte des requêtes ici
    # --- LOGIQUE DE SHUTDOWN (Après le yield) ---
    # Ajoutez ici votre code de nettoyage si nécessaire (ex: fermeture de DB)

    return app


# Instance utilisée par uvicorn
app = create_app()