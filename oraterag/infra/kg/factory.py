"""Storage factory: maps storage names from config to implementation classes (lazy import)."""

from __future__ import annotations

import importlib
from typing import Any

STORAGES: dict[str, str] = {
    "JsonKVStorage": ".kg.json_kv_impl",
    "JsonDocStatusStorage": ".kg.json_doc_status_impl",
    "NanoVectorDBStorage": ".kg.nano_vector_db_impl",
    "NetworkXStorage": ".kg.networkx_impl",
    "FaissVectorDBStorage": ".kg.faiss_impl",
    "PGKVStorage": ".kg.postgres_impl",
    "PGVectorStorage": ".kg.postgres_impl",
    "PGGraphStorage": ".kg.postgres_impl",
    "PGDocStatusStorage": ".kg.postgres_impl",
    "Neo4JStorage": ".kg.neo4j_impl",
}


def get_storage_class(name: str) -> type[Any]:
    if name not in STORAGES:
        raise ValueError(f"Unknown storage: {name}")
    module = importlib.import_module(STORAGES[name], package="voicerag")
    return getattr(module, name)
