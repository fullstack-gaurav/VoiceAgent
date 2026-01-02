"""
Creates one VoiceRAG instance at startup, mounts the REST and WebSocket routers,
and serves the built web UI.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI
from .routers.document_routes import document_router
from .routers.events_routes import event_router
from .routers.health_routes import health_router
import uvicorn
from oraterag.config.loggingconfig import get_logger

logger = get_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # app.state.rag = VoiceRAG(...); await app.state.rag.initialize_storages()
    yield
    # await app.state.rag.finalize_storages()


def create_app() -> FastAPI:
    app = FastAPI(title="Voice RAG", lifespan=lifespan)
    for router in (document_router, event_router, health_router): # query_routes, graph_routes, voice_routes
        app.include_router(router)
    return app


app = create_app()


if __name__ =="__main__":
    uvicorn.run("main:app",
                host = "0.0.0.0",
                port = 8080,
                reload = True
                )