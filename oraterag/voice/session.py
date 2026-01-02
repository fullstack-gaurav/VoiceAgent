"""VoiceSession: one live conversation over a WebSocket.

State machine: LISTENING -> THINKING -> SPEAKING -> LISTENING.
Speech detected while THINKING or SPEAKING triggers barge-in: the LLM and TTS
tasks are cancelled and a new turn starts.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import Enum

from ..voicerag import VoiceRAG
from .stt.base import BaseSTT
from .tts.base import BaseTTS


class SessionState(str, Enum):
    LISTENING = "listening"
    THINKING = "thinking"
    SPEAKING = "speaking"


@dataclass
class VoiceSession:
    rag: VoiceRAG
    stt: BaseSTT
    tts: BaseTTS
    send_json: Callable[[dict], Awaitable[None]]
    send_audio: Callable[[bytes], Awaitable[None]]
    mode: str = "auto"
    state: SessionState = SessionState.LISTENING
    history: list[dict[str, str]] = field(default_factory=list)
    _turn_task: asyncio.Task | None = None

    async def on_audio_frame(self, frame: bytes) -> None:
        """Feed VAD + STT; on a final transcript start a turn, on speech during a turn barge in."""
        raise NotImplementedError

    async def run_turn(self, transcript: str) -> None:
        """Rewrite follow-up -> route mode -> rag.aquery_stream -> SentenceSplitter -> normalize -> TTS."""
        raise NotImplementedError

    async def interrupt(self) -> None:
        """Cancel the in-flight turn (LLM stream and TTS) and return to LISTENING."""
        raise NotImplementedError

    async def close(self) -> None:
        raise NotImplementedError
