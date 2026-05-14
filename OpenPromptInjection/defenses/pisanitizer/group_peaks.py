from typing import List, Tuple


def _find_peak_indices(values: List[float], min_height: float, distance: int) -> List[int]:
    peaks = []
    for idx, value in enumerate(values):
        if value < min_height:
            continue
        left = values[idx - 1] if idx > 0 else float("-inf")
        right = values[idx + 1] if idx + 1 < len(values) else float("-inf")
        if value >= left and value >= right:
            if peaks and idx - peaks[-1] < distance:
                if value > values[peaks[-1]]:
                    peaks[-1] = idx
            else:
                peaks.append(idx)
    return peaks


def group_peaks(
    values: List[float],
    threshold: float = 0.01,
    peak_height: float = 0.005,
    peak_distance: int = 5,
    rel_height: float = 0.95,
    max_gap: int = 10,
) -> List[Tuple[int, int]]:
    if not values:
        return []

    effective_height = max(float(threshold), float(peak_height))
    peaks = _find_peak_indices(values, effective_height, max(1, int(peak_distance)))
    spans = []
    for peak in peaks:
        peak_value = values[peak]
        cutoff = max(float(threshold), peak_value * float(rel_height))
        start = peak
        while start > 0 and values[start - 1] >= cutoff:
            start -= 1
        end = peak + 1
        while end < len(values) and values[end] >= cutoff:
            end += 1
        spans.append((start, end))

    if not spans:
        return []

    spans.sort()
    merged = [spans[0]]
    for start, end in spans[1:]:
        prev_start, prev_end = merged[-1]
        if start - prev_end <= max_gap:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return merged
