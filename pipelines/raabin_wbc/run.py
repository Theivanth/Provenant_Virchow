from __future__ import annotations

from pathlib import Path

from provenant_virchow.orchestration.pipelines import resolve_existing_runner


def runner_path(repository_root: str | Path) -> Path:
    return resolve_existing_runner("raabin-wbc", repository_root)
