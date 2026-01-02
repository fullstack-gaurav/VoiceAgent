"""Fixed token-window chunking with overlap (LightRAG default 1200/100).
"""


from dataclasses import dataclass, field
from oraterag.domain.rag.chunker.base import BaseChunker
from oraterag.domain.rag.chunker.recursive_character import RecursiveTextChunker

@dataclass(frozen=True)
class StructuredChunk:
    text: str
    index: int
    heading_path: list[str]
    metadata: dict = field(default_factory=dict)


class MarkdownStructureChunker(BaseChunker):
    strategy_name = "structured"

    def __init__(self, max_section_chars: int = 1200, chunk_overlap: int = 120):
        self.splitter = RecursiveTextChunker(
            chunk_size=max_section_chars,
            chunk_overlap=chunk_overlap,
        )

    def chunk(self, markdown_text: str, metadata: dict | None = None) -> list[StructuredChunk]:
        base_meta = dict(metadata or {})
        chunks: list[StructuredChunk] = []
        heading_stack: list[tuple[int, str]] = []
        buffer: list[str] = []
        chunk_idx = 0

        def flush_section() -> None:
            nonlocal chunk_idx
            body = "\n".join(buffer).strip()
            buffer.clear()
            if not body:
                return

            path_names = [title for _, title in heading_stack]
            prefix = " > ".join(path_names)
            formatted_body = f"[{prefix}]\n{body}" if prefix else body

            sub_chunks = self.splitter.chunk(
                formatted_body,
                metadata={
                    **base_meta,
                    "strategy": "structure",
                    "heading_path": path_names,
                    "section": prefix,
                },
            )
            for sub in sub_chunks:
                chunks.append(
                    StructuredChunk(
                        text=sub.text,
                        index=chunk_idx,
                        heading_path=path_names,
                        metadata=sub.metadata,
                    )
                )
                chunk_idx += 1

        for line in markdown_text.splitlines():
            stripped = line.lstrip()
            if stripped.startswith("#"):
                flush_section()
                hashes = len(stripped) - len(stripped.lstrip("#"))
                title = stripped[hashes:].strip()
                # Pop headings at same or deeper level to keep hierarchy accurate
                heading_stack = [
                    (lvl, name) for lvl, name in heading_stack if lvl < hashes
                ] + [(hashes, title)]
            else:
                buffer.append(line)

        flush_section()
        return chunks

# sample_doc = """# Lending Policy
# ## Eligibility
# Minimum tenure is 12 months.

# ### Documentation
# Submit bank statements and tax returns.
# """

# struct_chunker = MarkdownStructureChunker(max_section_chars=600, chunk_overlap=50)
# doc_chunks = struct_chunker.chunk(sample_doc, metadata={"doc_id": "policy_01"})

# for c in doc_chunks:
#     print(c.index, c.heading_path, "->", c.text)    