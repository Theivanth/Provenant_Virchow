from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from provenant_virchow.config.loader import load_yaml


ASSET_REQUIRED_FIELDS = {
    "asset_id",
    "asset_name",
    "asset_category",
    "source_url",
    "owner",
    "version",
    "licence_name",
    "commercial_use",
    "review_status",
}
ASSET_REVIEW_STATUSES = {
    "not_reviewed",
    "reviewed_no_issue_identified",
    "potential_conflict",
    "manual_review_required",
    "permission_required",
    "commercial_use_unclear",
    "commercial_use_restricted",
    "resolved",
    "approved_for_intended_use",
}
CONFLICT_STATUSES = ASSET_REVIEW_STATUSES


def validate_license_registry(path: str | Path) -> dict[str, Any]:
    registry = load_yaml(Path(path))
    assets = registry.get("assets")
    if not isinstance(assets, list):
        raise ValueError("Licence registry assets must be a list.")
    identifiers: set[str] = set()
    for asset in assets:
        missing = ASSET_REQUIRED_FIELDS - asset.keys()
        if missing:
            raise ValueError(
                f"Licence asset missing fields: {sorted(missing)}"
            )
        asset_id = asset["asset_id"]
        if asset_id in identifiers:
            raise ValueError(f"Duplicate licence asset ID: {asset_id}")
        identifiers.add(asset_id)
        if asset["review_status"] not in ASSET_REVIEW_STATUSES:
            raise ValueError(
                f"Invalid licence review status: {asset['review_status']}"
            )
    return registry


def validate_license_conflicts(path: str | Path) -> dict[str, Any]:
    conflicts = load_yaml(Path(path))
    entries = conflicts.get("conflicts")
    if not isinstance(entries, list):
        raise ValueError("Licence conflicts must be a list.")
    identifiers: set[str] = set()
    for conflict in entries:
        required = {
            "conflict_id",
            "asset_id",
            "asset_version",
            "status",
            "affected_components",
            "activities",
            "issue",
            "decision_required",
            "evidence",
            "date_checked",
        }
        missing = required - conflict.keys()
        if missing:
            raise ValueError(
                f"Licence conflict missing fields: {sorted(missing)}"
            )
        conflict_id = conflict["conflict_id"]
        if conflict_id in identifiers:
            raise ValueError(f"Duplicate licence conflict ID: {conflict_id}")
        identifiers.add(conflict_id)
        if conflict["status"] not in CONFLICT_STATUSES:
            raise ValueError(
                f"Invalid licence conflict status: {conflict['status']}"
            )
    return conflicts


def validate_license_dependency_coverage(
    registry_path: str | Path,
    lock_path: str | Path,
) -> dict[str, Any]:
    registry = validate_license_registry(registry_path)
    missing = audit_license_dependency_coverage(registry_path, lock_path)
    if missing:
        raise ValueError(
            "Locked dependencies missing from licence registry: "
            + ", ".join(missing)
        )
    return registry


def audit_license_dependency_coverage(
    registry_path: str | Path,
    lock_path: str | Path,
) -> list[str]:
    registry = validate_license_registry(registry_path)
    lock_file = Path(lock_path)
    if not lock_file.is_file():
        raise FileNotFoundError(f"Dependency lock not found: {lock_file}")
    assets = {asset["asset_id"]: asset for asset in registry["assets"]}
    missing: list[str] = []
    package_pattern = re.compile(r"^([A-Za-z0-9_.-]+)==[^=].*$")
    for line in lock_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = package_pattern.match(line)
        if not match:
            continue
        package_name = match.group(1).lower().replace("_", "-")
        asset_id = f"package-{package_name}"
        if asset_id not in assets:
            missing.append(package_name)
    return sorted(missing)
