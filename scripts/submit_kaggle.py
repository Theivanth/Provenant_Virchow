from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from provenant_virchow.orchestration.kaggle import (
    package_kaggle_experiment,
    submit_kernel,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Package or submit a Kaggle experiment.")
    parser.add_argument("--experiment", type=Path, required=True)
    parser.add_argument("--package-root", type=Path, default=PROJECT_ROOT / "artifacts" / "kaggle")
    parser.add_argument("--kernel-directory", type=Path)
    parser.add_argument("--username")
    parser.add_argument("--kernel-slug")
    args = parser.parse_args()

    package = package_kaggle_experiment(args.experiment, args.package_root)
    print(f"Packaged: {package}")
    if args.kernel_directory:
        if not args.username or not args.kernel_slug:
            raise SystemExit("Provide --username and --kernel-slug to submit.")
        result = submit_kernel(
            args.kernel_directory,
            username=args.username,
            kernel_slug=args.kernel_slug,
        )
        print(json.dumps(result if isinstance(result, dict) else vars(result), indent=2, default=str))


if __name__ == "__main__":
    main()

