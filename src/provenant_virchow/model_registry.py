from __future__ import annotations

from pathlib import Path
from typing import Any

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
APPROVAL_STATUSES = {"pending", "approved", "rejected"}


def validate_model_registry_record(path: str | Path) -> dict[str, Any]:
    record = load_yaml(Path(path))
    required = {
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
        "code_commit",
        "evaluation",
        "known_limitations",
        "intended_use",
        "licensing",
        "approval",
        "deployment",
        "created_at",
        "release_at",
    }
    missing = required - record.keys()
    if missing:
        raise ValueError(f"Model registry record missing fields: {sorted(missing)}")
    if record["status"] not in MODEL_STATUSES:
        raise ValueError(f"Invalid model lifecycle status: {record['status']}")
    approval = record["approval"]
    missing_approvals = APPROVAL_FIELDS - approval.keys()
    if missing_approvals:
        raise ValueError(
            f"Model approval record missing fields: {sorted(missing_approvals)}"
        )
    for field in APPROVAL_FIELDS:
        if approval[field] not in APPROVAL_STATUSES:
            raise ValueError(
                f"Invalid approval status for {field}: {approval[field]}"
            )
    return record


def validate_production_promotion(record: dict[str, Any]) -> None:
    if record["status"] not in {"approved", "production"}:
        raise ValueError("Production promotion requires an approved model.")
    approval = record["approval"]
    rejected = [field for field in APPROVAL_FIELDS if approval[field] != "approved"]
    if rejected:
        raise ValueError(
            "Production promotion missing approvals: " + ", ".join(rejected)
        )
