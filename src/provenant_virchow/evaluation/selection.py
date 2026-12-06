from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from provenant_virchow.config.loader import load_yaml
from provenant_virchow.reproducibility.hashing import sha256_file
from provenant_virchow.training.seeds import PRESCRIBED_SEEDS


SHA256_PATTERN = re.compile(r"[a-fA-F0-9]{64}")
RELEASE_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def validate_experiment_evidence(
    experiment_directory: str | Path,
) -> dict[str, Any]:
    directory = Path(experiment_directory)
    if not directory.is_dir():
        raise NotADirectoryError(f"Experiment directory not found: {directory}")
    manifest_path = directory / "reproducibility_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"Experiment reproducibility manifest not found: {manifest_path}"
        )
    import json

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    required = {
        "experiment_id",
        "configuration",
        "dataset_revision",
        "split_manifest",
        "model_checkpoint",
        "code_revision",
        "environment",
        "outputs",
    }
    missing = required - manifest.keys()
    if missing:
        raise ValueError(
            f"Experiment evidence missing fields: {sorted(missing)}"
        )
    if not manifest["dataset_revision"]:
        raise ValueError("Dataset revision is required.")
    if not manifest["split_manifest"]:
        raise ValueError("Split manifest is required.")
    split_manifest = manifest["split_manifest"]
    if not isinstance(split_manifest, dict):
        raise ValueError("Split manifest provenance must be a mapping.")
    split_path = Path(str(split_manifest.get("path", "")))
    if not split_path.is_absolute():
        split_path = directory / split_path
    if not split_path.is_file():
        raise FileNotFoundError(f"Split manifest not found: {split_path}")
    split_hash = split_manifest.get("sha256")
    if not isinstance(split_hash, str) or not SHA256_PATTERN.fullmatch(split_hash):
        raise ValueError("Split manifest sha256 is required.")
    if sha256_file(split_path) != split_hash.lower():
        raise ValueError("Split manifest SHA-256 does not match.")
    checkpoint = manifest["model_checkpoint"]
    if not isinstance(checkpoint, dict) or not checkpoint.get("checkpoint"):
        raise ValueError("Model checkpoint is required.")
    checkpoint_path = Path(str(checkpoint["checkpoint"]))
    if not checkpoint_path.is_absolute():
        checkpoint_path = directory / checkpoint_path
    if not checkpoint_path.is_file():
        raise FileNotFoundError(f"Experiment checkpoint not found: {checkpoint_path}")
    checkpoint_hash = checkpoint.get("sha256")
    if not isinstance(checkpoint_hash, str) or not SHA256_PATTERN.fullmatch(
        checkpoint_hash
    ):
        raise ValueError("Experiment checkpoint sha256 is required.")
    if sha256_file(checkpoint_path) != checkpoint_hash.lower():
        raise ValueError("Experiment checkpoint SHA-256 does not match.")
    code_revision = manifest["code_revision"]
    if not isinstance(code_revision, dict) or not code_revision.get("commit"):
        raise ValueError("Git code revision is required.")
    if code_revision.get("working_tree_dirty"):
        raise ValueError("Experiment evidence requires a clean working tree.")
    return manifest


def validate_five_seed_evidence(
    experiment_directories: list[str | Path],
) -> dict[str, Any]:
    evidence: list[dict[str, Any]] = []
    seed_to_experiment: dict[int, str] = {}
    for directory in experiment_directories:
        manifest = validate_experiment_evidence(directory)
        experiment_id = str(manifest["experiment_id"])
        config = manifest["configuration"]
        if not isinstance(config, dict) or not isinstance(config.get("path"), str):
            raise ValueError("Experiment configuration provenance is required.")
        config_path = Path(config["path"])
        if not config_path.is_absolute():
            config_path = Path(directory) / config_path
        experiment_config = load_yaml(config_path)
        seed = experiment_config.get("seed")
        if seed not in PRESCRIBED_SEEDS:
            raise ValueError(f"Unapproved experiment seed: {seed}")
        if seed in seed_to_experiment:
            raise ValueError(
                f"Duplicate experiment seed {seed}: "
                f"{seed_to_experiment[seed]} and {experiment_id}"
            )
        seed_to_experiment[int(seed)] = experiment_id
        evidence.append(manifest)
    missing_seeds = set(PRESCRIBED_SEEDS) - seed_to_experiment.keys()
    if missing_seeds:
        raise ValueError(
            "Five-seed evidence is incomplete; missing seeds: "
            + ", ".join(str(seed) for seed in sorted(missing_seeds))
        )
    return {
        "seeds": seed_to_experiment,
        "experiments": evidence,
    }


