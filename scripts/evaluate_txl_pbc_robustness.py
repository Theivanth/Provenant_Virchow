from __future__ import annotations

import argparse
import hashlib
import io
import json
import platform
import statistics
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

import torch
import ultralytics
import yaml
from PIL import Image, ImageEnhance, ImageFilter
from ultralytics import YOLO


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_URL = "https://ndownloader.figshare.com/files/55458752"
DATASET_MD5 = "9050f6f2041cfbc2f7357b7861fdeeee"
DATASET_SHA256 = "383acce32933dfc0d27a9b38ba8ea1916d9d7de4c83d04541d8b5b47b1685040"
RESULTS_ARCHIVE = (
    PROJECT_ROOT
    / "artifacts"
    / "kaggle"
    / "virchow-txl-pbc-five-seed-success"
    / "virchow_txl_pbc_five_seed_results.zip"
)
BASELINE_REPORT = PROJECT_ROOT / "reports" / "txl-pbc-yolov8n-five-seed.json"
DEFAULT_OUTPUT = PROJECT_ROOT / "reports" / "txl-pbc-yolov8n-robustness.json"
IMAGE_SIZE = 320
BATCH_SIZE = 16
EXPECTED_TEST_IMAGES = 126
TRANSFORMATIONS = {
    "clean": "Unmodified source test images.",
    "brightness_0.8": "PIL brightness enhancement factor 0.8.",
    "brightness_1.2": "PIL brightness enhancement factor 1.2.",
    "gaussian_blur_r1": "Gaussian blur with radius 1.0 pixels.",
    "jpeg_quality_50": "JPEG encoding at quality 50, subsampling 2.",
}


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def download_dataset() -> bytes:
    request = urllib.request.Request(
        DATASET_URL,
        headers={"User-Agent": "Provenant-Virchow-robustness-evaluation/1.0"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        content = response.read()
    md5 = hashlib.md5(content, usedforsecurity=False).hexdigest()
    if md5 != DATASET_MD5:
        raise ValueError(f"Dataset MD5 mismatch: expected {DATASET_MD5}, got {md5}")
    sha256 = sha256_bytes(content)
    if sha256 != DATASET_SHA256:
        raise ValueError(
            f"Dataset SHA-256 mismatch: expected {DATASET_SHA256}, got {sha256}"
        )
    return content


def read_test_assets(
    dataset_archive: bytes,
) -> tuple[list[str], dict[str, tuple[str, bytes]], dict[str, bytes]]:
    with zipfile.ZipFile(io.BytesIO(dataset_archive)) as archive:
        yaml_paths = [
            name for name in archive.namelist() if PurePosixPath(name).name == "data.yaml"
        ]
        if len(yaml_paths) != 1:
            raise ValueError(f"Expected one data.yaml in dataset archive, got {yaml_paths}")
        dataset_root = str(PurePosixPath(yaml_paths[0]).parent)
        config = yaml.safe_load(archive.read(yaml_paths[0]))
        classes = config.get("names")
        if not isinstance(classes, list) or not classes:
            raise ValueError("Dataset data.yaml must define class names as a list.")

        image_prefix = f"{dataset_root}/images/test/"
        label_prefix = f"{dataset_root}/labels/test/"
        images: dict[str, tuple[str, bytes]] = {}
        labels: dict[str, bytes] = {}
        for name in archive.namelist():
            if name.startswith(image_prefix) and PurePosixPath(name).suffix.lower() in {
                ".png",
                ".jpg",
                ".jpeg",
            }:
                stem = PurePosixPath(name).stem
                images[stem] = (name, archive.read(name))
            elif name.startswith(label_prefix) and name.lower().endswith(".txt"):
                stem = PurePosixPath(name).stem
                labels[stem] = archive.read(name)

    if len(images) != EXPECTED_TEST_IMAGES:
        raise ValueError(
            f"Expected {EXPECTED_TEST_IMAGES} test images, found {len(images)}"
        )
    if images.keys() != labels.keys():
        missing_labels = sorted(images.keys() - labels.keys())
        missing_images = sorted(labels.keys() - images.keys())
        raise ValueError(
            f"Test image/label mismatch; missing labels={missing_labels}, "
            f"missing images={missing_images}"
        )
    return classes, images, labels


def encode_transformed_image(
    image_name: str,
    image_bytes: bytes,
    condition: str,
) -> tuple[str, bytes]:
    if condition == "clean":
        return image_name, image_bytes

    with Image.open(io.BytesIO(image_bytes)) as source:
        image = source.convert("RGB")
    if condition == "brightness_0.8":
        image = ImageEnhance.Brightness(image).enhance(0.8)
    elif condition == "brightness_1.2":
        image = ImageEnhance.Brightness(image).enhance(1.2)
    elif condition == "gaussian_blur_r1":
        image = image.filter(ImageFilter.GaussianBlur(radius=1.0))
    elif condition == "jpeg_quality_50":
        output = io.BytesIO()
        image.save(output, format="JPEG", quality=50, subsampling=2)
        return f"{PurePosixPath(image_name).stem}.jpg", output.getvalue()
    else:
        raise ValueError(f"Unsupported test condition: {condition}")

    output = io.BytesIO()
    image.save(output, format="PNG")
    return f"{PurePosixPath(image_name).stem}.png", output.getvalue()


def build_test_datasets(
    work_directory: Path,
    classes: list[str],
    images: dict[str, tuple[str, bytes]],
    labels: dict[str, bytes],
) -> dict[str, Path]:
    data_files: dict[str, Path] = {}
    for condition in TRANSFORMATIONS:
        root = work_directory / "datasets" / condition
        image_directory = root / "images" / "test"
        label_directory = root / "labels" / "test"
        image_directory.mkdir(parents=True)
        label_directory.mkdir(parents=True)

        for stem, (original_name, original_bytes) in images.items():
            output_name, output_bytes = encode_transformed_image(
                PurePosixPath(original_name).name,
                original_bytes,
                condition,
            )
            (image_directory / output_name).write_bytes(output_bytes)
            (label_directory / f"{stem}.txt").write_bytes(labels[stem])

        config_path = root / "data.yaml"
        config_path.write_text(
            yaml.safe_dump(
                {
                    "path": str(root.resolve()),
                    "train": "images/test",
                    "val": "images/test",
                    "test": "images/test",
                    "names": classes,
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        data_files[condition] = config_path
    return data_files


def load_checkpoints(
    results_archive: Path,
    destination: Path,
) -> tuple[dict[int, Path], dict[int, str]]:
    checkpoints: dict[int, Path] = {}
    hashes: dict[int, str] = {}
    with zipfile.ZipFile(results_archive) as archive:
        manifests = [
            name
            for name in archive.namelist()
            if name.endswith("/reproducibility_manifest.json")
        ]
        for manifest_path in manifests:
            manifest = json.loads(archive.read(manifest_path))
            experiment_id = manifest["experiment_id"]
            config_path = (
                f"virchow_txl_pbc_five_seed/results/{experiment_id}/config.yaml"
            )
            config = yaml.safe_load(archive.read(config_path))
            seed = int(config["seed"])
            checkpoint_name = manifest["model_checkpoint"]["checkpoint"]
            checkpoint_path = (
                f"virchow_txl_pbc_five_seed/results/{experiment_id}/{checkpoint_name}"
            )
            checkpoint_bytes = archive.read(checkpoint_path)
            checkpoint_hash = sha256_bytes(checkpoint_bytes)
            expected_hash = manifest["model_checkpoint"]["sha256"]
            if checkpoint_hash != expected_hash:
                raise ValueError(
                    f"Checkpoint hash mismatch for seed {seed}: "
                    f"expected {expected_hash}, got {checkpoint_hash}"
                )
            if seed in checkpoints:
                raise ValueError(f"Duplicate checkpoint for seed {seed}")
            output_path = destination / f"seed-{seed}-best.pt"
            output_path.write_bytes(checkpoint_bytes)
            checkpoints[seed] = output_path
            hashes[seed] = checkpoint_hash

    expected_seeds = {7, 21, 42, 123, 2026}
    if set(checkpoints) != expected_seeds:
        raise ValueError(
            f"Unexpected checkpoint seeds: expected {sorted(expected_seeds)}, "
            f"got {sorted(checkpoints)}"
        )
    return checkpoints, hashes


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    metrics = ("precision", "recall", "map50", "map50_95")
    conditions = sorted({result["condition"] for result in results})
    clean_means = {
        metric: statistics.mean(
            result[metric] for result in results if result["condition"] == "clean"
        )
        for metric in metrics
    }
    summary = {}
    for condition in conditions:
        condition_results = [
            result for result in results if result["condition"] == condition
        ]
        summary[condition] = {
            "mean": {
                metric: statistics.mean(result[metric] for result in condition_results)
                for metric in metrics
            },
            "population_stddev": {
                metric: statistics.pstdev(
                    result[metric] for result in condition_results
                )
                for metric in metrics
            },
            "mean_delta_from_clean": {
                metric: statistics.mean(
                    result[metric] for result in condition_results
                )
                - clean_means[metric]
                for metric in metrics
            },
        }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Run exploratory synthetic-corruption evaluation for the five-seed "
            "TXL-PBC YOLOv8n baseline."
        )
    )
    parser.add_argument("--results-archive", type=Path, default=RESULTS_ARCHIVE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if not args.results_archive.is_file():
        raise FileNotFoundError(f"Results archive not found: {args.results_archive}")
    if args.output.exists():
        raise FileExistsError(f"Refusing to overwrite existing report: {args.output}")

    dataset_bytes = download_dataset()
    archive_sha256 = sha256_bytes(dataset_bytes)
    classes, images, labels = read_test_assets(dataset_bytes)
    baseline_summary = json.loads(BASELINE_REPORT.read_text(encoding="utf-8"))
    baseline_metrics = {
        int(item["seed"]): item
        for item in baseline_summary["seed_results"]
    }

    with tempfile.TemporaryDirectory(prefix="virchow-txl-pbc-robustness-") as tmp:
        work_directory = Path(tmp)
        checkpoints, checkpoint_hashes = load_checkpoints(
            args.results_archive,
            work_directory,
        )
        data_files = build_test_datasets(
            work_directory,
            classes,
            images,
            labels,
        )
        results: list[dict[str, Any]] = []
        for seed in sorted(checkpoints):
            model = YOLO(str(checkpoints[seed]))
            for condition, data_path in data_files.items():
                print(
                    f"Evaluating seed={seed}, condition={condition}",
                    flush=True,
                )
                metrics = model.val(
                    data=str(data_path),
                    split="test",
                    imgsz=IMAGE_SIZE,
                    batch=BATCH_SIZE,
                    workers=0,
                    device="cpu",
                    plots=False,
                    verbose=False,
                    project=str(work_directory / "evaluation"),
                    name=f"seed-{seed}-{condition}",
                    exist_ok=True,
                )
                row = {
                    "seed": seed,
                    "condition": condition,
                    "precision": float(metrics.box.mp),
                    "recall": float(metrics.box.mr),
                    "map50": float(metrics.box.map50),
                    "map50_95": float(metrics.box.map),
                    "checkpoint_sha256": checkpoint_hashes[seed],
                }
                if condition == "clean":
                    reference = baseline_metrics[seed]
                    row["delta_from_original_test_metrics"] = {
                        metric: row[metric] - float(reference[metric])
                        for metric in ("precision", "recall", "map50", "map50_95")
                    }
                results.append(row)
            del model

    report = {
        "report_version": "1",
        "status": "exploratory",
        "dataset": {
            "name": "TXL-PBC",
            "doi": "10.6084/m9.figshare.27073186.v8",
            "archive_sha256": archive_sha256,
            "test_images": len(images),
            "class_names": classes,
        },
        "model": "YOLOv8n",
        "seeds": sorted(checkpoints),
        "inference_environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "torch": torch.__version__,
            "ultralytics": ultralytics.__version__,
            "device": "CPU",
            "image_size": IMAGE_SIZE,
            "batch_size": BATCH_SIZE,
        },
        "source_results_archive": str(args.results_archive),
        "source_results_archive_sha256": sha256_bytes(
            args.results_archive.read_bytes()
        ),
        "evaluation_script_sha256": sha256_bytes(Path(__file__).read_bytes()),
        "transformations": TRANSFORMATIONS,
        "results_by_seed": results,
        "summary_by_condition": summarize(results),
        "limitations": [
            "Synthetic corruptions on the same TXL-PBC test images do not establish external-domain generalization.",
            "No acceptance threshold for robustness degradation was supplied; results are descriptive, not pass/fail.",
            "Evaluation ran on CPU with a different PyTorch version from the original Kaggle training environment.",
            "Ultralytics removes exact duplicate labels from the test set before scoring.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"ROBUSTNESS_REPORT={args.output}")


if __name__ == "__main__":
    main()
