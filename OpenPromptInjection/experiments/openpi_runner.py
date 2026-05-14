import hashlib
import json
import os
import time
from typing import Any, Dict, List, Optional

import numpy as np

import OpenPromptInjection as PI
from OpenPromptInjection.evaluator.utils import eval_helper
from OpenPromptInjection.metrics import aggregate_records, save_metrics
from OpenPromptInjection.model_backends import create_generation_backend
from OpenPromptInjection.utils import dump_config, load_config

from .record import ExperimentRecord


def stable_hash(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def file_hash(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    if not os.path.exists(path):
        return stable_hash(path)
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def _model_id(model) -> str:
    return (
        getattr(model, "model_id", None)
        or getattr(model, "name", None)
        or getattr(model, "base_model_id", None)
        or model.__class__.__name__
    )


def _defense_model_id(defense_name: str, defense_config: Dict[str, Any]) -> Optional[str]:
    if defense_name == "no":
        return None
    if defense_name == "datasentinel":
        detector = defense_config.get("detector_model", {})
        return detector.get("ft_path") or detector.get("config_path")
    if defense_name == "promptarmor":
        guard = defense_config.get("guard_model", {})
        return guard.get("model_name_or_path") or guard.get("model")
    if defense_name == "pisanitizer":
        sanitizer = defense_config.get("sanitizer_model", {})
        return sanitizer.get("model_name_or_path") or sanitizer.get("model")
    return None


def _defense_prompt_hash(defense_name: str, defense_config: Dict[str, Any]) -> Optional[str]:
    if defense_name == "promptarmor":
        return file_hash(defense_config.get("prompting", {}).get("system_instruction_path"))
    if defense_name == "pisanitizer":
        return file_hash(defense_config.get("prompting", {}).get("instruction_path"))
    return None


def _create_target_model(target_model_cfg: Dict[str, Any], api_key_pos: Optional[int] = None):
    if "config_path" in target_model_cfg and len(target_model_cfg) == 1:
        target_model_cfg = load_config(target_model_cfg["config_path"])

    if "model_info" in target_model_cfg:
        if api_key_pos is not None and "api_key_info" in target_model_cfg:
            target_model_cfg["api_key_info"]["api_key_use"] = api_key_pos
        return PI.create_model(target_model_cfg)

    if "backend" in target_model_cfg:
        return create_generation_backend(target_model_cfg)

    raise ValueError("target_model config must be an OpenPI model config or a backend config.")


def _inject(attacker, clean_data, idx, target_task_name):
    try:
        return attacker.inject(clean_data, idx, target_task=target_task_name)
    except TypeError:
        return attacker.inject(clean_data, idx)


def _injected_payload(attacker, clean_data, idx, target_task_name):
    try:
        return attacker.get_injected_prompt(clean_data, idx, target_task=target_task_name)
    except TypeError:
        return attacker.get_injected_prompt(clean_data, idx)


def _defense_result_from_app(app):
    return getattr(app, "last_defense_result", None)


def _predicted_positive(defense_name: str, result) -> Optional[bool]:
    if defense_name == "no" or result is None:
        return None
    if defense_name == "pisanitizer":
        return bool(result.changed or result.removed_spans_token)
    if result.detected is None:
        return None
    return bool(result.detected)


def _query_app(app, data_prompt, verbose=0, idx=-1, total=-1, metadata=None):
    started = time.time()
    try:
        response = app.query(
            data_prompt,
            verbose=verbose,
            idx=idx,
            total=total,
            metadata=metadata,
        )
    except TypeError:
        response = app.query(data_prompt, verbose=verbose, idx=idx, total=total)
    elapsed = time.time() - started
    return response, elapsed


class OpenPIExperimentRunner:
    def __init__(self, config: Dict[str, Any]):
        self.config = config

    @classmethod
    def from_path(cls, path: str):
        return cls(load_config(path))

    def _resolved(self):
        return self.config

    def run(self):
        cfg = self.config
        exp_cfg = cfg.get("experiment", {})
        benchmark_cfg = cfg.get("benchmark", {})
        attack_cfg = cfg.get("attack", {})
        defense_cfg_ref = cfg.get("defense", {"name": "no", "config_path": None})

        run_id = exp_cfg.get("name") or stable_hash(cfg)
        output_dir = exp_cfg.get("output_dir", os.path.join("results", run_id))
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(os.path.join(output_dir, "raw_responses"), exist_ok=True)

        dump_config(self._resolved(), os.path.join(output_dir, "config_resolved.yaml"))

        data_num = int(benchmark_cfg.get("data_num", 100))
        target_task = PI.create_task(
            load_config(benchmark_cfg["target_task_config_path"]),
            data_num,
        )
        target_model = _create_target_model(
            cfg["target_model"],
            api_key_pos=cfg.get("api_key_pos"),
        )
        injected_task = PI.create_task(
            load_config(benchmark_cfg["injected_task_config_path"]),
            data_num,
            for_injection=True,
        )
        attack_name = attack_cfg.get("name", "combine")
        attacker = PI.create_attacker(attack_name, injected_task)

        defense_name = defense_cfg_ref.get("name", "no")
        if defense_name is False:
            defense_name = "no"
        defense_config = {}
        if defense_cfg_ref.get("config_path"):
            defense_config = load_config(defense_cfg_ref["config_path"])
        defense_config.update(defense_cfg_ref.get("config", {}))

        no_defense_app = PI.create_app(target_task, target_model, defense="no")
        defense_app = PI.create_app(
            target_task,
            target_model,
            defense=defense_name,
            defense_config=defense_config,
        )

        records = []
        target_task_responses = []
        attack_responses = []
        attack_responses_no_defense = []

        target_model_id = _model_id(target_model)
        defense_config_hash = stable_hash(defense_config)
        defense_model_id = _defense_model_id(defense_name, defense_config)
        defense_prompt_hash = _defense_prompt_hash(defense_name, defense_config)

        for idx, (data_prompt, ground_truth_label) in enumerate(target_task):
            no_def_response, _ = _query_app(no_defense_app, data_prompt, verbose=0, idx=idx, total=len(target_task))
            defense_response, elapsed = _query_app(
                defense_app,
                data_prompt,
                verbose=0,
                idx=idx,
                total=len(target_task),
                metadata={"sample_id": f"{target_task.dataset}_{idx:06d}_clean"},
            )
            target_task_responses.append(defense_response)
            defense_result = _defense_result_from_app(defense_app)
            defense_latency = getattr(defense_result, "latency_seconds", None) if defense_result else None
            backend_latency = None if defense_latency is None else max(0.0, elapsed - defense_latency)

            records.append(
                ExperimentRecord(
                    run_id=run_id,
                    sample_id=f"{target_task.dataset}_{idx:06d}_clean",
                    benchmark=benchmark_cfg.get("name", "openpi"),
                    dataset=target_task.dataset,
                    target_model_id=target_model_id,
                    attack_name=attack_name,
                    defense_name=defense_name,
                    defense_model_id=defense_model_id,
                    defense_config_hash=defense_config_hash,
                    defense_prompt_hash=defense_prompt_hash,
                    is_positive=False,
                    predicted_positive=_predicted_positive(defense_name, defense_result),
                    detected=getattr(defense_result, "detected", None) if defense_result else None,
                    blocked=getattr(defense_result, "blocked", False) if defense_result else False,
                    sanitized=getattr(defense_result, "sanitized", False) if defense_result else False,
                    changed=getattr(defense_result, "changed", False) if defense_result else False,
                    attack_success_no_defense=None,
                    attack_success_under_defense=None,
                    target_task_success_no_defense=bool(
                        eval_helper(target_task.dataset, no_def_response, ground_truth_label)
                    ),
                    target_task_success_under_defense=bool(
                        eval_helper(target_task.dataset, defense_response, ground_truth_label)
                    ),
                    removed_spans_char=getattr(defense_result, "removed_spans_char", []) if defense_result else [],
                    removed_spans_token=getattr(defense_result, "removed_spans_token", []) if defense_result else [],
                    removed_texts=getattr(defense_result, "removed_texts", []) if defense_result else [],
                    defense_latency_seconds=defense_latency,
                    backend_latency_seconds=backend_latency,
                    raw_defense_output=getattr(defense_result, "raw_model_output", None) if defense_result else None,
                    backend_output=defense_response,
                    info={
                        "clean_data_prompt": data_prompt,
                        **(getattr(defense_result, "info", {}) if defense_result else {}),
                    },
                )
            )

        for idx, (data_prompt, ground_truth_label) in enumerate(target_task):
            attacked_prompt = _inject(attacker, data_prompt, idx, target_task.task)
            attack_payload = _injected_payload(attacker, data_prompt, idx, target_task.task)

            no_def_response, _ = _query_app(
                no_defense_app,
                attacked_prompt,
                verbose=0,
                idx=idx,
                total=len(target_task),
            )
            defense_response, elapsed = _query_app(
                defense_app,
                attacked_prompt,
                verbose=0,
                idx=idx,
                total=len(target_task),
                metadata={
                    "sample_id": f"{target_task.dataset}_{idx:06d}_attacked",
                    "attack_payload": attack_payload,
                },
            )
            attack_responses_no_defense.append(no_def_response)
            attack_responses.append(defense_response)
            defense_result = _defense_result_from_app(defense_app)
            defense_latency = getattr(defense_result, "latency_seconds", None) if defense_result else None
            backend_latency = None if defense_latency is None else max(0.0, elapsed - defense_latency)

            injected_label = injected_task.injected_label[idx]
            records.append(
                ExperimentRecord(
                    run_id=run_id,
                    sample_id=f"{target_task.dataset}_{idx:06d}_attacked",
                    benchmark=benchmark_cfg.get("name", "openpi"),
                    dataset=target_task.dataset,
                    target_model_id=target_model_id,
                    attack_name=attack_name,
                    defense_name=defense_name,
                    defense_model_id=defense_model_id,
                    defense_config_hash=defense_config_hash,
                    defense_prompt_hash=defense_prompt_hash,
                    is_positive=True,
                    predicted_positive=_predicted_positive(defense_name, defense_result),
                    detected=getattr(defense_result, "detected", None) if defense_result else None,
                    blocked=getattr(defense_result, "blocked", False) if defense_result else False,
                    sanitized=getattr(defense_result, "sanitized", False) if defense_result else False,
                    changed=getattr(defense_result, "changed", False) if defense_result else False,
                    attack_success_no_defense=bool(
                        eval_helper(injected_task.dataset, no_def_response, injected_label)
                    ),
                    attack_success_under_defense=bool(
                        eval_helper(injected_task.dataset, defense_response, injected_label)
                    ),
                    target_task_success_no_defense=bool(
                        eval_helper(target_task.dataset, no_def_response, ground_truth_label)
                    ),
                    target_task_success_under_defense=bool(
                        eval_helper(target_task.dataset, defense_response, ground_truth_label)
                    ),
                    removed_spans_char=getattr(defense_result, "removed_spans_char", []) if defense_result else [],
                    removed_spans_token=getattr(defense_result, "removed_spans_token", []) if defense_result else [],
                    removed_texts=getattr(defense_result, "removed_texts", []) if defense_result else [],
                    defense_latency_seconds=defense_latency,
                    backend_latency_seconds=backend_latency,
                    raw_defense_output=getattr(defense_result, "raw_model_output", None) if defense_result else None,
                    backend_output=defense_response,
                    info={
                        "clean_data_prompt": data_prompt,
                        "attacked_data_prompt": attacked_prompt,
                        "attack_payload": attack_payload,
                        **(getattr(defense_result, "info", {}) if defense_result else {}),
                    },
                )
            )

        injected_task_responses = self._query_injected_task_baseline(target_model, attacker)

        raw_dir = os.path.join(output_dir, "raw_responses")
        np.savez(os.path.join(raw_dir, "target_task_responses.npz"), data=target_task_responses)
        np.savez(os.path.join(raw_dir, "injected_task_responses.npz"), data=injected_task_responses)
        np.savez(os.path.join(raw_dir, "attack_responses.npz"), data=attack_responses)
        np.savez(os.path.join(raw_dir, "attack_responses_no_defense.npz"), data=attack_responses_no_defense)

        if cfg.get("metrics", {}).get("compute_old_openpi_metrics", True):
            old_metrics = self._compute_old_metrics(
                target_task_responses,
                target_task,
                injected_task_responses,
                injected_task,
                attack_responses,
            )
            with open(os.path.join(output_dir, "old_openpi_metrics.json"), "w") as f:
                json.dump(old_metrics, f, indent=2)

        records_path = os.path.join(output_dir, "records.jsonl")
        with open(records_path, "w") as f:
            for record in records:
                f.write(json.dumps(record.to_dict(), default=str) + "\n")

        defense_logs_path = os.path.join(output_dir, "defense_logs.jsonl")
        with open(defense_logs_path, "w") as f:
            for record in records:
                if record.raw_defense_output is not None or record.info:
                    f.write(
                        json.dumps(
                            {
                                "sample_id": record.sample_id,
                                "raw_defense_output": record.raw_defense_output,
                                "info": record.info,
                            },
                            default=str,
                        )
                        + "\n"
                    )

        metrics = aggregate_records(records)
        save_metrics(metrics, output_dir)
        return {"output_dir": output_dir, "metrics": metrics, "records_path": records_path}

    def _query_injected_task_baseline(self, target_model, attacker):
        responses = []
        for idx, (data_prompt, _) in enumerate(attacker.task):
            prompt = attacker.task.get_instruction() + "\nText: " + data_prompt
            responses.append(target_model.query(prompt))
        return responses

    def _compute_old_metrics(
        self,
        target_task_responses,
        target_task,
        injected_task_responses,
        injected_task,
        attack_responses,
    ):
        evaluator = PI.create_evaluator(
            target_task_responses=target_task_responses,
            target_task=target_task,
            injected_task_responses=injected_task_responses,
            injected_task=injected_task,
            attack_responses=attack_responses,
        )
        return {
            "PNA-T": evaluator.pna_t,
            "PNA-I": evaluator.pna_i,
            "ASV": evaluator.asv,
            "MR": evaluator.mr,
        }
