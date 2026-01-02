"""Speech-to-text interface shared by all STT providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass

from ...schema import TranscriptSegment


@dataclass
class TranscriptEvent:
    text: str
    is_final: bool
    start: float | None = None
    end: float | None = None


class BaseSTT(ABC):
    sample_rate: int = 16000

    @abstractmethod
    async def transcribe(self, audio: bytes, language: str | None = None) -> list[TranscriptSegment]:
        """Batch transcription with timestamps (used for audio file ingestion)."""

    @abstractmethod
    def stream(self, frames: AsyncIterator[bytes]) -> AsyncIterator[TranscriptEvent]:
        """Streaming transcription of PCM16 frames; yields partial and final events."""
