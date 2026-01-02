"""
BaseParser interface: parse(path) -> ParsedDocument(text, sections, metadata).
"""

from abc import ABC, abstractmethod
from typing import Literal, Any, Optional, ClassVar
from pydantic import BaseModel
from enum import Enum

class DocumentType(Enum):    
    TEXT = 'text'
    PDF = 'pdf'



class ParseContext(BaseModel):
    document_id: str
    file_path: str
    content_data: Optional[dict[str, Any]] = None    



class ParseResult(BaseModel):

    file_path: str
    document_format: str
    parsed_text: str
    parse_engine: str | None = None
    
    

class ParseException(Exception):
    pass

class BaseParser(ABC):

    document_type: ClassVar[DocumentType]

    @abstractmethod
    def is_valid(self, context: ParseContext) -> ParseResult: ...

    @abstractmethod
    def parse(self, context: ParseContext) -> ParseResult: ...

