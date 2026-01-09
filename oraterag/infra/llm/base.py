"""Maps LLM provider names to implementations; selected via config.
"""
from abc import ABC, abstractmethod


class BaseLLM(ABC):
    provider_name: str = ""
    _registry: dict[str, type["BaseLLM"]] = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if cls.provider_name:
            BaseLLM._registry[cls.provider_name.lower()] = cls

    @abstractmethod
    def complete(self, prompt: str, system_prompt: str | None = None,
                 history: list[dict[str, str]] | None = None) -> str:
        """Return the model's text reply. `history` is a list of {"role", "content"} messages."""
        ...

    @classmethod
    def create(cls, provider_name: str, **kwargs) -> "BaseLLM":
        key = provider_name.lower()
        llm_cls = cls._registry.get(key)
        if llm_cls is None:
            available = ", ".join(sorted(cls._registry.keys()))
            raise ValueError(f"Unknown LLM provider '{provider_name}'. Available: {available}")
        return llm_cls(**kwargs)
