"""OpenAI chat completions (also works with OpenAI-compatible endpoints).
"""
from openai import OpenAI
from oraterag.config.llmconfig import llm_config
from oraterag.infra.llm.base import BaseLLM


class OpenAILLM(BaseLLM):
    provider_name = "openai"

    def __init__(self, model: str = llm_config.LLM_MODEL, temperature: float = 0.0):
        if not llm_config.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set in .env")
        self.client = OpenAI(api_key=llm_config.OPENAI_API_KEY)
        self.model = model
        self.temperature = temperature

    def complete(self, prompt: str, system_prompt: str | None = None,
                 history: list[dict[str, str]] | None = None) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.extend(history or [])
        messages.append({"role": "user", "content": prompt})

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
        )
        return response.choices[0].message.content or ""
