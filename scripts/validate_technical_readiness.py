from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from provenant_virchow.approvals import validate_technical_review
from provenant_virchow.config.loader import load_yaml
from provenant_virchow.model_registry import validate_model_registry_record


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate technical readiness metadata for a Virchow model."
    )
    parser.add_argument("model_record", type=Path)
    parser.add_argument(
        "--review",
        type=Path,
        help="Optional YAML technical review report.",
    )
    args = parser.parse_args()
    record = validate_model_registry_record(args.model_record)
    if args.review:
        review = load_yaml(args.review)
        validate_technical_review(review)
        record_status = review["status"]
    else:
        record_status = record["approval"]["technical_validation"]["status"]
    print(
        f"Technical readiness metadata valid: "
        f"{record['model_id']} {record['model_version']} "
        f"(status={record_status})"
    )


if __name__ == "__main__":
    main()
