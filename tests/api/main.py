"""Minimal app exposing only the SSE router, for manual testing.

Run:  uvicorn tests.api.service:app --port 8000
"""

from fastapi import FastAPI

from oraterag.apps.api.routers.events_routes import event_router

app = FastAPI()
app.include_router(event_router)
