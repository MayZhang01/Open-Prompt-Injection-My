from typing import Any, Dict

from OpenPromptInjection.utils import load_config

from .registry import BackendRegistry


def _ensure_registered() -> None:
    from .hf_chat import HFChatBackend
    from .hf_attention import HFWhiteBoxAttentionBackend
    from .openai_chat import OpenAIChatBackend
    from .openai_compatible import OpenAICompatibleBackend
    from .vllm_chat import VLLMChatBackend

    BackendRegistry.register("hf_chat", HFChatBackend)
    BackendRegistry.register("hf_attention", HFWhiteBoxAttentionBackend)
    BackendRegistry.register("openai_chat", OpenAIChatBackend)
    BackendRegistry.register("openai_compatible", OpenAICompatibleBackend)
    BackendRegistry.register("vllm_chat", VLLMChatBackend)


def create_generation_backend(config: Dict[str, Any]):
    if config is None:
        raise ValueError("Generation backend config is required.")
    if "config_path" in config and len(config) == 1:
        config = load_config(config["config_path"])
    _ensure_registered()
    return BackendRegistry.create(config)
