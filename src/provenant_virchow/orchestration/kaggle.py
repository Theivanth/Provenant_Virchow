from __future__ import annotations

import json
import os
import shutil
import zipfile
from pathlib import Path
from typing import Any

from dotenv import load_dotenv


def package_kaggle_experiment(
    experiment_directory: str | Path,
    package_directory: str | Path,
) -> Path:
    source = Path(experiment_directory)
    if not source.is_dir():
        raise NotADirectoryError(f"Experiment directory not found: {source}")
    config_path = source / "config.yaml"
    if not config_path.is_file():
        raise FileNotFoundError(f"Prepared experiment config not found: {config_path}")

    destination = Path(package_directory)
    destination.mkdir(parents=True, exist_ok=True)
    package = destination / f"{source.name}_kaggle.zip"
    if package.exists():
        package.unlink()
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in source.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(source).as_posix())
    return package


def submit_kernel(
    kernel_directory: str | Path,
    *,
    username: str,
    kernel_slug: str,
) -> Any:
    directory = Path(kernel_directory)
    if not directory.is_dir():
        raise NotADirectoryError(f"Kaggle kernel directory not found: {directory}")
    load_dotenv(
        dotenv_path=Path(__file__).resolve().parents[3] / ".env",
        override=False,
    )
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    legacy = os.environ.get("KAGGLE_USERNAME", "").strip() and os.environ.get("KAGGLE_KEY", "").strip()
    if not token and not legacy:
        raise RuntimeError(
            "Kaggle credentials are missing. Set KAGGLE_API_TOKEN or both "
            "KAGGLE_USERNAME and KAGGLE_KEY. No credentials were read from config files."
        )

    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
    except ImportError as error:
        raise RuntimeError(
            "The Kaggle package is not installed. Install requirements.txt and retry."
        ) from error

    api = KaggleApi()
    api.authenticate()
    metadata = {
        "id": f"{username}/{kernel_slug}",
        "title": kernel_slug,
        "code_file": "run.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": True,
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
    }
    (directory / "kernel-metadata.json").write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )
    return api.kernels_push(str(directory))

