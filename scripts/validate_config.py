from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from provenant_virchow.config.loader import load_yaml
from provenant_virchow.config.validation import (
    validate_dataset_config,
    validate_experiment_config,
    validate_model_config,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate Provenant Virchow YAML.")
    parser.add_argument("config", type=Path)
    parser.add_argument(
        "--kind",
        choices=("dataset", "model", "experiment"),
        required=True,
    )
    args = parser.parse_args()
    config = load_yaml(args.config)
    validators = {
        "dataset": validate_dataset_config,
        "model": validate_model_config,
        "experiment": validate_experiment_config,
    }
    validators[args.kind](config)
    print(f"Valid {args.kind} configuration: {args.config}")


if __name__ == "__main__":
    main()
