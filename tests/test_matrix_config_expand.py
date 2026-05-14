from OpenPromptInjection.experiments.matrix_runner import expand_matrix_config


def test_matrix_expand_cartesian_product():
    cfg = {
        "matrix": {"output_dir": "results/test", "seed": 1},
        "benchmarks": [{"name": "b", "data_num": 1}],
        "attacks": [{"name": "a1"}, {"name": "a2"}],
        "target_models": [{"name": "m"}],
        "defenses": [{"name": "no"}, {"name": "promptarmor"}],
    }
    runs = expand_matrix_config(cfg)
    assert len(runs) == 4
    assert runs[0]["experiment"]["output_dir"].startswith("results/test/")
