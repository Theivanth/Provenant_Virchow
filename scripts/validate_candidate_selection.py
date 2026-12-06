from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from provenant_virchow.evaluation.selection import validate_candidate_record


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate a Virchow candidate and five-seed evidence."
    )
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    candidate = validate_candidate_record(args.candidate)
    print(
        f"Valid candidate: {candidate['candidate_id']} "
        f"with {len(candidate['_validated_evidence']['experiments'])} experiments"
    )


if __name__ == "__main__":
    main()
