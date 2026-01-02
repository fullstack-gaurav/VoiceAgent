from typing import List
from pydantic import BaseModel
from oraterag.domain.rag.parser.parse_handler import ParseHandler
from oraterag.utils import create_id
from oraterag.infra.redis import emit_section_event
from pathlib import Path
from datetime import datetime
import pytz
from oraterag.config.loggingconfig import get_logger

logger = get_logger(__name__)

OUTPUT_DIR  = Path(__file__).resolve().parents[2] / "resources"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = OUTPUT_DIR / "results.log"
print(LOG_FILE)

class IngestionPipelineRequest(BaseModel):
    pass


class IngestionService:

    @staticmethod
    def run(run_id, file_path, content_data, document_type):
        """
        1. Parser the text
        2. Check if the text is valid or not
        3. Run Chunking 
            - Embedding based
            - Knowledge Graph
        4. Store in database
        5. Update events (SSE) 

        """
                
        parsed_response = ParseHandler.run(file_path, content_data, document_type)

        logger.info(f"parsed_response is completed")

        emit_section_event(run_id = run_id, 
                           section="parsing", 
                           status="completed", 
                           payload={"doc_id": "doc-123"})
        
        logger.info(f"saving the log at {LOG_FILE}")
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(f"{run_id} - {datetime.now(pytz.timezone("Asia/Kolkata"))}\n")
            
        