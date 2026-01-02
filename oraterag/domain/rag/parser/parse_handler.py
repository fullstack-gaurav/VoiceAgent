from typing import List
from oraterag.domain.rag.parser.base import BaseParser
from oraterag.domain.rag.parser.text import TextParser


parser_mapper = {
    'text': TextParser(),
    'audio': TextParser()
    }

class ParseHandler:

    def __init__(self, parser: List[BaseParser]):
        self.parser = parser

    @staticmethod
    def run(file_path, content_data, document_type):

        try:
            if not file_path: 
                raise ValueError("File path is blank")
            
            document_type = _normalize_format(document_type)
            parser = parser_mapper.get(document_type)
            parsed_text = parser.parse(file_path, content_data)
            return parsed_text
        except AttributeError as e:
            raise ValueError(f"document_type: {document_type} is incorrect")
    
def _normalize_format(fmt: str) -> str:
    cleaned = fmt.strip().lower().lstrip(".")
    aliases = {
        "txt": "text",
        "plain": "text",
        "md": "text",
        "markdown": "text",
        "mp3": "audio",
        "wav": "audio",
        "m4a": "audio",
    }
    return aliases.get(cleaned, cleaned)

# handler = ParseHandler([TextParser()])
# print(handler.run(file_path = "fsf", content_data = "fdsf gsdgfd gsdgd", document_type = "text"))