"""OpenAI embeddings (text-embedding-3-small by default, 1536 dimensions).
"""
from openai import OpenAI
from oraterag.config.llmconfig import llm_config
from oraterag.domain.rag.embedding.base import BaseEmbedder


class OpenAIEmbedder(BaseEmbedder):
    provider_name = "openai"

    def __init__(
        self,
        model: str = llm_config.EMBEDDING_MODEL,
        dimension: int = llm_config.EMBEDDING_DIM,
        batch_size: int = 100,
    ):
        if not llm_config.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set in .env")
        self.client = OpenAI(api_key=llm_config.OPENAI_API_KEY)
        self.model = model
        self.dimension = dimension
        self.batch_size = batch_size

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self.batch_size):
            batch = texts[start : start + self.batch_size]
            response = self.client.embeddings.create(
                model=self.model,
                input=batch,
                dimensions=self.dimension,
            )
            vectors.extend(item.embedding for item in sorted(response.data, key=lambda d: d.index))
        return vectors
