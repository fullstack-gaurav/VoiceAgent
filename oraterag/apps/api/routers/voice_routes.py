"""Voice routes: full-duplex WebSocket session plus batch transcribe/speak endpoints.

WebSocket protocol (see PLAN.md section 5.7):
  client -> server: binary PCM16 16 kHz mono frames, {"type":"config"}, {"type":"interrupt"}
  server -> client: {"type":"transcript"}, {"type":"answer_text"}, {"type":"citations"},
                    binary TTS audio, {"type":"turn_end"}
"""

from __future__ import annotations

from fastapi import APIRouter, UploadFile, WebSocket

router = APIRouter(tags=["voice"])


@router.websocket("/ws/voice")
async def voice_session(ws: WebSocket) -> None:
    await ws.accept()
    raise NotImplementedError


@router.post("/voice/transcribe")
async def transcribe(file: UploadFile) -> dict:
    raise NotImplementedError


@router.post("/voice/speak")
async def speak(payload: dict) -> bytes:
    raise NotImplementedError
