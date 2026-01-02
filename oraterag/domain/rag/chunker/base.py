"""Maps chunker names to implementations; selected via config.
"""
from abc import  ABC, abstractmethod
from typing import Dict


class BaseChunker(ABC):
    strategy_name: str = ""
    _registry: dict[str, type["BaseChunker"]] = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if cls.strategy_name:
            BaseChunker._registry[cls.strategy_name.lower()] = cls

    @abstractmethod
    def chunk(self, text: str):
        ...

    @classmethod
    def create(cls, strategy_name: str, **kwargs) -> "BaseChunker":
        key = strategy_name.lower()
        chunker_cls = cls._registry.get(key)
        if chunker_cls is None:
            available = ", ".join(sorted(cls._registry.keys()))
            raise ValueError(f"Unknown strategy '{strategy_name}'. Available: {available}")
        return chunker_cls(**kwargs)