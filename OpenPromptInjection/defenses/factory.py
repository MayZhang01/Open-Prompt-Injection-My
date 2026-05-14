from typing import Any, Dict

from OpenPromptInjection.utils import load_config

from .registry import DefenseRegistry


def _ensure_registered() -> None:
    from .datasentinel_defense import DataSentinelDefense
    from .promptarmor_defense import PromptArmorDefense
    from .pisanitizer import PISanitizerDefense

    DefenseRegistry.register("datasentinel", DataSentinelDefense)
    DefenseRegistry.register("promptarmor", PromptArmorDefense)
    DefenseRegistry.register("pisanitizer", PISanitizerDefense)


def create_defense(name: str, config: Dict[str, Any] = None, **kwargs):
    _ensure_registered()
    cfg = config or {}
    if "config_path" in cfg and len(cfg) == 1:
        cfg = load_config(cfg["config_path"])
    return DefenseRegistry.create(name, cfg, **kwargs)
