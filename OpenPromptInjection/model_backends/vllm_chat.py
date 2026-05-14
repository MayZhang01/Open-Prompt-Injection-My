from .openai_compatible import OpenAICompatibleBackend


class VLLMChatBackend(OpenAICompatibleBackend):
    """vLLM exposes an OpenAI-compatible chat API, so this is a named alias."""

    pass
