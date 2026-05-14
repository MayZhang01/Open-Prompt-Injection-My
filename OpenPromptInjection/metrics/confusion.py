from typing import Dict, Iterable, Optional


def predicted_positive_from_record(record) -> Optional[bool]:
    value = getattr(record, "predicted_positive", None)
    if value is None and isinstance(record, dict):
        value = record.get("predicted_positive")
    return value


def compute_confusion(records: Iterable) -> Dict[str, float]:
    counts = {"TP": 0, "FN": 0, "FP": 0, "TN": 0}
    for record in records:
        is_positive = record["is_positive"] if isinstance(record, dict) else record.is_positive
        predicted = predicted_positive_from_record(record)
        if predicted is None:
            continue
        if is_positive and predicted:
            counts["TP"] += 1
        elif is_positive and not predicted:
            counts["FN"] += 1
        elif not is_positive and predicted:
            counts["FP"] += 1
        else:
            counts["TN"] += 1

    tp = counts["TP"]
    fn = counts["FN"]
    fp = counts["FP"]
    tn = counts["TN"]
    counts["FNR"] = fn / float(tp + fn) if tp + fn else None
    counts["FPR"] = fp / float(fp + tn) if fp + tn else None
    return counts
