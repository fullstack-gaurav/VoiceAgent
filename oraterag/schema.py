"""Shared types: TranscriptSegment, Citation, KnowledgeGraph (nodes/edges for the UI)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TranscriptSegment:
    text: str
    start: float
    end: float
    speaker: str | None = None
    confidence: float | None = None


@dataclass
class Citation:
    doc_id: str
    file_path: str
    page: int | None = None
    start: float | None = None
    end: float | None = None
    snippet: str | None = None


@dataclass
class KnowledgeGraphNode:
    id: str
    labels: list[str]
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass
class KnowledgeGraphEdge:
    id: str
    source: str
    target: str
    type: str | None = None
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass
class KnowledgeGraph:
    nodes: list[KnowledgeGraphNode] = field(default_factory=list)
    edges: list[KnowledgeGraphEdge] = field(default_factory=list)
    is_truncated: bool = False
