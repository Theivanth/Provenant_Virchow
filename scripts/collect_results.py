from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from provenant_virchow.orchestration.results import collect_result_archive


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect and validate Kaggle results.")
    parser.add_argument("archive", type=Path)
    parser.add_argument("experiment_id")
    parser.add_argument("--destination", type=Path, default=PROJECT_ROOT / "experiments")
    args = parser.parse_args()
    destination = collect_result_archive(args.archive, args.experiment_id, args.destination)
    print(f"Validated: {destination}")


if __name__ == "__main__":
    main()

