from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from provenant_virchow.orchestration.kaggle_runner import run_kaggle_experiment


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a prepared Provenant Virchow experiment.")
    parser.add_argument("config", type=Path)
    parser.add_argument("--experiments-root", type=Path, default=PROJECT_ROOT / "experiments")
    parser.add_argument("--repository-root", type=Path, default=PROJECT_ROOT.parent)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--sequence", type=int, default=1)
    args = parser.parse_args()
    experiment_id, output_directory = run_kaggle_experiment(
        args.config,
        args.experiments_root,
        repository_root=args.repository_root,
        dry_run=args.dry_run,
        sequence=args.sequence,
    )
    print(f"{experiment_id}\n{output_directory}")


if __name__ == "__main__":
    main()
