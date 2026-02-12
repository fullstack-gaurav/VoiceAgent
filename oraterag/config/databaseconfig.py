import os
from pathlib import Path
from threading import Lock
from dotenv import load_dotenv

load_dotenv()

class DatabaseConfig:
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
        self.REDIS_TCP_URL = os.getenv("REDIS_TCP_URL", None)
        self.UPSTASH_VECTOR_REST_URL = os.getenv("UPSTASH_VECTOR_REST_URL", None)
        self.UPSTASH_VECTOR_REST_TOKEN = os.getenv("UPSTASH_VECTOR_REST_TOKEN", None)
        # Optional live mirror of the graph; sync is skipped when NEO4J_URI is unset.
        self.NEO4J_URI = os.getenv("NEO4J_URI", None)
        self.NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
        self.NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", None)
        self.GRAPH_STORAGE_DIR = os.getenv(
            "GRAPH_STORAGE_DIR", str(Path(__file__).resolve().parents[2] / "data" / "rag_storage")
        )

database_config = DatabaseConfig()
