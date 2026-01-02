"""Turn an LLM token stream into speakable sentences for streaming TTS."""

from __future__ import annotations

from collections.abc import AsyncIterator


class SentenceSplitter:
    def __init__(self, min_chars: int = 20, max_chars: int = 250) -> None:
        self.min_chars = min_chars
        self.max_chars = max_chars

    async def split(self, tokens: AsyncIterator[str]) -> AsyncIterator[str]:
        """Buffer tokens and yield a sentence once it ends with punctuation (or hits max_chars).

        Must not split on abbreviations ("e.g.", "Dr.") or decimals ("3.5").
        """
        raise NotImplementedError
        yield ""
