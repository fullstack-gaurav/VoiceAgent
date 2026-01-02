"""Helpers: compute_mdhash_id, tokenizer wrapper, limit_async_func_call, LLM cache, EmbeddingFunc, logger.
"""


import uuid

def create_id(name: str):
    return f"{name}-{str(uuid.uuid4())[:16]}"


