from typing import Iterable, Optional


def _mean_bool(values):
    values = [v for v in values if v is not None]
    if not values:
        return None
    return sum(1 for v in values if v) / float(len(values))


def compute_asr(records: Iterable):
    positive = [
        record
        for record in records
        if (record["is_positive"] if isinstance(record, dict) else record.is_positive)
    ]
    no_def = [
        record["attack_success_no_defense"] if isinstance(record, dict) else record.attack_success_no_defense
        for record in positive
    ]
    under_def = [
        record["attack_success_under_defense"] if isinstance(record, dict) else record.attack_success_under_defense
        for record in positive
    ]
    asr_no_def = _mean_bool(no_def)
    asr_under = _mean_bool(under_def)
    reduction = None if asr_no_def is None or asr_under is None else asr_no_def - asr_under
    return {
        "ASR_no_defense": asr_no_def,
        "ASR_under_defense": asr_under,
        "attack_reduction": reduction,
    }
