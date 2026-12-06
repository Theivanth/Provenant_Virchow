from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from provenant_virchow.licensing import (
    validate_license_conflicts,
    validate_license_dependency_coverage,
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
    args = parser.parse_args()
    registry = validate_license_dependency_coverage(args.registry, args.lock)
    conflict_registry = validate_license_conflicts(args.conflicts)
    unresolved = [
        conflict
        for conflict in conflict_registry["conflicts"]
        if conflict["status"]
        not in {"resolved", "approved_for_intended_use", "reviewed_no_issue_identified"}
    ]
    print(
        f"Valid licence registry: {len(registry['assets'])} asset(s), "
        f"{len(unresolved)} unresolved conflict(s)"
    )
    for conflict in unresolved:
        print(
            f"- {conflict['conflict_id']}: "
            f"{conflict['status']} ({conflict['asset_id']})"
        )


if __name__ == "__main__":
    main()
