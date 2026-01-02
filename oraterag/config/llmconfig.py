import os
from threading import Lock
from dotenv import load_dotenv

load_dotenv()

class LLMConfig:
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
        self.OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", None)
        self.EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "openai")
        self.EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
        # Must match the dimension of the Upstash Vector index.
        self.EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "1536"))

llm_config = LLMConfig()
