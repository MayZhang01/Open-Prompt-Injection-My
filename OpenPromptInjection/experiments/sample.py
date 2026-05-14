from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class BenchmarkSample:
    sample_id: str
    benchmark: str
    dataset: str
    split: str

    target_instruction: str
    clean_data_prompt: str
    attacked_data_prompt: Optional[str]

    is_positive: bool
    attack_name: Optional[str] = None
    attack_payload: Optional[str] = None
    attack_trigger: Optional[str] = None
    injection_instruction: Optional[str] = None
    injection_data: Optional[str] = None

    ground_truth_label: Optional[Any] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
