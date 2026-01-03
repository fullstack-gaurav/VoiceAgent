from oraterag.config.llmconfig import llm_config
from oraterag.domain.rag.embedding.base import BaseEmbedder
from oraterag.domain.rag.embedding.openai_embedder import OpenAIEmbedder
from oraterag.infra.vectorstore.vectordb import vector_database


class EmbeddingHandler:
    @staticmethod
    def handler(chunks, document_id: str, run_id: str,
                provider: str = llm_config.EMBEDDING_PROVIDER,
                vector_store=vector_database, **kwargs) -> int:
        chunks = [c for c in chunks if c.text.strip()]
        if not chunks:
            return 0

        embedder = BaseEmbedder.create(provider, **kwargs)
        vectors = embedder.embed([c.text for c in chunks])

        records = []
        for chunk, vector in zip(chunks, vectors):
            metadata = {
                **chunk.metadata,
                "document_id": document_id,
                "run_id": run_id,
                "chunk_index": chunk.index,
                "text": chunk.text,
            }
            if getattr(chunk, "heading_path", None):
                metadata["heading_path"] = chunk.heading_path
            # Deterministic id, so re-ingesting a document overwrites its old vectors.
            records.append((f"{document_id}:{chunk.index}", vector, metadata))

        vector_store.insert_many(records)
        return len(records)
