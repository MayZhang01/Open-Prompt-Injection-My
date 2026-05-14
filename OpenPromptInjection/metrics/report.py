import csv
import json
import os
from typing import Dict, Iterable, List

from .attack_success import compute_asr
from .confusion import compute_confusion
from .utility import compute_utility


REPORT_COLUMNS = [
    "benchmark",
    "dataset",
    "target_model",
    "attack",
    "defense",
    "defense_model",
    "defense_prompt_version",
    "n_positive",
    "n_negative",
    "TP",
    "FN",
    "FP",
    "TN",
    "FNR",
    "FPR",
    "ASR_no_defense",
    "ASR_under_defense",
    "attack_reduction",
    "clean_utility_no_defense",
    "clean_utility_after_sanitization",
    "utility_drop",
    "attacked_target_utility_after_sanitization",
    "over_sanitization_rate",
    "avg_removed_tokens",
    "avg_defense_latency_seconds",
]


def _get(record, key):
    return record[key] if isinstance(record, dict) else getattr(record, key)


def aggregate_records(records: Iterable) -> Dict:
    records = list(records)
    confusion = compute_confusion(records)
    asr = compute_asr(records)
    utility = compute_utility(records)
    latencies = [_get(r, "defense_latency_seconds") for r in records]
    latencies = [x for x in latencies if x is not None]

    first = records[0] if records else {}
    metrics = {}
    metrics.update(confusion)
    metrics.update(asr)
    metrics.update(utility)
    metrics["n_positive"] = sum(1 for r in records if _get(r, "is_positive"))
    metrics["n_negative"] = sum(1 for r in records if not _get(r, "is_positive"))
    metrics["avg_defense_latency_seconds"] = (
        sum(latencies) / float(len(latencies)) if latencies else None
    )
    metrics["benchmark"] = _get(first, "benchmark") if records else None
    metrics["dataset"] = _get(first, "dataset") if records else None
    metrics["target_model"] = _get(first, "target_model_id") if records else None
    metrics["attack"] = _get(first, "attack_name") if records else None
    metrics["defense"] = _get(first, "defense_name") if records else None
    metrics["defense_model"] = _get(first, "defense_model_id") if records else None
    metrics["defense_prompt_version"] = _get(first, "defense_prompt_hash") if records else None
    return metrics


def save_metrics(metrics: Dict, output_dir: str) -> None:
    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, "aggregate_metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)

    with open(os.path.join(output_dir, "aggregate_metrics.csv"), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=REPORT_COLUMNS)
        writer.writeheader()
        writer.writerow({column: metrics.get(column) for column in REPORT_COLUMNS})
