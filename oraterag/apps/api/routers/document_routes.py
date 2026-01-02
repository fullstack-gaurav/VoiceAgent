"""Document routes: upload, insert text, scan inputs folder, list, delete, pipeline status."""

from fastapi import APIRouter, status, HTTPException
from dataclasses import dataclass
from typing import Optional, Dict, Any, Union
from pydantic import AnyUrl, FilePath
from oraterag.utils import create_id
from oraterag.apps.worker.ingestion import ingestion_pipeline
from oraterag.config.loggingconfig import get_logger
from oraterag.infra.redis import emit_section_event

logger = get_logger(__name__)

document_router = APIRouter(prefix="/v1/orate-rag", tags=['Document'])


@dataclass(frozen=True)
class DocumentRequest:
    name: str
    content_data: str
    file_path: Union[AnyUrl, FilePath]
    document_type: str
    metadata: Optional[Dict[str, Any]] = None

@dataclass(frozen=True)
class DocumentResponse:
    name: str
    document_id: str
    ingestion_id: str
    status: str    
    metadata: Optional[Dict[str, Any]] = None

@dataclass(frozen=True)
class TextRequest:
    name: str
    text: Union[Dict[str, Any], str]    
    metadata: Optional[Dict[str, Any]] = None

@dataclass(frozen=True)
class TextResponse:
    name: str
    document_id: str
    status: str    
    metadata: Optional[Dict[str, Any]] = None


@document_router.post("/document-upload", response_model = DocumentResponse)
def document_upload(request: DocumentRequest) -> DocumentResponse:
    """
    Ingesting the document in RAG pipeline. Creating a async job for ingestion and 
    returning the id for the process
    """
    if not _valid_url(request.file_path):
        raise HTTPException(status_code= status.HTTP_406_NOT_ACCEPTABLE,
                            detail="Invalid link"
                            )

    document_id = create_id("document")
    run_id = create_id("runid")

    logger.info("request received")
    emit_section_event(run_id = run_id, 
                           section="request", 
                           status="queued", 
                           payload={"document_id": document_id})

    logger.info("event sent")
    ingestion_pipeline_response = ingestion_pipeline(document_id, run_id, request.content_data, str(request.file_path), request.document_type)

    return DocumentResponse(name = request.name,
                            document_id = document_id,
                            ingestion_id = ingestion_pipeline_response.get("ingestion_id"),
                            status = ingestion_pipeline_response.get("status"),
                            metadata = None
                            )
    

@document_router.post("/text-upload", response_model = TextResponse)
def document_upload(request: TextRequest) -> TextResponse:
    """
    Ingesting the text in RAG pipeline. Creating a async job for ingestion and 
    returning the id for the process
    """
    document_id = create_id("document")

    return TextResponse(name = request.name,
                            document_id = document_id,
                            status = status.HTTP_200_OK,
                            metadata = None
                            )
    
def _valid_url(file_path: str):
    return True