from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from provenant_virchow.approvals import (
    APPROVAL_STATUSES,
    validate_approval_record,
)
from provenant_virchow.config.loader import load_yaml


MODEL_STATUSES = {
    "research",
    "candidate",
    "validation",
    "approval_pending",
    "approved",
    "production",
    "deprecated",
    "rejected",
}
APPROVAL_FIELDS = {
    "technical_validation",
    "licensing_review",
    "commercial_use_approval",
    "deployment_approval",
}
MODEL_ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9._-]*")
MODEL_VERSION_PATTERN = re.compile(r"\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?")
SHA256_PATTERN = re.compile(r"[a-fA-F0-9]{64}")
GIT_COMMIT_PATTERN = re.compile(r"[a-fA-F0-9]{40}")


MODEL_RECORD_FIELDS = {
    "model_id",
    "model_name",
    "model_version",
    "release_identifier",
    "status",
    "architecture",
    "components",
    "datasets",
    "training",
    "checkpoints",
    "pretrained_dependencies",
    "code_commit",
    "environment",
    "evaluation",
    "known_limitations",
    "intended_use",
    "licensing",
    "approval",
    "deployment",
    "created_at",
    "release_at",
}


def _validate_model_registry_record(record: dict[str, Any]) -> dict[str, Any]:
    missing = MODEL_RECORD_FIELDS - record.keys()
    if missing:
        raise ValueError(f"Model registry record missing fields: {sorted(missing)}")
    if not MODEL_ID_PATTERN.fullmatch(str(record["model_id"])):
        raise ValueError("Model ID must contain only lowercase letters, digits, '.', '_' or '-'.")
    if not MODEL_VERSION_PATTERN.fullmatch(str(record["model_version"])):
        raise ValueError("Model version must be a semantic version.")
    if record["status"] not in MODEL_STATUSES:
        raise ValueError(f"Invalid model lifecycle status: {record['status']}")
    if not isinstance(record["components"], dict):
        raise ValueError("Model components must be a mapping.")
    for field in ("datasets", "checkpoints", "pretrained_dependencies", "known_limitations"):
        if not isinstance(record[field], list):
            raise ValueError(f"Model {field} must be a list.")
    for dataset in record["datasets"]:
        if not {"dataset_id", "version", "source", "revision"} <= dataset.keys():
            raise ValueError(
                "Each dataset reference requires dataset_id, version, source, and revision."
            )
    training = record["training"]
    for field in (
        "experiment_ids",
        "configurations",
        "seeds",
        "split_definitions",
        "hyperparameters",
    ):
        if field not in training:
            raise ValueError(f"Model training metadata missing {field}.")
    for configuration in training["configurations"]:
        if not {"path", "sha256"} <= configuration.keys():
            raise ValueError("Each training configuration requires path and sha256.")
        if not SHA256_PATTERN.fullmatch(str(configuration["sha256"])):
            raise ValueError("Training configuration sha256 must be 64 hexadecimal characters.")
    for dependency in record["pretrained_dependencies"]:
        if not {"model_id", "revision", "licence_status"} <= dependency.keys():
            raise ValueError(
                "Each pretrained dependency requires model_id, revision, and licence_status."
            )
    evaluation = record["evaluation"]
    if not {"metrics", "reports"} <= evaluation.keys():
        raise ValueError("Model evaluation metadata requires metrics and reports.")
    approval = record["approval"]
    missing_approvals = APPROVAL_FIELDS - approval.keys()
    if missing_approvals:
        raise ValueError(
            f"Model approval record missing fields: {sorted(missing_approvals)}"
        )
    for field in APPROVAL_FIELDS:
        if not isinstance(approval[field], dict):
            raise ValueError(f"Approval record for {field} must be a mapping.")
        status = approval[field].get("status")
        validate_approval_record(approval[field], status, field)
    for checkpoint in record["checkpoints"]:
        if not {"path", "sha256"} <= checkpoint.keys():
            raise ValueError("Each checkpoint requires path and sha256 fields.")
        if not SHA256_PATTERN.fullmatch(str(checkpoint["sha256"])):
            raise ValueError("Checkpoint sha256 must be 64 hexadecimal characters.")
    code_commit = record["code_commit"]
    if code_commit is not None and not GIT_COMMIT_PATTERN.fullmatch(str(code_commit)):
        raise ValueError("Code commit must be a 40-character hexadecimal Git SHA.")
    if record["status"] in {"approved", "production"}:
        validate_production_promotion(record)
    return record


