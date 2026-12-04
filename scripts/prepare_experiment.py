from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from provenant_virchow.orchestration.experiment import prepare_experiment


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare a local experiment.")
    parser.add_argument("config", type=Path)
    parser.add_argument("--experiments-root", type=Path, default=PROJECT_ROOT / "experiments")
    parser.add_argument("--sequence", type=int, default=1)
    args = parser.parse_args()
    _, output_directory, preparation = prepare_experiment(
        args.config,
        args.experiments_root,
        args.sequence,
    )
    print(json.dumps(preparation, indent=2))
    print(f"Prepared: {output_directory}")


if __name__ == "__main__":
    main()

