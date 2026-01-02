import os
from threading import Lock
from dotenv import load_dotenv

load_dotenv()

class RedisConfig:
    _lock = Lock()
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                return cls._instance        
        return cls._instance

    def __init__(self):
        self.REDIS_URL = os.getenv("REDIS_URL", None)
        self.REDIS_TOKEN = os.getenv("REDIS_TOKEN", None)
        # Pub/sub and Celery need the TCP endpoint (rediss://...), not the Upstash REST URL.
        self.REDIS_TCP_URL = os.getenv("REDIS_TCP_URL", None)

redis_config = RedisConfig()