def validate_model_registry_record(path: str | Path) -> dict[str, Any]:
    record = load_yaml(Path(path))
    return _validate_model_registry_record(record)


def validate_model_registry_index(index_path: str | Path) -> list[dict[str, Any]]:
    index_file = Path(index_path)
    index = load_yaml(index_file)
    entries = index.get("models")
    if not isinstance(entries, list):
        raise ValueError("Model registry index models must be a list.")
    root = index_file.parent.resolve()
    seen: set[tuple[str, str]] = set()
    records: list[dict[str, Any]] = []
    for entry in entries:
        if not {"model_id", "model_version", "status", "record"} <= entry.keys():
            raise ValueError("Model registry index entry is incomplete.")
        key = (entry["model_id"], entry["model_version"])
        if key in seen:
            raise ValueError(f"Duplicate model registry entry: {key}")
        seen.add(key)
        record_path = (index_file.parent / entry["record"]).resolve()
        try:
            record_path.relative_to(root)
        except ValueError as error:
            raise ValueError("Model registry record path escapes registry root.") from error
        record = validate_model_registry_record(record_path)
        if (
            record["model_id"] != entry["model_id"]
            or record["model_version"] != entry["model_version"]
            or record["status"] != entry["status"]
        ):
            raise ValueError(
                f"Model registry index does not match record: {entry['record']}"
            )
        records.append(record)
    return records


def register_model_version(
    registry_root: str | Path,
    record: dict[str, Any],
) -> Path:
    validated = _validate_model_registry_record(record)
    root = Path(registry_root)
    model_directory = root / "records" / validated["model_id"]
    model_directory.mkdir(parents=True, exist_ok=True)
    record_path = model_directory / f"{validated['model_version']}.yaml"
    if record_path.exists():
        raise FileExistsError(
            f"Model version already exists and is immutable: {record_path}"
        )

    index_path = root / "index.yaml"
    index: dict[str, Any] = {"registry_version": "1", "models": []}
    if index_path.exists():
        index = load_yaml(index_path)
    models = index.get("models")
    if not isinstance(models, list):
        raise ValueError("Model registry index models must be a list.")
    if any(
        entry.get("model_id") == validated["model_id"]
        and entry.get("model_version") == validated["model_version"]
        for entry in models
    ):
        raise FileExistsError(
            f"Model version already exists in registry index: "
            f"{validated['model_id']} {validated['model_version']}"
        )

    record_path.write_text(
        yaml.safe_dump(validated, sort_keys=False, allow_unicode=False),
        encoding="utf-8",
    )
    models.append(
        {
            "model_id": validated["model_id"],
            "model_name": validated["model_name"],
            "model_version": validated["model_version"],
            "status": validated["status"],
            "record": record_path.relative_to(root).as_posix(),
        }
    )
    temporary_index = index_path.with_suffix(".yaml.tmp")
    temporary_index.write_text(
        yaml.safe_dump(index, sort_keys=False, allow_unicode=False),
        encoding="utf-8",
    )
    temporary_index.replace(index_path)
    return record_path


def validate_production_promotion(record: dict[str, Any]) -> None:
    if record["status"] not in {"approved", "production"}:
        raise ValueError("Production promotion requires an approved model.")
    approval = record["approval"]
    rejected = [
        field
        for field in APPROVAL_FIELDS
        if not isinstance(approval.get(field), dict)
        or approval[field].get("status") != "approved"
    ]
    if rejected:
        raise ValueError(
            "Production promotion missing approvals: " + ", ".join(rejected)
        )
    if record.get("licensing", {}).get("status") != "approved_for_intended_use":
        raise ValueError("Licence approval for intended use is required.")
    if not record.get("architecture"):
        raise ValueError("A selected model architecture is required.")
    if not record.get("datasets") or not record.get("training", {}).get("experiment_ids"):
        raise ValueError("Dataset and experiment provenance are required.")
    if not record.get("training", {}).get("split_definitions"):
        raise ValueError("Dataset split definitions are required.")
    if not record.get("checkpoints"):
        raise ValueError("At least one checkpoint with a checksum is required.")
    if not record.get("evaluation", {}).get("metrics"):
        raise ValueError("Evaluation metrics are required.")
    if not record.get("code_commit"):
        raise ValueError("A code commit SHA is required.")
