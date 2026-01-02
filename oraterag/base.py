"""Core data classes and storage interfaces (mirrors LightRAG base.py).

Every storage backend in voicerag/kg implements one of the ABCs below, so the
core never depends on a specific database.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal

QueryMode = Literal["local", "global", "hybrid", "naive", "mix", "bypass"]


@dataclass
class QueryParam:
    mode: QueryMode = "mix"
    top_k: int = 20
    chunk_top_k: int = 10
    max_entity_tokens: int = 4000
    max_relation_tokens: int = 4000
    max_total_tokens: int = 12000
    stream: bool = False
    only_need_context: bool = False
    enable_rerank: bool = False
    conversation_history: list[dict[str, str]] = field(default_factory=list)
    history_turns: int = 3
    user_prompt: str | None = None
    hl_keywords: list[str] = field(default_factory=list)
    ll_keywords: list[str] = field(default_factory=list)
    response_style: Literal["text", "spoken"] = "text"
    max_spoken_sentences: int = 4


@dataclass
class StorageNameSpace(ABC):
    namespace: str
    workspace: str
    global_config: dict[str, Any]

    async def initialize(self) -> None: ...

    async def finalize(self) -> None: ...

    @abstractmethod
    async def index_done_callback(self) -> None:
        """Persist pending writes after an indexing batch."""

    @abstractmethod
    async def drop(self) -> dict[str, str]:
        """Delete all data in this namespace."""


@dataclass
class BaseKVStorage(StorageNameSpace, ABC):
    @abstractmethod
    async def get_by_id(self, id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    async def get_by_ids(self, ids: list[str]) -> list[dict[str, Any] | None]: ...

    @abstractmethod
    async def filter_keys(self, keys: set[str]) -> set[str]:
        """Return the keys that do not exist yet."""

    @abstractmethod
    async def upsert(self, data: dict[str, dict[str, Any]]) -> None: ...

    @abstractmethod
    async def delete(self, ids: list[str]) -> None: ...


@dataclass
class BaseVectorStorage(StorageNameSpace, ABC):
    embedding_func: Any = None
    meta_fields: set[str] = field(default_factory=set)
    cosine_better_than_threshold: float = 0.2

    @abstractmethod
    async def query(self, query: str, top_k: int) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def upsert(self, data: dict[str, dict[str, Any]]) -> None: ...

    @abstractmethod
    async def delete(self, ids: list[str]) -> None: ...

    @abstractmethod
    async def delete_entity(self, entity_name: str) -> None: ...

    @abstractmethod
    async def delete_entity_relation(self, entity_name: str) -> None: ...


@dataclass
class BaseGraphStorage(StorageNameSpace, ABC):
    @abstractmethod
    async def has_node(self, node_id: str) -> bool: ...

    @abstractmethod
    async def has_edge(self, src: str, tgt: str) -> bool: ...

    @abstractmethod
    async def node_degree(self, node_id: str) -> int: ...

    @abstractmethod
    async def get_node(self, node_id: str) -> dict[str, str] | None: ...

    @abstractmethod
    async def get_edge(self, src: str, tgt: str) -> dict[str, str] | None: ...

    @abstractmethod
    async def get_node_edges(self, node_id: str) -> list[tuple[str, str]] | None: ...

    @abstractmethod
    async def upsert_node(self, node_id: str, node_data: dict[str, str]) -> None: ...

    @abstractmethod
    async def upsert_edge(self, src: str, tgt: str, edge_data: dict[str, str]) -> None: ...

    @abstractmethod
    async def delete_node(self, node_id: str) -> None: ...

    @abstractmethod
    async def get_knowledge_graph(
        self, node_label: str, max_depth: int = 3, max_nodes: int = 1000
    ) -> Any:
        """Return a subgraph (types.KnowledgeGraph) for the UI visualizer."""


class DocStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


@dataclass
class DocProcessingStatus:
    content_summary: str
    content_length: int
    file_path: str
    status: DocStatus
    created_at: str
    updated_at: str
    chunks_count: int | None = None
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class DocStatusStorage(BaseKVStorage, ABC):
    @abstractmethod
    async def get_status_counts(self) -> dict[str, int]: ...

    @abstractmethod
    async def get_docs_by_status(self, status: DocStatus) -> dict[str, DocProcessingStatus]: ...
