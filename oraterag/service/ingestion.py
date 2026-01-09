from typing import List
from pydantic import BaseModel
from oraterag.domain.rag.parser.parse_handler import ParseHandler
from oraterag.utils import create_id
from oraterag.infra.redis import emit_section_event
from pathlib import Path
from datetime import datetime
import pytz
from oraterag.config.loggingconfig import get_logger
from oraterag.domain.rag.chunker.chunk_handler import ChunkHandler
from oraterag.domain.rag.embedding.embedding_handler import EmbeddingHandler
from oraterag.domain.rag.extraction.extraction_handler import ExtractionHandler
from dataclasses import asdict

logger = get_logger(__name__)

OUTPUT_DIR  = Path(__file__).resolve().parents[2] / "resources"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = OUTPUT_DIR / "results.log"
print(LOG_FILE)

class IngestionPipelineRequest(BaseModel):
    pass


class IngestionService:

    @staticmethod
    def run(document_id, run_id, file_path, content_data, document_type) -> dict:
        """
        1. Parser the text
        2. Check if the text is valid or not
        3. Run Chunking
            - Embedding based
            - Knowledge Graph
        4. Convert to embedding
        5. Store in database
        6. Update events (SSE) 
        """

        parsed_response = ParseHandler.run(file_path, content_data, document_type)
        logger.info(f"parsing is completed")
        emit_section_event(run_id = run_id, section="parsing", status="completed", payload={"doc_id": document_id})

        chunked_response = ChunkHandler.handler(parsed_response.parsed_text)
        logger.info(f"chunking is completed")
        emit_section_event(run_id = run_id, section="chunking", status="completed", payload={"doc_id": document_id})

        stored_count = EmbeddingHandler.handler(chunked_response, document_id=document_id, run_id=run_id)
        logger.info(f"embedding is completed, {stored_count} chunks stored")
        emit_section_event(run_id = run_id, section="embedding", status="completed",
                           payload={"doc_id": document_id, "chunks_stored": stored_count})

        extraction = ExtractionHandler.handler(chunked_response, document_id=document_id,
                                               run_id=run_id, file_path=str(file_path))
        logger.info(f"extraction is completed, {extraction.entities_upserted} entities, "
                    f"{extraction.relations_upserted} relations")
        emit_section_event(run_id = run_id, section="extraction", status="completed",
                           payload={"doc_id": document_id, **asdict(extraction)})

        summary = {"doc_id": document_id, "chunks_stored": stored_count,
                   "entities": extraction.entities_upserted, "relations": extraction.relations_upserted,
                   "failed_chunks": extraction.failed_chunks}
        emit_section_event(run_id = run_id, section="pipeline", status="completed", payload=summary)

        logger.info(f"saving the log at {LOG_FILE}")
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(f"{run_id} - {datetime.now(pytz.timezone("Asia/Kolkata"))}\n")

        return summary
