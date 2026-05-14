from typing import Any, Dict, Optional

from OpenPromptInjection.defenses.base import BaseDefense
from OpenPromptInjection.defenses.result import DefenseResult

from .sanitizer import PISanitizerCore


def _collect(debug, key):
    items = []
    for iteration in debug.get("iterations", []):
        items.extend(iteration.get(key, []))
    return items


class PISanitizerDefense(BaseDefense):
    name = "pisanitizer"
    defense_type = "sanitize"
    requires_whitebox_model = True
    supports_api_model = False

    def __init__(self, config: Dict[str, Any], **kwargs):
        self.config = config or {}
        self.core = kwargs.get("core") or PISanitizerCore(
            self.config,
            backend=kwargs.get("backend"),
        )

    def apply(
        self,
        data_prompt: str,
        target_instruction: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> DefenseResult:
        cleaned, debug = self.core.sanitize(data_prompt)
        removed_token_spans = _collect(debug, "removed_token_spans")
        removed_char_spans = _collect(debug, "removed_char_spans")
        removed_texts = _collect(debug, "removed_texts")
        changed = cleaned != data_prompt

        return DefenseResult(
            original_data_prompt=data_prompt,
            data_prompt=cleaned,
            detected=changed,
            blocked=False,
            sanitized=True,
            changed=changed,
            removed_spans_char=removed_char_spans,
            removed_spans_token=removed_token_spans,
            removed_texts=removed_texts,
            info=debug,
        )


__all__ = ["PISanitizerCore", "PISanitizerDefense"]
