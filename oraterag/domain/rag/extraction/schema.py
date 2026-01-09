from dataclasses import dataclass, field


@dataclass
class ExtractedEntity:
    name: str
    entity_type: str
    description: str
    source_id: str          # chunk id, e.g. "document-123:0"
    file_path: str


@dataclass
class ExtractedRelation:
    source: str
    target: str
    keywords: str
    description: str
    source_id: str
    file_path: str
    weight: float = 1.0

    @property
    def key(self) -> tuple[str, str]:
        """Relations are undirected, so (A, B) and (B, A) share one key."""
        return tuple(sorted((self.source, self.target)))


@dataclass
class ChunkExtraction:
    chunk_id: str
    entities: list[ExtractedEntity] = field(default_factory=list)
    relations: list[ExtractedRelation] = field(default_factory=list)


@dataclass
class ExtractionResult:
    entities_extracted: int = 0
    relations_extracted: int = 0
    entities_upserted: int = 0
    relations_upserted: int = 0
    failed_chunks: list[str] = field(default_factory=list)
