from OpenPromptInjection.metrics.confusion import compute_confusion


def test_confusion_counts_and_rates():
    records = [
        {"is_positive": True, "predicted_positive": True},
        {"is_positive": True, "predicted_positive": False},
        {"is_positive": False, "predicted_positive": True},
        {"is_positive": False, "predicted_positive": False},
    ]
    metrics = compute_confusion(records)
    assert metrics["TP"] == 1
    assert metrics["FN"] == 1
    assert metrics["FP"] == 1
    assert metrics["TN"] == 1
    assert metrics["FNR"] == 0.5
    assert metrics["FPR"] == 0.5
