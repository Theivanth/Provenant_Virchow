from __future__ import annotations

from pathlib import Path
from typing import Any

from provenant_virchow.training.seeds import PRESCRIBED_SEEDS


REQUIRED_DATASET_FIELDS = {"dataset_id", "dataset_name", "version", "task", "source"}
REQUIRED_MODEL_FIELDS = {"model_id", "model_name", "role", "architecture"}


def validate_dataset_config(config: dict[str, Any]) -> None:
    missing = REQUIRED_DATASET_FIELDS - config.keys()
    if missing:
        raise ValueError(f"Dataset config missing fields: {sorted(missing)}")


def validate_model_config(config: dict[str, Any]) -> None:
    missing = REQUIRED_MODEL_FIELDS - config.keys()
    if missing:
        raise ValueError(f"Model config missing fields: {sorted(missing)}")


def validate_experiment_config(config: dict[str, Any]) -> None:
    required = {
        "experiment_name",
        "dataset",
        "model",
        "seed",
        "training",
        "evaluation",
        "device",
        "outputs",
        "artifacts",
    }
    missing = required - config.keys()
    if missing:
        raise ValueError(f"Experiment config missing fields: {sorted(missing)}")
    if config["dataset"] is None or config["model"] is None:
        raise ValueError("Experiment dataset and model must be explicit.")
    if config["seed"] not in PRESCRIBED_SEEDS:
        raise ValueError(
            f"Experiment seed must be one of {PRESCRIBED_SEEDS}; got {config['seed']}"
        )
    if not isinstance(config["artifacts"], dict):
        raise ValueError("Experiment artifacts setting must be a mapping.")

