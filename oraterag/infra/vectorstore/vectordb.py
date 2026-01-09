import os
from upstash_vector import Index, Vector
from oraterag.config.databaseconfig import database_config


VECTOR_DIM = 1536

class VectorDatabase:

    def __init__(self):
        
        self.index = Index(
            url = database_config.UPSTASH_VECTOR_REST_URL,
            token = database_config.UPSTASH_VECTOR_REST_TOKEN
            )
        
    def insert(self, id: str, embedding_vector: list[float], metadata: dict):
        self.insert_many([(id, embedding_vector, metadata)])

    def insert_many(self, records: list[tuple[str, list[float], dict]], batch_size: int = 500,
                    namespace: str = ""):
        for id, embedding_vector, _ in records:
            if len(embedding_vector) != VECTOR_DIM:
                raise ValueError(f"Vector {id} has dimension {len(embedding_vector)}, expected {VECTOR_DIM}")

        for start in range(0, len(records), batch_size):
            self.index.upsert(
                vectors=[
                    Vector(id=id, vector=embedding_vector, metadata=metadata)
                    for id, embedding_vector, metadata in records[start : start + batch_size]
                ],
                namespace=namespace,
            )

vector_database = VectorDatabase()

# results = index.query(
#     vector=embedding_vector,
#     top_k=1,
#     include_vectors=True,
#     include_metadata=True,
# )
# print(results)