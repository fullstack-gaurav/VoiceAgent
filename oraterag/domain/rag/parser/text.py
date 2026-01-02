"""TXT and Markdown parser; keeps headings as section context.
"""
from oraterag.domain.rag.parser.base import (BaseParser, ParseContext,
                                         ParseResult, ParseException,DocumentType)
from enum import Enum

class TextParseEngine(Enum):
    TYPE = 'type'

class TextParser(BaseParser):

    def __init__(self):
        self.document_type = DocumentType.TEXT

    def is_valid(self, content_data) -> ParseResult:
        return True if content_data else False
    
    def parse(self, file_path: str, content_data: str) -> ParseResult:
        
        if not self.is_valid(content_data):
            raise ParseException("Document data is blank")
        
        parse_engine = TextParseEngine.TYPE
        parsed_text = parsing_text(parse_engine, content_data)

        return ParseResult(file_path = file_path,
                           document_format = self.document_type,
                           parsed_text = parsed_text,
                           parse_engine = parse_engine)


def parsing_text(parse_engine: str, text: str) -> str:
    if parse_engine == TextParseEngine.TYPE:
        return text


# parser = TextParser()
# print(parser.parse("fdsgf",'dfgh gfdgd'))