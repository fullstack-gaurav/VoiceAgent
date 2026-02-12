"""Mirror the knowledge graph into Neo4j so it can be explored live in the Neo4j Browser (localhost:7474).

Nodes:  (:Entity:<EntityType> {entity_id, entity_type, description, source_id, file_path, ...})
Edges:  (:Entity)-[:RELATED {keywords, weight, description, source_id, ...}]-(:Entity)
"""
import re

import networkx as nx
from neo4j import GraphDatabase

from oraterag.config.databaseconfig import database_config
from oraterag.config.loggingconfig import get_logger

logger = get_logger(__name__)

BATCH_SIZE = 500

_UPSERT_NODES = """
UNWIND $rows AS row
MERGE (n:Entity {entity_id: row.entity_id})
SET n += row.props
WITH n, row
REMOVE n:$([l IN labels(n) WHERE l <> 'Entity'])
SET n:$(row.type_label)
"""

_UPSERT_EDGES = """
UNWIND $rows AS row
MATCH (a:Entity {entity_id: row.src}), (b:Entity {entity_id: row.tgt})
MERGE (a)-[r:RELATED]-(b)
SET r += row.props
"""


def _type_label(entity_type: str | None) -> str:
    return re.sub(r"\W", "", entity_type or "") or "UNKNOWN"


class Neo4jGraphSync:

    def __init__(self, uri: str, username: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(username, password))
        self.driver.verify_connectivity()
        self.driver.execute_query(
            "CREATE CONSTRAINT entity_id_unique IF NOT EXISTS FOR (n:Entity) REQUIRE n.entity_id IS UNIQUE"
        )

    def upsert_nodes(self, nodes: list[dict]) -> None:
        rows = [{"entity_id": n["entity_id"], "type_label": _type_label(n.get("entity_type")), "props": n}
                for n in nodes]
        for start in range(0, len(rows), BATCH_SIZE):
            self.driver.execute_query(_UPSERT_NODES, rows=rows[start:start + BATCH_SIZE])

    def upsert_edges(self, edges: list[dict]) -> None:
        rows = [{"src": e["src_id"], "tgt": e["tgt_id"], "props": e} for e in edges]
        for start in range(0, len(rows), BATCH_SIZE):
            self.driver.execute_query(_UPSERT_EDGES, rows=rows[start:start + BATCH_SIZE])

    def sync_graph(self, graph: nx.Graph) -> tuple[int, int]:
        """Push every node and edge of a NetworkX graph (used to backfill existing data)."""
        nodes = [{**data, "entity_id": name} for name, data in graph.nodes(data=True)]
        edges = [{**data, "src_id": u, "tgt_id": v} for u, v, data in graph.edges(data=True)]
        self.upsert_nodes(nodes)
        self.upsert_edges(edges)
        return len(nodes), len(edges)

    def close(self) -> None:
        self.driver.close()


_sync: Neo4jGraphSync | None = None


def get_neo4j_sync() -> Neo4jGraphSync | None:
    """Shared client, or None when Neo4j isn't configured."""
    global _sync
    if _sync is None and database_config.NEO4J_URI:
        _sync = Neo4jGraphSync(database_config.NEO4J_URI, database_config.NEO4J_USERNAME,
                               database_config.NEO4J_PASSWORD)
    return _sync
