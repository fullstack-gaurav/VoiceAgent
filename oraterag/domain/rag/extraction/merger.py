"""Merge new extractions into the existing graph (LightRAG merge_nodes_and_edges).

Call inside NetworkXGraphStorage.transaction() so read-merge-write is atomic.
"""
import json
from collections import Counter
from datetime import datetime, timezone

from oraterag.config.llmconfig import llm_config
from oraterag.config.loggingconfig import get_logger
from oraterag.domain.rag.extraction import prompts
from oraterag.domain.rag.extraction.prompts import GRAPH_FIELD_SEP
from oraterag.domain.rag.extraction.schema import ExtractedEntity, ExtractedRelation
from oraterag.infra.kg.networkx_graph import NetworkXGraphStorage
from oraterag.infra.llm.base import BaseLLM

logger = get_logger(__name__)

MAX_SOURCE_IDS = 200
MAX_FILE_PATHS = 75
UNKNOWN_TYPE = "UNKNOWN"


def _split(value: str | None) -> list[str]:
    return [v for v in (value or "").split(GRAPH_FIELD_SEP) if v.strip()]


def _union(existing: list[str], new: list[str], limit: int) -> list[str]:
    """Order-preserving union; when over the limit keep the most recent entries."""
    merged = list(dict.fromkeys(existing + new))
    return merged[-limit:]


def _approx_tokens(text: str) -> int:
    return len(text) // 4


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class KnowledgeGraphMerger:

    def __init__(self, graph: NetworkXGraphStorage, llm: BaseLLM,
                 language: str = llm_config.EXTRACTION_LANGUAGE):
        self.graph = graph
        self.llm = llm
        self.language = language

    def merge_entity(self, name: str, new: list[ExtractedEntity]) -> dict:
        existing = self.graph.get_node(name) or {}

        types = [e.entity_type for e in new]
        if existing.get("entity_type") and existing["entity_type"] != UNKNOWN_TYPE:
            types.append(existing["entity_type"])
        known = [t for t in types if t != UNKNOWN_TYPE]
        entity_type = Counter(known or types).most_common(1)[0][0]

        fragments = _union(_split(existing.get("description")), [e.description for e in new], limit=10_000)
        data = {
            "entity_id": name,
            "entity_type": entity_type,
            "description": self._summarize("Entity", name, fragments),
            "source_id": GRAPH_FIELD_SEP.join(
                _union(_split(existing.get("source_id")), [e.source_id for e in new], MAX_SOURCE_IDS)),
            "file_path": GRAPH_FIELD_SEP.join(
                _union(_split(existing.get("file_path")), [e.file_path for e in new], MAX_FILE_PATHS)),
            "created_at": existing.get("created_at", _now()),
            "updated_at": _now(),
        }
        self.graph.upsert_node(name, data)
        return data

    def merge_relation(self, source: str, target: str, new: list[ExtractedRelation]) -> tuple[dict, list[dict]]:
        """Returns (edge data, data of placeholder nodes created for missing endpoints)."""
        existing = self.graph.get_edge(source, target) or {}

        fragments = _union(_split(existing.get("description")), [r.description for r in new], limit=10_000)
        keywords = _union(
            [k.strip() for k in (existing.get("keywords") or "").split(",") if k.strip()],
            [k.strip() for r in new for k in r.keywords.split(",") if k.strip()],
            limit=50,
        )
        source_ids = _union(_split(existing.get("source_id")), [r.source_id for r in new], MAX_SOURCE_IDS)
        file_paths = _union(_split(existing.get("file_path")), [r.file_path for r in new], MAX_FILE_PATHS)

        data = {
            "src_id": source,
            "tgt_id": target,
            "weight": float(existing.get("weight", 0.0)) + sum(r.weight for r in new),
            "description": self._summarize("Relation", f"{source} - {target}", fragments),
            "keywords": ",".join(keywords),
            "source_id": GRAPH_FIELD_SEP.join(source_ids),
            "file_path": GRAPH_FIELD_SEP.join(file_paths),
            "created_at": existing.get("created_at", _now()),
            "updated_at": _now(),
        }

        placeholders = []
        for endpoint in (source, target):
            if not self.graph.has_node(endpoint):
                node = {
                    "entity_id": endpoint,
                    "entity_type": UNKNOWN_TYPE,
                    "description": data["description"],
                    "source_id": data["source_id"],
                    "file_path": data["file_path"],
                    "created_at": _now(),
                    "updated_at": _now(),
                }
                self.graph.upsert_node(endpoint, node)
                placeholders.append(node)

        self.graph.upsert_edge(source, target, data)
        return data, placeholders

    def _summarize(self, description_type: str, name: str, fragments: list[str]) -> str:
        if len(fragments) <= 1:
            return fragments[0] if fragments else ""

        joined = GRAPH_FIELD_SEP.join(fragments)
        if (len(fragments) < llm_config.FORCE_LLM_SUMMARY_ON_MERGE
                and _approx_tokens(joined) < llm_config.SUMMARY_MAX_TOKENS):
            return joined

        prompt = prompts.SUMMARIZE_DESCRIPTIONS_PROMPT.format(
            description_type=description_type,
            description_name=name,
            description_list="\n".join(json.dumps({"Description": f}, ensure_ascii=False) for f in fragments),
            summary_length=llm_config.SUMMARY_LENGTH_RECOMMENDED,
            language=self.language,
        )
        try:
            summary = self.llm.complete(prompt).strip()
            logger.info(f"Summarized {len(fragments)} descriptions for {description_type.lower()} '{name}'")
            return summary or joined
        except Exception as exc:
            logger.warning(f"Summary failed for '{name}', keeping raw descriptions: {exc}")
            return joined
