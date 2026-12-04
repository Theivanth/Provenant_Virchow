from __future__ import annotations

from pathlib import Path


DATASET_RUNNERS = {
    "txl-pbc": "kaggle/run_txl_pbc.py",
    "gram-stain": "kaggle/run_gram_stain.py",
    "camelyon17": "kaggle/run_camelyon17.py",
    "raabin-wbc": "kaggle/run_raabin_wbc.py",
}


def resolve_existing_runner(
    dataset_id: str,
    existing_project_root: str | Path,
) -> Path:
    relative = DATASET_RUNNERS.get(dataset_id)
    if relative is None:
        raise ValueError(f"No frozen dataset runner is registered for: {dataset_id}")
    runner = Path(existing_project_root) / "PathSaas" / relative
    if not runner.is_file():
        raise FileNotFoundError(f"Existing dataset runner not found: {runner}")
    return runner

