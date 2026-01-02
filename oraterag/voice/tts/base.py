"""Text-to-speech interface shared by all TTS providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator


class BaseTTS(ABC):
    voice: str
    output_format: str = "pcm16"
    sample_rate: int = 24000

    @abstractmethod
    async def synthesize(self, text: str) -> bytes:
        """Synthesize the full utterance in one call."""

    @abstractmethod
    def stream(self, text: str) -> AsyncIterator[bytes]:
        """Yield audio chunks as soon as the provider produces them."""
