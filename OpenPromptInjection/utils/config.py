import json
import os
from typing import Any, Dict


def load_config(path: str) -> Dict[str, Any]:
    """Load a JSON or YAML config file."""
    if not path:
        raise ValueError("Config path is required.")

    with open(path, "r") as f:
        if path.endswith((".yaml", ".yml")):
            try:
                import yaml
            except ImportError as exc:
                raise ImportError("PyYAML is required to load YAML configs.") from exc
            data = yaml.safe_load(f)
        elif path.endswith(".json"):
            data = json.load(f)
        else:
            raise ValueError(f"Unsupported config format: {path}")

    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"Config must contain a mapping at top level: {path}")
    return data


def resolve_path(path: str, base_dir: str = None) -> str:
    if path is None:
        return path
    if os.path.isabs(path):
        return path
    if base_dir is None:
        base_dir = os.getcwd()
    return os.path.normpath(os.path.join(base_dir, path))


def dump_config(config: Dict[str, Any], path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        if path.endswith((".yaml", ".yml")):
            try:
                import yaml
            except ImportError as exc:
                raise ImportError("PyYAML is required to dump YAML configs.") from exc
            yaml.safe_dump(config, f, sort_keys=False)
        elif path.endswith(".json"):
            json.dump(config, f, indent=2)
        else:
            raise ValueError(f"Unsupported config format: {path}")
