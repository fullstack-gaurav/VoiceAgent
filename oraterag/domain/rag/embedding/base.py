"""Maps embedding provider names to implementations; selected via config.
"""
from abc import ABC, abstractmethod


class BaseEmbedder(ABC):
    provider_name: str = ""
    _registry: dict[str, type["BaseEmbedder"]] = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if cls.provider_name:
            BaseEmbedder._registry[cls.provider_name.lower()] = cls

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per input text, in the same order."""
        ...

    @classmethod
    def create(cls, provider_name: str, **kwargs) -> "BaseEmbedder":
        key = provider_name.lower()
        embedder_cls = cls._registry.get(key)
        if embedder_cls is None:
            available = ", ".join(sorted(cls._registry.keys()))
            raise ValueError(f"Unknown embedding provider '{provider_name}'. Available: {available}")
        return embedder_cls(**kwargs)
