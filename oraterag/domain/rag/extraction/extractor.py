"""Per-chunk LLM extraction with gleaning (LightRAG operate.extract_entities).
"""
from concurrent.futures import ThreadPoolExecutor

from oraterag.config.llmconfig import llm_config
from oraterag.config.loggingconfig import get_logger
from oraterag.domain.rag.extraction import prompts
from oraterag.domain.rag.extraction.record_parser import parse_extraction_output
from oraterag.domain.rag.extraction.schema import ChunkExtraction
from oraterag.infra.llm.base import BaseLLM

logger = get_logger(__name__)


class EntityExtractor:

    def __init__(self, llm: BaseLLM,
                 max_gleaning: int = llm_config.EXTRACTION_MAX_GLEANING,
                 language: str = llm_config.EXTRACTION_LANGUAGE,
                 entity_types_guidance: str = prompts.DEFAULT_ENTITY_TYPES_GUIDANCE,
                 max_workers: int = llm_config.EXTRACTION_MAX_WORKERS):
        self.llm = llm
        self.max_gleaning = max_gleaning
        self.max_workers = max_workers
        self.prompt_vars = {
            "tuple_delimiter": prompts.TUPLE_DELIMITER,
            "completion_delimiter": prompts.COMPLETION_DELIMITER,
            "max_total_records": llm_config.EXTRACTION_MAX_RECORDS,
            "max_entity_records": llm_config.EXTRACTION_MAX_ENTITIES,
            "language": language,
        }
        examples = prompts.EXTRACTION_EXAMPLE.format(**self.prompt_vars)
        self.system_prompt = prompts.EXTRACTION_SYSTEM_PROMPT.format(
            **self.prompt_vars, entity_types_guidance=entity_types_guidance, examples=examples
        )

    def extract_chunks(self, chunks, document_id: str, file_path: str) -> tuple[list[ChunkExtraction], list[str]]:
        """Extract every chunk in parallel. Returns (results, ids of chunks that failed)."""
        jobs = [(f"{document_id}:{c.index}", c) for c in chunks if c.text.strip()]
        results, failed = [], []

        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            futures = {chunk_id: pool.submit(self.extract_chunk, chunk_id, chunk.text, file_path,
                                             getattr(chunk, "heading_path", None))
                       for chunk_id, chunk in jobs}
            for chunk_id, future in futures.items():
                try:
                    results.append(future.result())
                except Exception as exc:
                    logger.error(f"{chunk_id}: extraction failed: {exc}")
                    failed.append(chunk_id)
        return results, failed

    def extract_chunk(self, chunk_id: str, text: str, file_path: str,
                      heading_path: list[str] | None = None) -> ChunkExtraction:
        heading_block = (prompts.SECTION_CONTEXT.format(heading_path=" → ".join(heading_path))
                         if heading_path else "")
        user_prompt = prompts.EXTRACTION_USER_PROMPT.format(
            **self.prompt_vars, heading_context_block=heading_block, input_text=text
        )

        output = self.llm.complete(user_prompt, system_prompt=self.system_prompt)
        entities, relations = parse_extraction_output(output, chunk_id, file_path)
        entity_by_name = {e.name: e for e in entities}
        relation_by_key = {r.key: r for r in relations}

        history = [{"role": "user", "content": user_prompt},
                   {"role": "assistant", "content": output}]
        continue_prompt = prompts.CONTINUE_EXTRACTION_PROMPT.format(**self.prompt_vars)

        for _ in range(self.max_gleaning):
            glean_output = self.llm.complete(continue_prompt, system_prompt=self.system_prompt, history=history)
            glean_entities, glean_relations = parse_extraction_output(glean_output, chunk_id, file_path)

            # A glean may re-emit a corrected record; keep whichever description is longer.
            for e in glean_entities:
                if e.name not in entity_by_name or len(e.description) > len(entity_by_name[e.name].description):
                    entity_by_name[e.name] = e
            for r in glean_relations:
                if r.key not in relation_by_key or len(r.description) > len(relation_by_key[r.key].description):
                    relation_by_key[r.key] = r

            if not glean_entities and not glean_relations:
                break
            history += [{"role": "user", "content": continue_prompt},
                        {"role": "assistant", "content": glean_output}]

        logger.info(f"{chunk_id}: {len(entity_by_name)} entities, {len(relation_by_key)} relations")
        return ChunkExtraction(chunk_id, list(entity_by_name.values()), list(relation_by_key.values()))
