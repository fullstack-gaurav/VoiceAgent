from oraterag.domain.rag.chunker.recursive_character import RecursiveTextChunker
from oraterag.domain.rag.chunker.structured_chunk import MarkdownStructureChunker
from oraterag.domain.rag.chunker.base import BaseChunker
from enum import Enum


DEFAULT_CHUNKER = 'recursive'

class ChunkHandler:
    @staticmethod
    def handler(text: str, strategy: str = DEFAULT_CHUNKER, **kwargs):
        chunker = BaseChunker.create(strategy, **kwargs)
        return chunker.chunk(text)
    

# a = ChunkHandler.handler("Recursive split on paragraphs -> sentences -> words until under the size limit.")
# print(a)