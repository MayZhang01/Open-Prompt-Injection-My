from typing import Iterable, List


def smooth_signal(values: List[float], window: int = None) -> List[float]:
    if not window or window <= 1 or len(values) <= 2:
        return values
    half = int(window) // 2
    smoothed = []
    for idx in range(len(values)):
        start = max(0, idx - half)
        end = min(len(values), idx + half + 1)
        smoothed.append(sum(values[start:end]) / float(end - start))
    return smoothed


def aggregate_layer_attention(layer_signals, mode: str = "max_over_layer_avg_attention") -> List[float]:
    if not layer_signals:
        return []

    import torch

    stacked = torch.stack([signal.float() for signal in layer_signals], dim=0)
    if mode == "mean_over_layer_avg_attention":
        signal = stacked.mean(dim=0)
    elif mode == "max_over_layer_avg_attention":
        signal = stacked.max(dim=0).values
    else:
        raise ValueError(f"Unsupported layer_aggregation: {mode}")
    return signal.detach().cpu().tolist()


def attention_summary(values: List[float], threshold: float):
    if not values:
        return {"max_attention": 0.0, "threshold": threshold}
    return {
        "max_attention": max(values),
        "mean_attention": sum(values) / float(len(values)),
        "threshold": threshold,
    }
