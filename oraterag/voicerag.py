"""VoiceRAG orchestrator (mirrors LightRAG lightrag.py).

Holds configuration, builds storages via kg.factory, and exposes the public
insert / delete / query API used by the server and examples.
"""


from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from typing import Any

from .base import QueryParam


@dataclass
class VoiceRAG:
    working_dir: str = "./data/rag_storage"
    workspace: str = ""

    kv_storage: str = "JsonKVStorage"
    vector_storage: str = "NanoVectorDBStorage"
    graph_storage: str = "NetworkXStorage"
    doc_status_storage: str = "JsonDocStatusStorage"

    chunker: str = "token_size"
    chunk_token_size: int = 1200
    chunk_overlap_token_size: int = 100
    entity_extract_max_gleaning: int = 1

    llm_model_func: Callable[..., Any] | None = None
    embedding_func: Callable[..., Any] | None = None
    llm_roles: dict[str, Callable[..., Any]] = field(default_factory=dict)
    rerank_model_func: Callable[..., Any] | None = None

    enable_llm_cache: bool = True
    max_parallel_insert: int = 2
    addon_params: dict[str, Any] = field(default_factory=dict)

    async def initialize_storages(self) -> None:
        """Create full_docs, text_chunks, llm_cache (KV), entities/relations/chunks (vector),
        chunk_entity_relation (graph) and doc_status stores, then initialize each."""
        raise NotImplementedError

    async def finalize_storages(self) -> None:
        raise NotImplementedError

    async def ainsert(
        self,
        input: str | list[str],
        ids: list[str] | None = None,
        file_paths: list[str] | None = None,
    ) -> str:
        """Enqueue documents and run the ingestion pipeline. Returns a track id."""
        raise NotImplementedError

    async def ainsert_file(self, path: str) -> str:
        """Parse a file (text, PDF, DOCX, audio/video) and insert it."""
        raise NotImplementedError

    async def adelete_by_doc_id(self, doc_id: str) -> None:
        """Remove a document's chunks and any entities/edges no other document supports."""
        raise NotImplementedError

    async def aquery(self, query: str, param: QueryParam | None = None) -> str:
        raise NotImplementedError

    async def aquery_stream(
        self, query: str, param: QueryParam | None = None
    ) -> AsyncIterator[str]:
        """Stream answer tokens; used by the voice session to feed TTS sentence by sentence."""
        raise NotImplementedError
        yield ""

    async def aquery_data(self, query: str, param: QueryParam | None = None) -> dict[str, Any]:
        """Return retrieved entities, relations, chunks and citations without calling the LLM."""
        raise NotImplementedError
