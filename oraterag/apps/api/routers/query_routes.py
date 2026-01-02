"""Query routes: POST /query, POST /query/stream, POST /query/data (context only)."""

from fastapi import APIRouter

router = APIRouter(prefix="/query", tags=["query"])
