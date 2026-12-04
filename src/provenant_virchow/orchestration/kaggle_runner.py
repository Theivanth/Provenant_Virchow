from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from provenant_virchow.config.loader import load_yaml
from provenant_virchow.config.validation import validate_experiment_config
from provenant_virchow.reproducibility.environment import collect_environment
from provenant_virchow.reproducibility.manifest import (
    create_experiment_output_directory,
    generate_experiment_id,
    generate_reproducibility_manifest,
)
from provenant_virchow.orchestration.pipelines import resolve_existing_runner
from provenant_virchow.training.device import select_device
from provenant_virchow.training.seeds import set_reproducible_seed


SUPPORTED_INTEGRATIONS = {"txl-pbc", "gram-stain", "camelyon17", "raabin-wbc"}


def run_kaggle_experiment(
    experiment_config_path: str | Path,
    experiments_root: str | Path,
    *,
    repository_root: str | Path,
    dry_run: bool = False,
    sequence: int = 1,
) -> tuple[str, Path]:
    config_path = Path(experiment_config_path)
    config = load_yaml(config_path)
    validate_experiment_config(config)
    if str(config["dataset"]) not in SUPPORTED_INTEGRATIONS:
        raise ValueError(f"Unknown frozen dataset: {config['dataset']}")

    experiment_id = generate_experiment_id(
        str(config["dataset"]),
        str(config["model"]),
        int(config["seed"]),
        sequence,
    )
    output_directory = create_experiment_output_directory(experiments_root, experiment_id)
    shutil.copy2(config_path, output_directory / "config.yaml")

    seed = set_reproducible_seed(int(config["seed"]))
    try:
        device = select_device(str(config["device"]))
    except RuntimeError as error:
        device = f"unavailable: {error}"

    environment = collect_environment()
    environment["selected_device"] = device
    environment["seed"] = seed
    environment["accelerator_detected"] = environment.get("cuda", {}).get("available", False)
    (output_directory / "environment.txt").write_text(
        json.dumps(environment, indent=2),
        encoding="utf-8",
    )

    manifest = generate_reproducibility_manifest(
        experiment_id=experiment_id,
        experiment_config_path=output_directory / "config.yaml",
        dataset_revision=None,
        split_manifest_path=None,
        model_provenance={"model_id": config["model"], "checkpoint": None},
        output_directory=output_directory,
        repository_root=repository_root,
        dependency_lock_path=Path(__file__).resolve().parents[3] / "requirements-lock.txt",
        dataset_config_path=(
            Path(__file__).resolve().parents[3]
            / "configs"
            / "datasets"
            / f"{str(config['dataset']).replace('-', '_')}.yaml"
        ),
    )

    log_lines = [
        f"experiment_id={experiment_id}",
        f"seed={seed}",
        f"dataset={config['dataset']}",
        f"model={config['model']}",
        f"selected_device={device}",
    ]
    if dry_run:
        log_lines.append("status=dry-run-ready-for-stage-5-pipeline-integration")
    else:
        runner = resolve_existing_runner(str(config["dataset"]), repository_root)
        log_lines.append(f"existing_runner={runner}")
        log_lines.append("status=delegated-to-existing-pathsaas-pipeline")
    (output_directory / "run.log").write_text(
        "\n".join(log_lines) + "\n",
        encoding="utf-8",
    )
    return experiment_id, output_directory
