"""Maps chunker names to implementations; selected via config.
"""
from abc import  ABC, abstractmethod
from typing import Dict

class BaseChunker(ABC):

    document_type: str
    chunker_type: str

    @abstractmethod
    def chunk() -> Dict: ...
