from __future__ import annotations

import hashlib
import json
import shutil
import stat
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from statistics import mean, pstdev
from importlib.metadata import PackageNotFoundError, version
from typing import Any


DATASET_URL = "https://ndownloader.figshare.com/files/55458752"
DATASET_DOI = "10.6084/m9.figshare.27073186.v8"
DATASET_MD5 = "9050f6f2041cfbc2f7357b7861fdeeee"
CLASSES = ["WBC", "RBC", "Platelets"]
SEEDS = [42, 123, 2026, 7, 21]
BOX_BOUNDARY_TOLERANCE = 1e-6
WORKING_DIRECTORY = Path("/kaggle/working")
OUTPUT_DIRECTORY = WORKING_DIRECTORY / "virchow_txl_pbc_five_seed"
DATA_DIRECTORY = WORKING_DIRECTORY / "virchow_txl_pbc_five_seed_data"
SOURCE_REVISION: dict[str, Any] = {}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def md5_file(path: Path) -> str:
    digest = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_ultralytics() -> None:
    try:
        installed_version = version("ultralytics")
    except PackageNotFoundError:
        installed_version = None
    if installed_version != "8.4.198":
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--quiet",
                "--upgrade",
                "ultralytics==8.4.198",
            ],
            check=True,
        )


def download_dataset(destination: Path) -> tuple[Path, str]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = destination.with_suffix(".part")
    request = urllib.request.Request(
        DATASET_URL,
        headers={"User-Agent": "Provenant-Virchow-Kaggle/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            with temporary_path.open("wb") as output:
                shutil.copyfileobj(response, output)
        actual_md5 = md5_file(temporary_path)
        if actual_md5 != DATASET_MD5:
            raise ValueError(
                f"TXL-PBC checksum mismatch: expected {DATASET_MD5}, got {actual_md5}"
            )
        archive_sha256 = sha256_file(temporary_path)
        temporary_path.replace(destination)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()
    return destination, archive_sha256


def extract_dataset(archive_path: Path, destination: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    root = destination.resolve()
    with zipfile.ZipFile(archive_path) as archive:
        for member in archive.infolist():
            member_path = PurePosixPath(member.filename)
            if member_path.is_absolute() or "\\" in member.filename:
                raise ValueError(f"Unsafe dataset archive path: {member.filename}")
            if any(part in {"", ".", ".."} for part in member_path.parts):
                raise ValueError(f"Unsafe dataset archive path: {member.filename}")
            target = root.joinpath(*member_path.parts).resolve()
            if target != root and root not in target.parents:
                raise ValueError(f"Dataset archive member escapes destination: {member.filename}")
            if stat.S_ISLNK(member.external_attr >> 16):
                raise ValueError(f"Dataset archive contains a symbolic link: {member.filename}")
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(member) as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
    return destination / "TXL-PBC"


def validate_dataset(dataset_root: Path, archive_sha256: str) -> dict[str, Any]:
    import yaml

    source_config = yaml.safe_load(
        (dataset_root / "data.yaml").read_text(encoding="utf-8")
    )
    if source_config.get("names") != CLASSES:
        raise ValueError(f"Unexpected TXL-PBC classes: {source_config.get('names')}")

    split_manifest: dict[str, Any] = {
        "dataset_doi": DATASET_DOI,
        "archive_sha256": archive_sha256,
        "splits": {},
    }
    for split in ("train", "val", "test"):
        image_directory = dataset_root / "images" / split
        label_directory = dataset_root / "labels" / split
        images = sorted(
            path
            for path in image_directory.iterdir()
            if path.is_file() and path.suffix.lower() in {".png", ".jpg", ".jpeg"}
        )
        if not images:
            raise ValueError(f"No images found for the {split} split")

        labels: list[Path] = []
        duplicate_label_count = 0
        duplicate_label_images: list[dict[str, Any]] = []
        for image_path in images:
            label_path = label_directory / f"{image_path.stem}.txt"
            if not label_path.is_file():
                raise FileNotFoundError(f"Missing labels for {image_path.name}")
            labels.append(label_path)
            seen_annotations: set[tuple[int, float, float, float, float]] = set()
            image_duplicate_count = 0
            for line_number, line in enumerate(
                label_path.read_text(encoding="utf-8").splitlines(),
                1,
            ):
                fields = line.split()
                if len(fields) != 5:
                    raise ValueError(
                        f"Invalid YOLO annotation in {label_path}:{line_number}"
                    )
                try:
                    class_id = int(fields[0])
                    box = [float(value) for value in fields[1:]]
                except ValueError as error:
                    raise ValueError(
                        f"Invalid YOLO annotation in {label_path}:{line_number}"
                    ) from error
                if class_id not in range(len(CLASSES)):
                    raise ValueError(f"Unknown class id in {label_path}:{line_number}")
                x_center, y_center, width, height = box
                annotation = (class_id, x_center, y_center, width, height)
                if annotation in seen_annotations:
                    image_duplicate_count += 1
                else:
                    seen_annotations.add(annotation)
                if not all(0 <= value <= 1 for value in box) or width <= 0 or height <= 0:
                    raise ValueError(f"Invalid normalized box in {label_path}:{line_number}")
                if (
                    x_center - width / 2 < -BOX_BOUNDARY_TOLERANCE
                    or y_center - height / 2 < -BOX_BOUNDARY_TOLERANCE
                    or x_center + width / 2 > 1 + BOX_BOUNDARY_TOLERANCE
                    or y_center + height / 2 > 1 + BOX_BOUNDARY_TOLERANCE
                ):
                    raise ValueError(f"Box outside image in {label_path}:{line_number}")
            if image_duplicate_count:
                duplicate_label_count += image_duplicate_count
                duplicate_label_images.append(
                    {
                        "image": image_path.name,
                        "duplicate_labels": image_duplicate_count,
                    }
                )

        relative_images = [
            path.relative_to(dataset_root).as_posix() for path in images
        ]
        relative_labels = [
            path.relative_to(dataset_root).as_posix() for path in labels
        ]
        split_material = json.dumps(
            {"images": relative_images, "labels": relative_labels},
            separators=(",", ":"),
        ).encode("utf-8")
        split_manifest["splits"][split] = {
            "image_count": len(images),
            "label_count": len(labels),
            "duplicate_label_count": duplicate_label_count,
            "duplicate_label_images": duplicate_label_images,
            "images": relative_images,
            "labels": relative_labels,
            "listing_sha256": hashlib.sha256(split_material).hexdigest(),
        }

    return split_manifest


def build_dataset_config(dataset_root: Path) -> Path:
    import yaml

    config_path = dataset_root / "kaggle_data.yaml"
    config_path.write_text(
        yaml.safe_dump(
            {
                "path": str(dataset_root.resolve()),
                "train": "images/train",
                "val": "images/val",
                "test": "images/test",
                "names": CLASSES,
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    return config_path


def run_seed(
    seed: int,
    sequence: int,
    dataset_root: Path,
    dataset_config_path: Path,
    archive_sha256: str,
    split_manifest_path: Path,
    runner_sha256: str,
    source_revision: dict[str, Any],
) -> dict[str, Any]:
    import torch
    import ultralytics
    import yaml
    from ultralytics import YOLO

    if not torch.cuda.is_available():
        raise RuntimeError("Kaggle GPU is unavailable; refusing to run on CPU.")

    experiment_id = f"TXL_PBC_YOLOV8N_SEED{seed}_{sequence:03d}"
    run_directory = OUTPUT_DIRECTORY / "results" / experiment_id
    run_directory.mkdir(parents=True, exist_ok=False)

    config = {
        "experiment_id": experiment_id,
        "experiment_name": "txl-pbc-yolov8n-five-seed-baseline",
        "dataset": "txl-pbc",
        "dataset_doi": DATASET_DOI,
        "dataset_archive_sha256": archive_sha256,
        "model": "yolov8n",
        "seed": seed,
        "training": {
            "epochs": 100,
            "imgsz": 320,
            "batch": 16,
            "workers": 2,
            "optimizer": "AdamW",
            "pretrained": False,
            "deterministic": True,
            "device": 0,
        },
        "evaluation": {"split": "test", "imgsz": 320, "batch": 16, "device": 0},
    }
    config_path = run_directory / "config.yaml"
    config_path.write_text(
        yaml.safe_dump(config, sort_keys=False),
        encoding="utf-8",
    )
    shutil.copy2(split_manifest_path, run_directory / "split_manifest.json")
    (run_directory / "dataset_manifest.json").write_text(
        json.dumps(
            {
                "dataset": "TXL-PBC",
                "doi": DATASET_DOI,
                "archive_sha256": archive_sha256,
                "class_names": CLASSES,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    model = YOLO("yolov8n.yaml")
    model.train(
        data=str(dataset_config_path),
        epochs=100,
        imgsz=320,
        batch=16,
        workers=2,
        device=0,
        optimizer="AdamW",
        pretrained=False,
        seed=seed,
        deterministic=True,
        project=str(run_directory),
        name="training",
        exist_ok=True,
        plots=True,
    )

    checkpoint = Path(model.trainer.best)
    if not checkpoint.is_file():
        raise FileNotFoundError(f"Training checkpoint was not created: {checkpoint}")

    result = YOLO(str(checkpoint)).val(
        data=str(dataset_config_path),
        split="test",
        imgsz=320,
        batch=16,
        workers=2,
        device=0,
        project=str(run_directory),
        name="test-evaluation",
        exist_ok=True,
        plots=True,
    )
    metrics = {
        "precision": float(result.box.mp),
        "recall": float(result.box.mr),
        "map50": float(result.box.map50),
        "map50_95": float(result.box.map),
    }
    metrics_path = run_directory / "test_metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    split_path = run_directory / "split_manifest.json"
    checkpoint_relative = checkpoint.relative_to(run_directory).as_posix()
    manifest = {
        "experiment_id": experiment_id,
        "configuration": {
            "path": "config.yaml",
            "sha256": sha256_file(config_path),
        },
        "dataset_revision": f"{DATASET_DOI}; archive_sha256={archive_sha256}",
        "split_manifest": {
            "path": "split_manifest.json",
            "sha256": sha256_file(split_path),
        },
        "model_checkpoint": {
            "model_id": "yolov8n",
            "checkpoint": checkpoint_relative,
            "sha256": sha256_file(checkpoint),
        },
        "code_revision": {
            "commit": source_revision["commit"],
            "working_tree_dirty": source_revision["working_tree_dirty"],
            "runner_sha256": runner_sha256,
            "submitted_runner_sha256": source_revision.get(
                "submitted_runner_sha256",
                runner_sha256,
            ),
        },
        "environment": {
            "python": sys.version,
            "torch": torch.__version__,
            "cuda": torch.version.cuda,
            "gpu": torch.cuda.get_device_name(0),
            "ultralytics": ultralytics.__version__,
        },
        "outputs": {
            "metrics": "test_metrics.json",
            "checkpoint": checkpoint_relative,
            "dataset_manifest": "dataset_manifest.json",
        },
    }
    (run_directory / "reproducibility_manifest.json").write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8",
    )
    (run_directory / "run.log").write_text(
        f"experiment_id={experiment_id}\n"
        f"seed={seed}\n"
        f"gpu={torch.cuda.get_device_name(0)}\n"
        "status=completed\n",
        encoding="utf-8",
    )
    return {"experiment_id": experiment_id, "seed": seed, **metrics}


def main() -> None:
    ensure_ultralytics()
    OUTPUT_DIRECTORY.mkdir(parents=True, exist_ok=False)
    source_revision = SOURCE_REVISION
    if not source_revision:
        source_revision_path = Path(__file__).with_name("source_revision.json")
        source_revision = json.loads(source_revision_path.read_text(encoding="utf-8"))
    runner_path = Path(__file__).resolve()
    runner_sha256 = sha256_file(runner_path)
    shutil.copy2(runner_path, OUTPUT_DIRECTORY / "runtime_runner.py")
    (OUTPUT_DIRECTORY / "source_revision.json").write_text(
        json.dumps(source_revision, indent=2),
        encoding="utf-8",
    )

    try:
        archive_path, archive_sha256 = download_dataset(
            DATA_DIRECTORY / "raw" / "TXL-PBC.zip"
        )
        dataset_root = extract_dataset(
            archive_path,
            DATA_DIRECTORY / "processed",
        )
        split_manifest = validate_dataset(dataset_root, archive_sha256)
        split_manifest_path = OUTPUT_DIRECTORY / "split_manifest.json"
        split_manifest_path.write_text(
            json.dumps(split_manifest, indent=2),
            encoding="utf-8",
        )
        dataset_config_path = build_dataset_config(dataset_root)

        sequence_by_seed = {42: 4, 123: 1, 2026: 1, 7: 1, 21: 1}
        results = []
        for seed in SEEDS:
            results.append(
                run_seed(
                    seed=seed,
                    sequence=sequence_by_seed[seed],
                    dataset_root=dataset_root,
                    dataset_config_path=dataset_config_path,
                    archive_sha256=archive_sha256,
                    split_manifest_path=split_manifest_path,
                    runner_sha256=runner_sha256,
                    source_revision=source_revision,
                )
            )
            (OUTPUT_DIRECTORY / "partial_results.json").write_text(
                json.dumps(results, indent=2),
                encoding="utf-8",
            )

        summary = {
            "dataset": "TXL-PBC",
            "dataset_doi": DATASET_DOI,
            "dataset_archive_sha256": archive_sha256,
            "model": "yolov8n",
            "seed_results": results,
            "source_revision": {
                "commit": source_revision["commit"],
                "working_tree_dirty": source_revision["working_tree_dirty"],
                "runner_sha256": runner_sha256,
                "submitted_runner_sha256": source_revision.get(
                    "submitted_runner_sha256",
                    runner_sha256,
                ),
            },
            "annotation_audit": {
                split: {
                    "duplicate_label_count": split_data["duplicate_label_count"],
                    "affected_image_count": len(
                        split_data["duplicate_label_images"]
                    ),
                }
                for split, split_data in split_manifest["splits"].items()
            },
            "metric_summary": {
                metric: {
                    "mean": mean(float(result[metric]) for result in results),
                    "population_stddev": pstdev(
                        float(result[metric]) for result in results
                    ),
                }
                for metric in ("precision", "recall", "map50", "map50_95")
            },
            "architecture_conclusion": (
                "Five seeds evaluate repeatability for this YOLOv8n TXL-PBC baseline; "
                "they do not compare architectures or select the final Virchow model."
            ),
        }
        (OUTPUT_DIRECTORY / "five_seed_summary.json").write_text(
            json.dumps(summary, indent=2),
            encoding="utf-8",
        )

        archive_output = WORKING_DIRECTORY / "virchow_txl_pbc_five_seed_results.zip"
        with zipfile.ZipFile(archive_output, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in OUTPUT_DIRECTORY.rglob("*"):
                if path.is_file():
                    archive.write(
                        path,
                        path.relative_to(OUTPUT_DIRECTORY.parent).as_posix(),
                    )
        print(json.dumps(summary, indent=2))
        print(f"RESULT_ARCHIVE={archive_output}")
    finally:
        if DATA_DIRECTORY.exists():
            shutil.rmtree(DATA_DIRECTORY)


if __name__ == "__main__":
    main()
