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

        self.LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")
        self.LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")

        # Entity & relationship extraction (defaults follow LightRAG).
        self.EXTRACTION_LANGUAGE = os.getenv("EXTRACTION_LANGUAGE", "English")
        self.EXTRACTION_MAX_GLEANING = int(os.getenv("EXTRACTION_MAX_GLEANING", "1"))
        self.EXTRACTION_MAX_RECORDS = int(os.getenv("EXTRACTION_MAX_RECORDS", "100"))
        self.EXTRACTION_MAX_ENTITIES = int(os.getenv("EXTRACTION_MAX_ENTITIES", "40"))
        self.EXTRACTION_MAX_WORKERS = int(os.getenv("EXTRACTION_MAX_WORKERS", "4"))
        self.FORCE_LLM_SUMMARY_ON_MERGE = int(os.getenv("FORCE_LLM_SUMMARY_ON_MERGE", "8"))
        self.SUMMARY_MAX_TOKENS = int(os.getenv("SUMMARY_MAX_TOKENS", "1200"))
        self.SUMMARY_LENGTH_RECOMMENDED = int(os.getenv("SUMMARY_LENGTH_RECOMMENDED", "600"))

llm_config = LLMConfig()
