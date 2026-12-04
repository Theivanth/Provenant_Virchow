from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from provenant_virchow.config.loader import load_yaml
from provenant_virchow.reproducibility.hashing import sha256_file


RELEASE_STATUSES = {
    "draft",
    "approval_pending",
    "approved",
    "production",
    "deprecated",
    "rejected",
}


def validate_release_manifest(path: str | Path) -> dict[str, Any]:
    manifest = load_yaml(Path(path))
    required = {
        "schema_version",
        "release_id",
        "model_id",
        "model_version",
        "status",
        "created_at",
        "artifacts",
        "provenance",
        "licensing",
        "technical_validation",
        "commercial_validation",
        "deployment",
    }
    missing = required - manifest.keys()
    if missing:
        raise ValueError(f"Release manifest missing fields: {sorted(missing)}")
    release_id = manifest["release_id"]
    if not isinstance(release_id, str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9._-]*",
        release_id,
    ):
        raise ValueError("Release ID must be a safe, non-empty identifier.")
    if manifest["status"] not in RELEASE_STATUSES:
        raise ValueError(f"Invalid release status: {manifest['status']}")

    artifacts = manifest["artifacts"]
    checkpoint = artifacts.get("checkpoint")
    if checkpoint:
        checkpoint_path = Path(checkpoint)
        if not checkpoint_path.is_file():
            raise FileNotFoundError(f"Release checkpoint not found: {checkpoint}")
        expected = artifacts.get("checkpoint_sha256")
        if expected != sha256_file(checkpoint_path):
            raise ValueError("Release checkpoint SHA-256 does not match the artifact.")

    return manifest


def validate_release_approval_gate(manifest: dict[str, Any]) -> None:
    unresolved = manifest["licensing"].get("unresolved_issues", [])
    if unresolved:
        raise ValueError(
            "Commercial release blocked by unresolved licence issues: "
            + ", ".join(str(issue) for issue in unresolved)
        )
    if manifest["technical_validation"].get("status") != "approved":
        raise ValueError("Technical validation approval is required.")
    if manifest["commercial_validation"].get("status") != "approved":
        raise ValueError("Commercial validation approval is required.")
    if not manifest["deployment"].get("compatible"):
        raise ValueError("Deployment compatibility must be approved.")
