from celery import Celery
from oraterag.config.databaseconfig import database_config
from oraterag.utils import create_id
from dataclasses import asdict, dataclass
from typing import Literal
from oraterag.service.ingestion import IngestionService
from oraterag.config.loggingconfig import get_logger

logger = get_logger(__name__)

# Upstash exposes a single database (0), so broker and result backend share it.
celery_app = Celery(
    "document-ingestion",
    broker=f"{database_config.REDIS_TCP_URL}?ssl_cert_reqs=required",
    backend=f"{database_config.REDIS_TCP_URL}?ssl_cert_reqs=required",
)

@dataclass
class IngestioRresponse:
    document_id: str
    ingestion_id: str
    status: Literal['queued', 'running', 'completed', 'failed', 'cancelled']


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def ingestion_pipeline(self, document_id: str, run_id: str, content_data: str, file_path: str, document_type: str) -> dict:
    
    logger.info("IngestionService run started ")
    IngestionService.run(document_id, run_id, file_path, content_data, document_type)

    # Celery results must be JSON-serializable, so return a dict rather than the dataclass.
    return asdict(IngestioRresponse(
            document_id = document_id, 
            ingestion_id = create_id("ingestion"),            
            status = "queued"
    ))


