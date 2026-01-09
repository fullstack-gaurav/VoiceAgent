"""Turn the LLM's delimited rows into ExtractedEntity / ExtractedRelation objects.
"""
import re

from oraterag.config.loggingconfig import get_logger
from oraterag.domain.rag.extraction.prompts import COMPLETION_DELIMITER, GRAPH_FIELD_SEP, TUPLE_DELIMITER
from oraterag.domain.rag.extraction.schema import ExtractedEntity, ExtractedRelation

logger = get_logger(__name__)

ENTITY_NAME_MAX_LENGTH = 256
_WRAPPING_CHARS = "\"'`()[]<> "


def _clean(text: str, multiline: bool = False) -> str:
    text = text.strip().strip(_WRAPPING_CHARS)
    # The graph uses GRAPH_FIELD_SEP to join merged values, so it must never appear inside a value.
    text = text.replace(GRAPH_FIELD_SEP, " ")
    if not multiline:
        text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_entity_name(name: str) -> str:
    return _clean(name)[:ENTITY_NAME_MAX_LENGTH]


def normalize_entity_type(entity_type: str) -> str:
    cleaned = re.sub(r"[^\w]", "", _clean(entity_type))
    return cleaned or "Other"


def parse_extraction_output(output: str, chunk_id: str, file_path: str
                            ) -> tuple[list[ExtractedEntity], list[ExtractedRelation]]:
    entities: list[ExtractedEntity] = []
    relations: list[ExtractedRelation] = []

    for line in output.replace(COMPLETION_DELIMITER, "\n").splitlines():
        parts = [p.strip() for p in line.strip().strip("`").split(TUPLE_DELIMITER)]
        if len(parts) < 4:
            continue
        record_type = parts[0].strip(_WRAPPING_CHARS).lower()

        # LLMs sometimes label a 5-field relation row as "entity"; the field count decides.
        if record_type.startswith("relation") or (record_type == "entity" and len(parts) == 5):
            relation = _to_relation(parts, chunk_id, file_path)
            if relation:
                relations.append(relation)
        elif record_type == "entity" and len(parts) == 4:
            entity = _to_entity(parts, chunk_id, file_path)
            if entity:
                entities.append(entity)
        else:
            logger.debug(f"{chunk_id}: skipped malformed row: {line[:200]}")

    return entities, relations


def _to_entity(parts: list[str], chunk_id: str, file_path: str) -> ExtractedEntity | None:
    name = normalize_entity_name(parts[1])
    description = _clean(parts[3], multiline=True)
    if not name or not description:
        return None
    return ExtractedEntity(
        name=name,
        entity_type=normalize_entity_type(parts[2]),
        description=description,
        source_id=chunk_id,
        file_path=file_path,
    )


def _to_relation(parts: list[str], chunk_id: str, file_path: str) -> ExtractedRelation | None:
    if len(parts) != 5:
        return None
    source, target = normalize_entity_name(parts[1]), normalize_entity_name(parts[2])
    description = _clean(parts[4], multiline=True)
    if not source or not target or source == target or not description:
        return None
    keywords = _clean(parts[3]).replace("，", ",")
    return ExtractedRelation(
        source=source,
        target=target,
        keywords=keywords,
        description=description,
        source_id=chunk_id,
        file_path=file_path,
    )