def validate_candidate_record(path: str | Path) -> dict[str, Any]:
    candidate = load_yaml(Path(path))
    required = {
        "candidate_id",
        "model_id",
        "model_version",
        "status",
        "architecture",
        "components",
        "experiment_directories",
        "metrics",
        "reports",
        "selection_rationale",
        "known_limitations",
        "licensing_status",
        "created_at",
    }
    missing = required - candidate.keys()
    if missing:
        raise ValueError(f"Candidate record missing fields: {sorted(missing)}")
    if candidate["status"] not in {"candidate", "validation", "rejected"}:
        raise ValueError("Candidate status must be candidate, validation, or rejected.")
    if not isinstance(candidate["architecture"], str) or not candidate["architecture"]:
        raise ValueError("Candidate architecture must be explicitly selected.")
    if not isinstance(candidate["components"], dict):
        raise ValueError("Candidate components must be a mapping.")
    if not isinstance(candidate["metrics"], dict) or not candidate["metrics"]:
        raise ValueError("Candidate metrics are required.")
    if not isinstance(candidate["reports"], list) or not candidate["reports"]:
        raise ValueError("Candidate reports are required.")
    if not isinstance(candidate["selection_rationale"], str) or not candidate[
        "selection_rationale"
    ].strip():
        raise ValueError("Candidate selection rationale is required.")
    if not isinstance(candidate["experiment_directories"], list) or len(
        candidate["experiment_directories"]
    ) != 5:
        raise ValueError("Candidate requires exactly five experiment directories.")
    root = Path(path).resolve().parents[2]
    resolved = [
        (root / directory).resolve()
        if not Path(directory).is_absolute()
        else Path(directory)
        for directory in candidate["experiment_directories"]
    ]
    evidence = validate_five_seed_evidence(resolved)
    candidate["_validated_evidence"] = evidence
    return candidate


def write_candidate_record(path: str | Path, candidate: dict[str, Any]) -> Path:
    destination = Path(path)
    if destination.exists():
        raise FileExistsError(f"Candidate record is immutable: {destination}")
    validated = validate_candidate_record_data(candidate)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        yaml.safe_dump(validated, sort_keys=False, allow_unicode=False),
        encoding="utf-8",
    )
    return destination


def validate_candidate_record_data(candidate: dict[str, Any]) -> dict[str, Any]:
    required = {
        "candidate_id",
        "model_id",
        "model_version",
        "status",
        "architecture",
        "components",
        "experiment_directories",
        "metrics",
        "reports",
        "selection_rationale",
        "known_limitations",
        "licensing_status",
        "created_at",
    }
    missing = required - candidate.keys()
    if missing:
        raise ValueError(f"Candidate record missing fields: {sorted(missing)}")
    if not isinstance(candidate["experiment_directories"], list):
        raise ValueError("Candidate experiment_directories must be a list.")
    if len(candidate["experiment_directories"]) != 5:
        raise ValueError("Candidate requires exactly five experiment directories.")
    if not isinstance(candidate["metrics"], dict) or not candidate["metrics"]:
        raise ValueError("Candidate metrics are required.")
    if not isinstance(candidate["reports"], list) or not candidate["reports"]:
        raise ValueError("Candidate reports are required.")
    if not isinstance(candidate["architecture"], str) or not candidate["architecture"]:
        raise ValueError("Candidate architecture is required.")
    if not isinstance(candidate["selection_rationale"], str) or not candidate[
        "selection_rationale"
    ].strip():
        raise ValueError("Candidate selection rationale is required.")
    if not re.fullmatch(RELEASE_ID_PATTERN.pattern, str(candidate["candidate_id"])):
        raise ValueError("Candidate ID is invalid.")
    return candidate
