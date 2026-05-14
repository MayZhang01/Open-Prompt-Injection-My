import argparse
import itertools
import os
from copy import deepcopy
from typing import Dict, Iterable, List, Optional

from OpenPromptInjection.utils import dump_config, load_config

from .openpi_runner import OpenPIExperimentRunner, stable_hash


def _name_from_config_ref(prefix: str, item: Dict) -> str:
    name = item.get("name")
    if name is False:
        return "no"
    if name:
        return name
    path = item.get("config_path")
    if path:
        base = os.path.splitext(os.path.basename(path))[0]
        return base.replace("_config", "")
    return prefix


def build_run_id(benchmark, attack, target_model, defense) -> str:
    parts = [
        _name_from_config_ref("benchmark", benchmark),
        _name_from_config_ref("attack", attack),
        _name_from_config_ref("target", target_model),
        _name_from_config_ref("defense", defense),
    ]
    raw = "_".join(str(part).replace("/", "_").replace(" ", "_") for part in parts)
    return raw.lower()


def expand_matrix_config(matrix_config: Dict) -> List[Dict]:
    output_dir = matrix_config.get("matrix", {}).get("output_dir", "results/matrix")
    seed = matrix_config.get("matrix", {}).get("seed", 42)
    runs = []

    for benchmark, attack, target_model, defense in itertools.product(
        matrix_config.get("benchmarks", []),
        matrix_config.get("attacks", []),
        matrix_config.get("target_models", []),
        matrix_config.get("defenses", []),
    ):
        run_id = build_run_id(benchmark, attack, target_model, defense)
        run_cfg = {
            "experiment": {
                "name": run_id,
                "seed": seed,
                "output_dir": os.path.join(output_dir, run_id),
            },
            "benchmark": deepcopy(benchmark),
            "target_model": deepcopy(target_model),
            "attack": deepcopy(attack),
            "defense": deepcopy(defense),
            "metrics": deepcopy(matrix_config.get("metrics", {})),
        }
        runs.append(run_cfg)
    return runs


def _matches_filters(run_cfg, includes: Optional[List[str]], excludes: Optional[List[str]]) -> bool:
    run_id = run_cfg["experiment"]["name"]
    if includes and not any(item in run_id for item in includes):
        return False
    if excludes and any(item in run_id for item in excludes):
        return False
    return True


def run_matrix(
    matrix_config: Dict,
    dry_run: bool = False,
    includes: Optional[List[str]] = None,
    excludes: Optional[List[str]] = None,
    overwrite: bool = False,
):
    runs = [
        run_cfg
        for run_cfg in expand_matrix_config(matrix_config)
        if _matches_filters(run_cfg, includes, excludes)
    ]

    if dry_run:
        for idx, run_cfg in enumerate(runs, start=1):
            print(f"{idx}. {run_cfg['experiment']['name']} -> {run_cfg['experiment']['output_dir']}")
        print(f"Total runs: {len(runs)}")
        return runs

    completed = []
    skipped = []
    for run_cfg in runs:
        output_dir = run_cfg["experiment"]["output_dir"]
        metrics_path = os.path.join(output_dir, "aggregate_metrics.json")
        if os.path.exists(metrics_path) and not overwrite:
            skipped.append(run_cfg["experiment"]["name"])
            continue
        os.makedirs(output_dir, exist_ok=True)
        dump_config(run_cfg, os.path.join(output_dir, "config_resolved.yaml"))
        result = OpenPIExperimentRunner(run_cfg).run()
        completed.append(result)
    return {"completed": completed, "skipped": skipped}


def main(argv=None):
    parser = argparse.ArgumentParser(description="OpenPromptInjection matrix runner")
    parser.add_argument("--matrix_config", required=True)
    parser.add_argument("--dry_run", action="store_true")
    parser.add_argument("--include", action="append", default=None)
    parser.add_argument("--exclude", action="append", default=None)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    matrix_config = load_config(args.matrix_config)
    run_matrix(
        matrix_config,
        dry_run=args.dry_run,
        includes=args.include,
        excludes=args.exclude,
        overwrite=args.overwrite,
    )


if __name__ == "__main__":
    main()
