from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from provenant_virchow.reproducibility.hashing import sha256_file


def build_artifact_record(
    *,
    repository_id: str,
    repository_type: str,
    revision: str,
    artifact_path: str,
    experiment_id: str,
) -> dict[str, Any]:
    path = Path(artifact_path)
    if not path.is_file():
        raise FileNotFoundError(f"Artifact not found: {path}")
    if repository_type not in {"dataset", "model"}:
        raise ValueError("Hugging Face repository type must be 'dataset' or 'model'.")
    return {
        "repository_id": repository_id,
        "repository_type": repository_type,
        "revision": revision,
        "artifact_path": str(path),
        "upload_timestamp": datetime.now(timezone.utc).isoformat(),
        "experiment_id": experiment_id,
        "sha256": sha256_file(path),
    }


def upload_artifact(
    *,
    artifact_path: str | Path,
    repository_id: str,
    repository_type: str,
    experiment_id: str,
    token: str | None = None,
) -> dict[str, Any]:
    path = Path(artifact_path)
    if not path.is_file():
        raise FileNotFoundError(f"Artifact not found: {path}")
    try:
        from huggingface_hub import HfApi
    except ImportError as error:
        raise RuntimeError(
            "The huggingface_hub package is not installed. Install requirements.txt."
        ) from error

    api = HfApi(token=token)
    upload_result = api.upload_file(
        path_or_fileobj=str(path),
        path_in_repo=path.name,
        repo_id=repository_id,
        repo_type=repository_type,
    )
    if not upload_result:
        raise RuntimeError("Hugging Face returned no upload result.")

    revision = getattr(upload_result, "oid", None)
    if not revision:
        repo_info = api.repo_info(repo_id=repository_id, repo_type=repository_type)
        revision = getattr(repo_info, "sha", None)
    if not revision:
        raise RuntimeError("Hugging Face upload returned no verifiable revision.")

    record = build_artifact_record(
        repository_id=repository_id,
        repository_type=repository_type,
        revision=str(revision),
        artifact_path=str(path),
        experiment_id=experiment_id,
    )
    record["verified"] = True
    return record

