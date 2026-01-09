"""Knowledge graph stored as an undirected NetworkX graph in a GraphML file (LightRAG NetworkXStorage).
"""
import fcntl
import os
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path

import networkx as nx

from oraterag.config.databaseconfig import database_config


class NetworkXGraphStorage:

    def __init__(self, working_dir: str = database_config.GRAPH_STORAGE_DIR,
                 namespace: str = "chunk_entity_relation"):
        self.dir = Path(working_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / f"graph_{namespace}.graphml"
        self.lock_path = self.dir / f".graph_{namespace}.lock"
        self._thread_lock = threading.Lock()
        self.graph = self._load()

    def _load(self) -> nx.Graph:
        return nx.read_graphml(self.path) if self.path.exists() else nx.Graph()

    def _save(self) -> None:
        fd, tmp = tempfile.mkstemp(dir=self.dir, suffix=".graphml.tmp")
        os.close(fd)
        os.chmod(tmp, 0o644)
        nx.write_graphml(self.graph, tmp)
        os.replace(tmp, self.path)

    @contextmanager
    def transaction(self):
        """Exclusive read-modify-write: reload the latest graph, apply changes, save atomically."""
        with self._thread_lock, open(self.lock_path, "w") as lock_file:
            fcntl.flock(lock_file, fcntl.LOCK_EX)
            try:
                self.graph = self._load()
                yield self
                self._save()
            finally:
                fcntl.flock(lock_file, fcntl.LOCK_UN)

    def reload(self) -> None:
        self.graph = self._load()

    def has_node(self, name: str) -> bool:
        return self.graph.has_node(name)

    def get_node(self, name: str) -> dict | None:
        return dict(self.graph.nodes[name]) if self.graph.has_node(name) else None

    def upsert_node(self, name: str, data: dict) -> None:
        self.graph.add_node(name, **data)

    def get_edge(self, source: str, target: str) -> dict | None:
        return dict(self.graph.edges[source, target]) if self.graph.has_edge(source, target) else None

    def upsert_edge(self, source: str, target: str, data: dict) -> None:
        self.graph.add_edge(source, target, **data)

    def node_degree(self, name: str) -> int:
        return self.graph.degree(name) if self.graph.has_node(name) else 0

    def get_node_edges(self, name: str) -> list[tuple[str, str, dict]]:
        if not self.graph.has_node(name):
            return []
        return [(u, v, dict(d)) for u, v, d in self.graph.edges(name, data=True)]

    def search_nodes(self, query: str, limit: int = 20) -> list[str]:
        q = query.lower()
        return [n for n in self.graph.nodes if q in n.lower()][:limit]

    def stats(self) -> dict:
        types: dict[str, int] = {}
        for _, data in self.graph.nodes(data=True):
            t = data.get("entity_type", "UNKNOWN")
            types[t] = types.get(t, 0) + 1
        return {
            "path": str(self.path),
            "nodes": self.graph.number_of_nodes(),
            "edges": self.graph.number_of_edges(),
            "entity_types": dict(sorted(types.items(), key=lambda kv: -kv[1])),
        }
