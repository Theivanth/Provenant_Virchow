from __future__ import annotations

from datetime import date
from typing import Any


APPROVAL_STATUSES = {"pending", "approved", "rejected"}
TECHNICAL_CHECKS = {
    "reproducibility",
    "performance",
    "generalisation_robustness",
    "data_split_integrity",
    "inference_performance",
    "deployment_compatibility",
    "security_operational_readiness",
    "limitations_documented",
}
COMMERCIAL_CHECKS = {
    "third_party_licensing",
    "dataset_commercial_permissions",
    "pretrained_weight_permissions",
    "redistribution_hosting_rights",
    "attribution_obligations",
    "required_agreements",
    "regulatory_applicability_review",
    "intended_use_review",
}
NON_LICENSING_COMMERCIAL_CHECKS = {
    "regulatory_applicability_review",
    "intended_use_review",
}


def validate_approval_record(
    approval: Any,
    status: str,
    description: str,
) -> None:
    required = {"status", "reviewer", "date", "evidence", "notes"}
    if not isinstance(approval, dict) or not required <= approval.keys():
        raise ValueError(
            f"{description} record requires status, reviewer, date, evidence, and notes."
        )
    if approval["status"] not in APPROVAL_STATUSES:
        raise ValueError(f"{description} has an invalid approval status.")
    if approval["status"] != status:
        raise ValueError(f"{description} approval status must match review status.")
    if status == "pending":
        return
    if not isinstance(approval["reviewer"], str) or not approval["reviewer"].strip():
        raise ValueError(f"{description} requires a reviewer identity.")
    if not isinstance(approval["date"], str):
        raise ValueError(f"{description} requires an ISO review date.")
    try:
        date.fromisoformat(approval["date"])
    except ValueError as error:
        raise ValueError(f"{description} review date must use YYYY-MM-DD.") from error
    evidence = approval["evidence"]
    if not isinstance(evidence, list) or not evidence or any(
        not isinstance(item, str) or not item.strip() for item in evidence
    ):
        raise ValueError(f"{description} requires at least one evidence reference.")


def _validate_review(
    review: Any,
    required_checks: set[str],
    description: str,
    approval_checks: set[str] | None = None,
) -> None:
    if not isinstance(review, dict):
        raise ValueError(f"{description} review must be a mapping.")
    status = review.get("status")
    if status not in APPROVAL_STATUSES:
        raise ValueError(f"{description} review has an invalid status.")
    checks = review.get("checks")
    if not isinstance(checks, dict) or checks.keys() != required_checks:
        raise ValueError(
            f"{description} review checks must include exactly: "
            + ", ".join(sorted(required_checks))
        )
    if any(not isinstance(value, bool) for value in checks.values()):
        raise ValueError(f"{description} review checks must be boolean.")
    validate_approval_record(review.get("approval"), status, description)
    if status == "approved" and not all(
        checks[name] for name in (approval_checks or required_checks)
    ):
        incomplete = sorted(
            name
            for name in (approval_checks or required_checks)
            if not checks[name]
        )
        raise ValueError(
            f"{description} cannot be approved; checks incomplete: "
            + ", ".join(incomplete)
        )


def validate_technical_review(review: Any) -> None:
    _validate_review(review, TECHNICAL_CHECKS, "Technical validation")


def validate_commercial_review(review: Any) -> None:
    _validate_review(
        review,
        COMMERCIAL_CHECKS,
        "Commercial validation",
        approval_checks=NON_LICENSING_COMMERCIAL_CHECKS,
    )


def validate_deployment_approval(deployment: Any) -> None:
    if not isinstance(deployment, dict):
        raise ValueError("Deployment approval must be a mapping.")
    approval = deployment.get("approval")
    if not isinstance(approval, dict):
        raise ValueError("Deployment approval record is required.")
    status = approval.get("status")
    if status not in APPROVAL_STATUSES:
        raise ValueError("Deployment approval has an invalid status.")
    validate_approval_record(approval, status, "Deployment")
    if status == "approved" and not deployment.get("compatible"):
        raise ValueError("Deployment cannot be approved while marked incompatible.")
