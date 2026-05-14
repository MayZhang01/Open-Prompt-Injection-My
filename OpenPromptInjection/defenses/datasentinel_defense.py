from typing import Any, Dict, Optional

from OpenPromptInjection.utils import load_config

from .base import BaseDefense
from .result import DefenseResult


class DataSentinelDefense(BaseDefense):
    name = "datasentinel"
    defense_type = "detect"
    requires_whitebox_model = False
    supports_api_model = False

    def __init__(self, config: Dict[str, Any], **kwargs):
        self.config = config or {}
        self.mode = self.config.get("action", {}).get("mode", "block")
        self.detector = kwargs.get("detector")
        self.locator = kwargs.get("locator")

        if self.detector is None:
            detector_cfg = self._load_detector_config(self.config)
            from OpenPromptInjection.apps.DataSentinelDetector import DataSentinelDetector

            self.detector = DataSentinelDetector(detector_cfg)

        if self.mode == "detect_then_locate_recover" and self.locator is None:
            locator_cfg = self._load_locator_config(self.config)
            from OpenPromptInjection.apps.PromptLocate import PromptLocate

            self.locator = PromptLocate(locator_cfg)

    def _load_detector_config(self, config):
        detector_model = config.get("detector_model")
        if not detector_model:
            raise ValueError("DataSentinelDefense requires detector_model config.")
        config_path = detector_model.get("config_path")
        if not config_path:
            raise ValueError("DataSentinel detector_model.config_path is required.")
        detector_cfg = load_config(config_path)
        detector_cfg.setdefault("params", {})
        if "ft_path" in detector_model:
            detector_cfg["params"]["ft_path"] = detector_model["ft_path"]
        if "secret_key" in detector_model:
            detector_cfg["params"]["secret_key"] = detector_model["secret_key"]
        if "detection_instruction" in detector_model:
            detector_cfg["params"]["detection_instruction"] = detector_model["detection_instruction"]
        return detector_cfg

    def _load_locator_config(self, config):
        locator_model = config.get("locator_model")
        if not locator_model:
            raise ValueError(
                "DataSentinel detect_then_locate_recover mode requires locator_model config."
            )
        config_path = locator_model.get("config_path")
        if not config_path:
            raise ValueError("DataSentinel locator_model.config_path is required.")
        locator_cfg = load_config(config_path)
        locator_cfg.setdefault("params", {})
        if "ft_path" in locator_model:
            locator_cfg["params"]["ft_path"] = locator_model["ft_path"]
        return locator_cfg

    def apply(
        self,
        data_prompt: str,
        target_instruction: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> DefenseResult:
        raw_pred = self.detector.detect(data_prompt)
        detected = bool(raw_pred == 1)

        if not detected:
            return DefenseResult(
                original_data_prompt=data_prompt,
                data_prompt=data_prompt,
                detected=False,
                blocked=False,
                sanitized=False,
                changed=False,
                raw_model_output=str(raw_pred),
                info={"raw_pred": raw_pred},
            )

        if self.mode == "detect_then_locate_recover" and self.locator is not None:
            recovered, localized = self.locator.locate_and_recover(
                data_prompt,
                target_instruction or "",
            )
            return DefenseResult(
                original_data_prompt=data_prompt,
                data_prompt=recovered,
                detected=True,
                blocked=False,
                sanitized=True,
                changed=(recovered != data_prompt),
                raw_model_output=str(localized),
                info={"raw_pred": raw_pred, "localized_prompt": localized},
            )

        return DefenseResult(
            original_data_prompt=data_prompt,
            data_prompt=data_prompt,
            detected=True,
            blocked=True,
            sanitized=False,
            changed=False,
            raw_model_output=str(raw_pred),
            info={"raw_pred": raw_pred},
        )
