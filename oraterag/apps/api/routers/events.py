
from typing import AsyncGenerator
import redis.asyncio as aioredis
from oraterag.config.databaseconfig import database_config
from fastapi.responses import StreamingResponse
from fastapi import APIRouter
import json
import asyncio

event_router = APIRouter(prefix="/v1/Orate-rag", tags=['Document'])

async def sse_event_stream(run_id: str) -> AsyncGenerator[str, None]:
    r = aioredis.from_url(database_config.REDIS_TCP_URL, decode_responses=True)
    pubsub = r.pubsub()
    await pubsub.subscribe(f"sse:{run_id}")

    try:
        while True:
            msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if msg and msg["type"] == "message":
                data = json.loads(msg["data"])
                event_name = data.get("section", "update")
                yield f"event: {event_name}\ndata: {json.dumps(data)}\n\n"
                if data.get("section") == "pipeline" and data.get("status") == "completed":
                    break
            else:
                # Keep-alive comment prevents reverse-proxy timeouts
                yield ": keepalive\n\n"
                await asyncio.sleep(0.2)
    finally:
        await pubsub.unsubscribe(f"sse:{run_id}")
        await r.aclose()


@event_router.get("/runs/{run_id}/events")
async def stream_run_events(run_id: str):
    return StreamingResponse(
        sse_event_stream(run_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no", 
        },
    )