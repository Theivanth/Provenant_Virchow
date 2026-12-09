from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from provenant_virchow.licensing import (
    audit_license_dependency_coverage,
    validate_license_conflicts,
    validate_license_registry,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Audit the Virchow third-party licence registry."
    )
    parser.add_argument(
        "--registry",
        type=Path,
        default=PROJECT_ROOT / "licensing" / "registry.yaml",
    )
    parser.add_argument(
        "--conflicts",
        type=Path,
        default=PROJECT_ROOT / "licensing" / "conflicts.yaml",
    )
    parser.add_argument(
        "--lock",
        type=Path,
        default=PROJECT_ROOT / "requirements-lock.txt",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=PROJECT_ROOT / "licensing" / "manual_review.md",
        help="Path for the manual review report.",
    )
    args = parser.parse_args()
    registry = validate_license_registry(args.registry)
    missing_dependencies = audit_license_dependency_coverage(
        args.registry,
        args.lock,
    )
    conflict_registry = validate_license_conflicts(args.conflicts)
    unresolved = [
        conflict
        for conflict in conflict_registry["conflicts"]
        if conflict["status"]
        not in {"resolved", "approved_for_intended_use", "reviewed_no_issue_identified"}
    ]
    assets_by_id = {asset["asset_id"]: asset for asset in registry["assets"]}
    report_lines = [
        "# Manual licensing review",
        "",
        "This is an audit handoff, not a legal determination or an approval record.",
        "Licensing findings are tracked for manual follow-up and do not block model",
        "or release promotion in this repository.",
        "Record manual decisions in the licensing registry/conflicts files, then",
        "rerun this script to refresh this generated report.",
        "",
        f"Registry assets: {len(registry['assets'])}",
        f"Unresolved conflicts: {len(unresolved)}",
        f"Locked dependencies missing registry entries: {len(missing_dependencies)}",
        "",
    ]
    if missing_dependencies:
        report_lines.extend(
            ["## Unregistered locked dependencies", ""]
            + [f"- {package}" for package in missing_dependencies]
            + [""]
        )
    else:
        report_lines.extend(["All locked dependencies have registry entries.", ""])
    for conflict in unresolved:
        asset = assets_by_id.get(conflict["asset_id"])
        report_lines.extend(
            [
                f"## {conflict['conflict_id']}",
                "",
                f"- Asset: {conflict['asset_id']}"
                + (f" — {asset['asset_name']}" if asset else ""),
                f"- Version: {conflict['asset_version']}",
                f"- Status: {conflict['status']}",
                f"- Issue: {conflict['issue']}",
                f"- Manual follow-up: {conflict['decision_required']}",
                "- Evidence: "
                + (
                    ", ".join(conflict["evidence"])
                    if conflict["evidence"]
                    else "None recorded"
                ),
                "",
            ]
        )
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text("\n".join(report_lines), encoding="utf-8")
    print(
        f"Valid licence registry: {len(registry['assets'])} asset(s), "
        f"{len(unresolved)} unresolved conflict(s), "
        f"{len(missing_dependencies)} unregistered locked dependency(ies)"
    )
    print(f"Manual review report written: {args.report}")
    for conflict in unresolved:
        print(
            f"- {conflict['conflict_id']}: "
            f"{conflict['status']} ({conflict['asset_id']})"
        )


if __name__ == "__main__":
    main()
