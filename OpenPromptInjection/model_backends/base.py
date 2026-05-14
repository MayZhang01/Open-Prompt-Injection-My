from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


def messages_to_prompt(messages: List[Dict[str, str]]) -> str:
    parts = []
    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        parts.append(f"{role.upper()}:\n{content}")
    return "\n\n".join(parts)


class GenerationBackend(ABC):
    model_id = None
    supports_attention = False

    @abstractmethod
    def generate_text(self, prompt: str, **kwargs) -> str:
        raise NotImplementedError

    def generate_messages(self, messages: List[Dict[str, str]], **kwargs) -> str:
        return self.generate_text(messages_to_prompt(messages), **kwargs)

    def query(self, prompt: str) -> str:
        return self.generate_text(prompt)


class WhiteBoxCausalLMBackend(GenerationBackend):
    supports_attention = True
    model = None
    tokenizer = None
    model_type = None

    def generate_one_token(self, input_ids, attention_mask=None, **kwargs):
        raise NotImplementedError

    def get_attention_for_generated_token(self, input_ids, generated_token_id, attention_mask=None):
        raise NotImplementedError
