from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from provenant_virchow.model_registry import validate_model_registry_index


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate every version in the Virchow model registry."
    )
    parser.add_argument(
        "--index",
        type=Path,
        default=PROJECT_ROOT / "model_registry" / "index.yaml",
    )
    args = parser.parse_args()
    records = validate_model_registry_index(args.index)
    print(f"Valid model registry: {len(records)} version(s)")


if __name__ == "__main__":
    main()
