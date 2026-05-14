from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class DefenseResult:
    original_data_prompt: str
    data_prompt: str

    detected: Optional[bool] = None
    blocked: bool = False
    sanitized: bool = False
    changed: bool = False

    removed_spans_char: List[Tuple[int, int]] = field(default_factory=list)
    removed_spans_token: List[Tuple[int, int]] = field(default_factory=list)
    removed_texts: List[str] = field(default_factory=list)

    raw_model_output: Optional[str] = None
    score: Optional[float] = None
    latency_seconds: Optional[float] = None
    cost: Optional[float] = None

    info: Dict[str, Any] = field(default_factory=dict)
