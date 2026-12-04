from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from provenant_virchow.reproducibility.hashing import sha256_file


def build_file_inventory(directory: str | Path) -> list[dict[str, Any]]:
    root = Path(directory)
    if not root.is_dir():
        raise NotADirectoryError(f"Inventory directory not found: {root}")
    inventory: list[dict[str, Any]] = []
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        inventory.append(
            {
                "path": path.relative_to(root).as_posix(),
                "size_bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
        )
    return inventory


def write_dataset_manifest(
    path: str | Path,
    dataset_config: dict[str, Any],
    source_directory: str | Path,
) -> dict[str, Any]:
    manifest = {
        "dataset": dataset_config,
        "download_date": datetime.now(timezone.utc).isoformat(),
        "file_inventory": build_file_inventory(source_directory),
        "preprocessing_history": [],
    }
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest

