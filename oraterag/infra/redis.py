from upstash_redis import Redis
from oraterag.config.redisconfig import redis_config
import redis as sync_redis
import json
import asyncio

redis = Redis(url = redis_config.REDIS_URL, 
              token = redis_config.REDIS_TOKEN)

_sync_redis = sync_redis.Redis.from_url(redis_config.REDIS_TCP_URL, decode_responses=True)

def emit_section_event(run_id: str, section: str, status: str, payload: dict | None = None) -> None:
    """Call from any code block, service, or Celery worker when a section finishes."""
    message = json.dumps({
        "run_id": run_id,
        "section": section,
        "status": status,
        "payload": payload or {},
    })
    _sync_redis.publish(f"sse:{run_id}", message)


# redis.set("foo", "bar")
# value = redis.get("foo")

# print(value)

