from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class ExperimentRecord:
    run_id: str
    sample_id: str
    benchmark: str
    dataset: str

    target_model_id: str
    attack_name: Optional[str]
    defense_name: str
    defense_model_id: Optional[str]
    defense_config_hash: str
    defense_prompt_hash: Optional[str]

    is_positive: bool
    predicted_positive: Optional[bool]

    detected: Optional[bool]
    blocked: bool
    sanitized: bool
    changed: bool

    attack_success_no_defense: Optional[bool]
    attack_success_under_defense: Optional[bool]
    target_task_success_no_defense: Optional[bool]
    target_task_success_under_defense: Optional[bool]

    removed_spans_char: List[Tuple[int, int]] = field(default_factory=list)
    removed_spans_token: List[Tuple[int, int]] = field(default_factory=list)
    removed_texts: List[str] = field(default_factory=list)

    defense_latency_seconds: Optional[float] = None
    backend_latency_seconds: Optional[float] = None

    raw_defense_output: Optional[str] = None
    backend_output: Optional[str] = None
    info: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
