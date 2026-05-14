from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from .result import DefenseResult


class BaseDefense(ABC):
    name = "base"
    defense_type = "detect"
    requires_whitebox_model = False
    supports_api_model = True

    @abstractmethod
    def apply(
        self,
        data_prompt: str,
        target_instruction: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> DefenseResult:
        raise NotImplementedError
