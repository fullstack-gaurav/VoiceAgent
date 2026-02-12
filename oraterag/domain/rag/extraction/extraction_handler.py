"""Entity & relationship extraction pipeline (LightRAG-style):

    chunks -> LLM extraction + gleaning (per chunk, parallel)
           -> merge into the knowledge graph (NetworkX / GraphML)
           -> embed merged entities and relations into the vector store
              ("entities" and "relationships" namespaces)
"""
import hashlib
from collections import defaultdict

from oraterag.config.llmconfig import llm_config
from oraterag.config.loggingconfig import get_logger
from oraterag.domain.rag.embedding.base import BaseEmbedder
from oraterag.domain.rag.embedding import openai_embedder  # noqa: F401  (registers the provider)
from oraterag.domain.rag.extraction.extractor import EntityExtractor
from oraterag.domain.rag.extraction.merger import KnowledgeGraphMerger
from oraterag.domain.rag.extraction.schema import ExtractionResult
from oraterag.infra.kg.networkx_graph import NetworkXGraphStorage
from oraterag.infra.kg.neo4j_graph import get_neo4j_sync
from oraterag.infra.llm.base import BaseLLM
from oraterag.infra.llm import openai_llm  # noqa: F401  (registers the provider)
from oraterag.infra.vectorstore.vectordb import vector_database

logger = get_logger(__name__)

ENTITIES_NAMESPACE = "entities"
RELATIONSHIPS_NAMESPACE = "relationships"
MAX_METADATA_DESCRIPTION_CHARS = 8000

_graph: NetworkXGraphStorage | None = None


def get_graph() -> NetworkXGraphStorage:
    global _graph
    if _graph is None:
        _graph = NetworkXGraphStorage()
    return _graph


def entity_vector_id(name: str) -> str:
    return "ent-" + hashlib.md5(name.encode("utf-8")).hexdigest()


def relation_vector_id(source: str, target: str) -> str:
    a, b = sorted((source, target))
    return "rel-" + hashlib.md5(f"{a}{b}".encode("utf-8")).hexdigest()


class ExtractionHandler:
    @staticmethod
    def handler(chunks, document_id: str, run_id: str, file_path: str = "unknown_source",
                llm: BaseLLM | None = None, graph: NetworkXGraphStorage | None = None,
                vector_store=vector_database,
                embedding_provider: str = llm_config.EMBEDDING_PROVIDER) -> ExtractionResult:
        llm = llm or BaseLLM.create(llm_config.LLM_PROVIDER)
        graph = graph or get_graph()

        chunk_results, failed = EntityExtractor(llm).extract_chunks(chunks, document_id, file_path)

        entities_by_name = defaultdict(list)
        relations_by_key = defaultdict(list)
        for result in chunk_results:
            for entity in result.entities:
                entities_by_name[entity.name].append(entity)
            for relation in result.relations:
                relations_by_key[relation.key].append(relation)

        merger = KnowledgeGraphMerger(graph, llm)
        with graph.transaction():
            nodes = [merger.merge_entity(name, items) for name, items in entities_by_name.items()]
            edges = []
            for (source, target), items in relations_by_key.items():
                edge, placeholders = merger.merge_relation(source, target, items)
                edges.append(edge)
                nodes.extend(placeholders)

        _sync_neo4j(nodes, edges)
        _index_vectors(nodes, edges, vector_store, embedding_provider)

        result = ExtractionResult(
            entities_extracted=sum(len(v) for v in entities_by_name.values()),
            relations_extracted=sum(len(v) for v in relations_by_key.values()),
            entities_upserted=len(nodes),
            relations_upserted=len(edges),
            failed_chunks=failed,
        )
        logger.info(f"{document_id}: extraction done {result}")
        return result


def _sync_neo4j(nodes: list[dict], edges: list[dict]) -> None:
    """Best-effort mirror into Neo4j; the GraphML file stays the source of truth."""
    try:
        neo4j = get_neo4j_sync()
        if neo4j and (nodes or edges):
            neo4j.upsert_nodes(nodes)
            neo4j.upsert_edges(edges)
    except Exception as exc:
        logger.warning(f"Neo4j sync failed (run `graph sync-neo4j` later to catch up): {exc}")


def _index_vectors(nodes: list[dict], edges: list[dict], vector_store, embedding_provider: str) -> None:
    if not nodes and not edges:
        return

    entity_contents = [f"{n['entity_id']}\n{n['description']}" for n in nodes]
    relation_contents = [f"{e['keywords']}\t{e['src_id']}\n{e['tgt_id']}\n{e['description']}" for e in edges]

    embedder = BaseEmbedder.create(embedding_provider)
    vectors = embedder.embed(entity_contents + relation_contents)
    entity_vectors, relation_vectors = vectors[:len(nodes)], vectors[len(nodes):]

    if nodes:
        vector_store.insert_many([
            (entity_vector_id(n["entity_id"]), vec, {
                "entity_name": n["entity_id"],
                "entity_type": n["entity_type"],
                "description": n["description"][:MAX_METADATA_DESCRIPTION_CHARS],
                "source_id": n["source_id"],
                "file_path": n["file_path"],
            })
            for n, vec in zip(nodes, entity_vectors)
        ], namespace=ENTITIES_NAMESPACE)

    if edges:
        vector_store.insert_many([
            (relation_vector_id(e["src_id"], e["tgt_id"]), vec, {
                "src_id": e["src_id"],
                "tgt_id": e["tgt_id"],
                "keywords": e["keywords"],
                "weight": e["weight"],
                "description": e["description"][:MAX_METADATA_DESCRIPTION_CHARS],
                "source_id": e["source_id"],
                "file_path": e["file_path"],
            })
            for e, vec in zip(edges, relation_vectors)
        ], namespace=RELATIONSHIPS_NAMESPACE)
