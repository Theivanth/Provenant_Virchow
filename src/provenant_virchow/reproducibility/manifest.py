from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from provenant_virchow.reproducibility.environment import collect_environment
from provenant_virchow.reproducibility.hashing import sha256_file


def get_git_provenance(root: str | Path | None = None) -> dict[str, Any]:
    directory = str(root or Path.cwd())
    def run(*args: str) -> str:
        return subprocess_output(["git", "-C", directory, *args])

    try:
        commit = run("rev-parse", "HEAD")
        status = run("status", "--porcelain")
    except RuntimeError:
        return {"commit": None, "working_tree_dirty": None}
    return {
        "commit": commit,
        "working_tree_dirty": bool(status),
    }


def subprocess_output(command: list[str]) -> str:
    import subprocess

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Git command failed")
    return result.stdout.strip()


def generate_experiment_id(
    dataset_id: str,
    model_id: str,
    seed: int,
    sequence: int = 1,
) -> str:
    def slug(value: str) -> str:
        cleaned = re.sub(r"[^A-Za-z0-9]+", "_", value.upper()).strip("_")
        return cleaned or "UNKNOWN"

    if sequence < 1:
        raise ValueError("Experiment sequence must be at least 1.")
    return f"{slug(dataset_id)}_{slug(model_id)}_SEED{seed}_{sequence:03d}"


def validate_experiment_id(experiment_id: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", experiment_id):
        raise ValueError("Experiment ID contains unsupported characters.")


def create_experiment_output_directory(
    experiments_root: str | Path,
    experiment_id: str,
) -> Path:
    validate_experiment_id(experiment_id)
    destination = Path(experiments_root) / experiment_id
    destination.mkdir(parents=True, exist_ok=False)
    return destination


def generate_reproducibility_manifest(
    experiment_id: str,
    experiment_config_path: str | Path,
    dataset_revision: dict[str, Any] | None,
    split_manifest_path: str | Path | None,
    model_provenance: dict[str, Any] | None,
    output_directory: str | Path,
    repository_root: str | Path,
    dependency_lock_path: str | Path | None = None,
    dataset_config_path: str | Path | None = None,
) -> dict[str, Any]:
    config_path = Path(experiment_config_path)
    dependency_lock = None
    if dependency_lock_path is not None:
        lock_path = Path(dependency_lock_path)
        if not lock_path.is_file():
            raise FileNotFoundError(f"Dependency lock not found: {lock_path}")
        dependency_lock = {
            "path": str(lock_path),
            "sha256": sha256_file(lock_path),
        }
    dataset_config = None
    if dataset_config_path is not None:
        dataset_path = Path(dataset_config_path)
        if not dataset_path.is_file():
            raise FileNotFoundError(f"Dataset configuration not found: {dataset_path}")
        dataset_config = {
            "path": str(dataset_path),
            "sha256": sha256_file(dataset_path),
        }
    manifest: dict[str, Any] = {
        "schema_version": "2",
        "experiment_id": experiment_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "configuration": {
            "path": str(config_path),
            "sha256": sha256_file(config_path),
        },
        "dataset_revision": dataset_revision,
        "dataset_config": dataset_config,
        "split_manifest": (
            {
                "path": str(split_manifest_path),
                "sha256": sha256_file(split_manifest_path),
            }
            if split_manifest_path is not None
            else None
        ),
        "model_checkpoint": model_provenance,
        "pretrained_dependencies": (
            model_provenance.get("pretrained_dependencies", [])
            if isinstance(model_provenance, dict)
            else []
        ),
        "code_revision": get_git_provenance(repository_root),
        "environment": collect_environment(),
        "dependency_lock": dependency_lock,
        "outputs": str(output_directory),
    }
    output_path = Path(output_directory) / "reproducibility_manifest.json"
    output_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest

