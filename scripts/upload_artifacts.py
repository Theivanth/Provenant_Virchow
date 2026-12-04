from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from provenant_virchow.orchestration.artifacts import upload_artifact


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload an artifact to Hugging Face.")
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--repository-id", required=True)
    parser.add_argument("--repository-type", choices=("dataset", "model"), required=True)
    parser.add_argument("--experiment-id", required=True)
    args = parser.parse_args()
    record = upload_artifact(
        artifact_path=args.artifact,
        repository_id=args.repository_id,
        repository_type=args.repository_type,
        experiment_id=args.experiment_id,
        token=os.environ.get("HF_TOKEN"),
    )
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
