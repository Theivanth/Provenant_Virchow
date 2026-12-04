from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from provenant_virchow.releases import validate_release_index


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate every versioned Virchow release."
    )
    parser.add_argument(
        "--index",
        type=Path,
        default=PROJECT_ROOT / "releases" / "index.yaml",
    )
    args = parser.parse_args()
    manifests = validate_release_index(args.index)
    print(f"Valid release registry: {len(manifests)} release(s)")


if __name__ == "__main__":
    main()
