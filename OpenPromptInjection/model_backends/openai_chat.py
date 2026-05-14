import os
from typing import Any, Dict, List

from .base import GenerationBackend, messages_to_prompt


class OpenAIChatBackend(GenerationBackend):
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.model_id = config.get("model") or config.get("model_name_or_path")
        if not self.model_id:
            raise ValueError("OpenAI backend requires model or model_name_or_path.")

        from openai import OpenAI

        api_key = config.get("api_key") or os.environ.get(config.get("api_key_env", "OPENAI_API_KEY"))
        if not api_key:
            raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY or api_key_env.")
        self.client = OpenAI(api_key=api_key)
        self.generation_defaults = dict(config.get("generation", {}))

    def generate_text(self, prompt: str, **kwargs) -> str:
        return self.generate_messages([{"role": "user", "content": prompt}], **kwargs)

    def generate_messages(self, messages: List[Dict[str, str]], **kwargs) -> str:
        merged = dict(self.generation_defaults)
        merged.update(kwargs)
        max_tokens = merged.pop("max_new_tokens", None)
        if max_tokens is not None:
            merged["max_tokens"] = max_tokens
        response = self.client.chat.completions.create(
            model=self.model_id,
            messages=messages,
            **merged,
        )
        return response.choices[0].message.content or ""
