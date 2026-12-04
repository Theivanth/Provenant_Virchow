from __future__ import annotations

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
