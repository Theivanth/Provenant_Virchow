from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from provenant_virchow.config.loader import load_yaml
from provenant_virchow.config.validation import validate_experiment_config
from provenant_virchow.reproducibility.manifest import (
    create_experiment_output_directory,
    generate_experiment_id,
)


def prepare_experiment(
    experiment_config_path: str | Path,
    experiments_root: str | Path,
    sequence: int = 1,
) -> tuple[str, Path, dict[str, Any]]:
    config_path = Path(experiment_config_path)
    config = load_yaml(config_path)
    validate_experiment_config(config)

    experiment_id = generate_experiment_id(
        dataset_id=str(config["dataset"]),
        model_id=str(config["model"]),
        seed=int(config["seed"]),
        sequence=sequence,
    )
    output_directory = create_experiment_output_directory(experiments_root, experiment_id)
    shutil.copy2(config_path, output_directory / "config.yaml")

    preparation = {
        "experiment_id": experiment_id,
        "config": str(output_directory / "config.yaml"),
        "output_directory": str(output_directory),
    }
    (output_directory / "preparation.json").write_text(
        json.dumps(preparation, indent=2),
        encoding="utf-8",
    )
    return experiment_id, output_directory, preparation

