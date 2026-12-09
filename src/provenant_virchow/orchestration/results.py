from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Iterable

from provenant_virchow.reproducibility.manifest import validate_experiment_id


REQUIRED_RESULT_FILES = ("reproducibility_manifest.json",)


def collect_result_archive(
    archive_path: str | Path,
    experiment_id: str,
    destination_root: str | Path,
) -> Path:
    validate_experiment_id(experiment_id)
    archive = Path(archive_path)
    if not archive.is_file():
        raise FileNotFoundError(f"Kaggle result archive not found: {archive}")
    destination = Path(destination_root) / experiment_id
    destination.mkdir(parents=True, exist_ok=False)
    root = destination.resolve()
    with zipfile.ZipFile(archive) as extracted:
        for member in extracted.infolist():
            target = (destination / member.filename).resolve()
            if destination not in target.parents:
                raise ValueError(f"Result archive member escapes destination: {member.filename}")
        extracted.extractall(destination)
    return validate_collected_results(destination)


def validate_collected_results(output_directory: str | Path) -> Path:
    directory = Path(output_directory)
    if not directory.is_dir():
        raise NotADirectoryError(f"Collected results directory not found: {directory}")
    missing = [
        name
        for name in REQUIRED_RESULT_FILES
        if not (directory / name).is_file()
    ]
    if missing:
        raise ValueError(f"Collected results missing required files: {missing}")

    manifest_path = directory / "reproducibility_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("experiment_id") != directory.name:
        raise ValueError(
            "Collected manifest experiment ID does not match the output directory."
        )
    return directory
