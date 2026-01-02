"""Recursive split on paragraphs -> sentences -> words until under the size limit.
"""


from dataclasses import dataclass, field
from oraterag.domain.rag.chunker.base import BaseChunker

@dataclass(frozen=True)
class Chunk:
    text: str
    index: int
    metadata: dict = field(default_factory=dict)


class RecursiveTextChunker(BaseChunker):
    strategy_name = "recursive"
    
    def __init__(
        self,
        chunk_size: int = 80,
        chunk_overlap: int = 12,
        separators: tuple[str, ...] = ("\n\n", "\n", ". ", " ", ""),
    ):
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators

    def _split_recursive(self, text: str, sep_idx: int) -> list[str]:
        if len(text) <= self.chunk_size:
            return [text] if text else []

        if sep_idx >= len(self.separators):
            return [
                text[i : i + self.chunk_size]
                for i in range(0, len(text), self.chunk_size)
            ]

        sep = self.separators[sep_idx]
        if sep == "":
            return [
                text[i : i + self.chunk_size]
                for i in range(0, len(text), self.chunk_size)
            ]

        parts = text.split(sep)
        # If separator didn't split anything meaningful, try the next separator
        if len(parts) == 1:
            return self._split_recursive(text, sep_idx + 1)

        merged: list[str] = []
        current = ""

        for part in parts:
            piece = part if sep_idx == len(self.separators) - 1 else part
            candidate = f"{current}{sep}{piece}" if current else piece

            if len(candidate) <= self.chunk_size:
                current = candidate
            else:
                if current:
                    merged.append(current)
                if len(piece) > self.chunk_size:
                    merged.extend(self._split_recursive(piece, sep_idx + 1))
                    current = ""
                else:
                    current = piece

        if current:
            merged.append(current)

        return merged

    def _apply_overlap(self, pieces: list[str]) -> list[str]:
        if not pieces or self.chunk_overlap == 0:
            return pieces

        overlapped: list[str] = [pieces[0]]
        for piece in pieces[1:]:
            prev_tail = overlapped[-1][-self.chunk_overlap :]
            combined = f"{prev_tail}{piece}"
            overlapped.append(combined)
        return overlapped

    def chunk(self, text: str, metadata: dict | None = None) -> list[Chunk]:
        base_meta = dict(metadata or {})
        raw_pieces = self._split_recursive(text.strip(), 0)
        final_pieces = self._apply_overlap(raw_pieces)
        return [
            Chunk(
                text=piece,
                index=idx,
                metadata={**base_meta, "strategy": "recursive"},
            )
            for idx, piece in enumerate(final_pieces)
        ]
    
# chunker = RecursiveTextChunker()   
# res = chunker.chunk("Why AST Is Not a Direct Fit for Plain Text " \
# "No formal syntax tree: Programming languages have strict grammar rules (def, class, return, blocks) that a parser turns into a deterministic tree. Free-form text has ambiguous phrasing, run-on sentences, and loose formatting." \
# "No fixed symbol units: Code chunks naturally map to named units (function_name, ClassName), whereas prose is grouped by sections, paragraphs, sentences, or semantic meaning."
# "Exception for structured/markup text: If your text is Markdown, HTML, reStructuredText, JSON, or YAML, a document/element parser (or a Tree-sitter grammar for formats like Markdown/HTML) can build a structural tree of headings, sections, lists, code blocks, or tables." \
# "Why AST Is Not a Direct Fit for Plain Text " \
# "No formal syntax tree: Programming languages have strict grammar rules (def, class, return, blocks) that a parser turns into a deterministic tree. Free-form text has ambiguous phrasing, run-on sentences, and loose formatting." \
# "No fixed symbol units: Code chunks naturally map to named units (function_name, ClassName), whereas prose is grouped by sections, paragraphs, sentences, or semantic meaning."
# "Exception for structured/markup text: If your text is Markdown, HTML, reStructuredText, JSON, or YAML, a document/element parser (or a Tree-sitter grammar for formats like Markdown/HTML) can build a structural tree of headings, sections, lists, code blocks, or tables." \
# "Why AST Is Not a Direct Fit for Plain Text " \
# "No formal syntax tree: Programming languages have strict grammar rules (def, class, return, blocks) that a parser turns into a deterministic tree. Free-form text has ambiguous phrasing, run-on sentences, and loose formatting." \
# "No fixed symbol units: Code chunks naturally map to named units (function_name, ClassName), whereas prose is grouped by sections, paragraphs, sentences, or semantic meaning."
# "Exception for structured/markup text: If your text is Markdown, HTML, reStructuredText, JSON, or YAML, a document/element parser (or a Tree-sitter grammar for formats like Markdown/HTML) can build a structural tree of headings, sections, lists, code blocks, or tables." \
# "Why AST Is Not a Direct Fit for Plain Text " \
# "No formal syntax tree: Programming languages have strict grammar rules (def, class, return, blocks) that a parser turns into a deterministic tree. Free-form text has ambiguous phrasing, run-on sentences, and loose formatting." \
# "No fixed symbol units: Code chunks naturally map to named units (function_name, ClassName), whereas prose is grouped by sections, paragraphs, sentences, or semantic meaning."
# "Exception for structured/markup text: If your text is Markdown, HTML, reStructuredText, JSON, or YAML, a document/element parser (or a Tree-sitter grammar for formats like Markdown/HTML) can build a structural tree of headings, sections, lists, code blocks, or tables.")


# for i in res:
#     print(f"\n ------ {i.index}")
#     print(i.text)