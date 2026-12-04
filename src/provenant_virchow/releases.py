from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

from provenant_virchow.config.loader import load_yaml
from provenant_virchow.model_registry import validate_model_registry_record
from provenant_virchow.reproducibility.hashing import sha256_file


RELEASE_STATUSES = {
    "draft",
    "approval_pending",
    "approved",
    "production",
    "deprecated",
    "rejected",
}
SHA256_PATTERN = re.compile(r"[a-fA-F0-9]{64}")
GIT_COMMIT_PATTERN = re.compile(r"[a-fA-F0-9]{40}")
RELEASE_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def _verify_file_reference(
    reference: dict[str, Any],
    base_directory: Path,
    description: str,
) -> Path:
    if not {"path", "sha256"} <= reference.keys():
        raise ValueError(f"{description} reference requires path and sha256.")
    if not SHA256_PATTERN.fullmatch(str(reference["sha256"])):
        raise ValueError(f"{description} sha256 must be 64 hexadecimal characters.")
    artifact_path = Path(reference["path"])
    if artifact_path.is_absolute():
        raise ValueError(f"{description} path must be relative to its release directory.")
    artifact_path = (base_directory / artifact_path).resolve()
    try:
        artifact_path.relative_to(base_directory.resolve())
    except ValueError as error:
        raise ValueError(f"{description} path escapes its release directory.") from error
    if not artifact_path.is_file():
        raise FileNotFoundError(f"{description} file not found: {artifact_path}")
    if reference["sha256"].lower() != sha256_file(artifact_path):
        raise ValueError(f"{description} SHA-256 does not match the file.")
    return artifact_path


def _validate_release_manifest(
    manifest: dict[str, Any],
    base_directory: Path,
) -> dict[str, Any]:
    required = {
        "schema_version",
        "release_id",
        "model_id",
        "model_version",
        "status",
        "created_at",
        "artifacts",
        "provenance",
        "licensing",
        "evaluation",
        "technical_validation",
        "commercial_validation",
        "deployment",
    }
    missing = required - manifest.keys()
    if missing:
        raise ValueError(f"Release manifest missing fields: {sorted(missing)}")
    release_id = manifest["release_id"]
    if not isinstance(release_id, str) or not RELEASE_ID_PATTERN.fullmatch(release_id):
        raise ValueError("Release ID must be a safe, non-empty identifier.")
    if manifest["status"] not in RELEASE_STATUSES:
        raise ValueError(f"Invalid release status: {manifest['status']}")

    artifacts = manifest["artifacts"]
    for artifact_name in ("checkpoint", "package"):
        artifact = artifacts.get(artifact_name)
        if artifact is not None:
            _verify_file_reference(artifact, base_directory, artifact_name)

    provenance = manifest["provenance"]
    for field in ("experiments", "datasets", "splits", "pretrained_dependencies"):
        if not isinstance(provenance.get(field), list):
            raise ValueError(f"Release provenance {field} must be a list.")
    for experiment in provenance["experiments"]:
        if not {
            "experiment_id",
            "manifest",
            "configuration",
            "dataset_configuration",
        } <= experiment.keys():
            raise ValueError(
                "Experiment provenance requires manifest, configuration, and dataset configuration references."
            )
        experiment_manifest_path = _verify_file_reference(
            experiment["manifest"],
            base_directory,
            f"Experiment {experiment['experiment_id']} manifest",
        )
        try:
            experiment_manifest = json.loads(
                experiment_manifest_path.read_text(encoding="utf-8")
            )
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Experiment manifest is not valid JSON: {experiment_manifest_path}"
            ) from error
        if experiment_manifest.get("experiment_id") != experiment["experiment_id"]:
            raise ValueError(
                "Experiment ID does not match its referenced manifest."
            )
        configuration = experiment_manifest.get("configuration")
        if not isinstance(configuration, dict):
            raise ValueError("Experiment manifest is missing configuration provenance.")
        _verify_file_reference(
            experiment["configuration"],
            base_directory,
            f"Experiment {experiment['experiment_id']} configuration",
        )
        if experiment["configuration"]["sha256"] != configuration.get("sha256"):
            raise ValueError(
                "Experiment configuration checksum does not match its manifest."
            )
        dataset_configuration = experiment_manifest.get("dataset_config")
        if dataset_configuration is not None:
            if not isinstance(dataset_configuration, dict):
                raise ValueError("Experiment dataset configuration reference is invalid.")
            _verify_file_reference(
                experiment["dataset_configuration"],
                base_directory,
                f"Experiment {experiment['experiment_id']} dataset configuration",
            )
            if (
                experiment["dataset_configuration"]["sha256"]
                != dataset_configuration.get("sha256")
            ):
                raise ValueError(
                    "Dataset configuration checksum does not match its experiment manifest."
                )
    for dataset in provenance["datasets"]:
        if not {
            "dataset_id",
            "version",
            "revision",
            "licence_asset_id",
            "manifest",
        } <= dataset.keys():
            raise ValueError("Dataset provenance record is incomplete.")
        _verify_file_reference(
            dataset["manifest"],
            base_directory,
            f"Dataset {dataset['dataset_id']} manifest",
        )
        if dataset["revision"] is None and manifest["status"] in {
            "approved",
            "production",
        }:
            raise ValueError(
                f"Dataset revision is required for release: {dataset['dataset_id']}"
            )
    for split in provenance["splits"]:
        _verify_file_reference(split, base_directory, "Split manifest")
    for dependency in provenance["pretrained_dependencies"]:
        if not {"model_id", "revision", "licence_asset_id"} <= dependency.keys():
            raise ValueError("Pretrained dependency provenance is incomplete.")
    code_commit = provenance.get("code_commit")
    if code_commit is not None and not GIT_COMMIT_PATTERN.fullmatch(str(code_commit)):
        raise ValueError("Release code_commit must be a 40-character Git SHA.")
    dependency_lock = provenance.get("dependency_lock")
    if dependency_lock is not None:
        _verify_file_reference(dependency_lock, base_directory, "Dependency lock")
    model_registry_record = provenance.get("model_registry_record")
    if model_registry_record is not None:
        model_record_path = _verify_file_reference(
            model_registry_record,
            base_directory,
            "Model registry record",
        )
        model_record = validate_model_registry_record(model_record_path)
        if (
            model_record["model_id"] != manifest["model_id"]
            or model_record["model_version"] != manifest["model_version"]
            or model_record["release_identifier"] != manifest["release_id"]
        ):
            raise ValueError("Release does not match its referenced model registry record.")
    if not isinstance(provenance.get("environment"), dict):
        raise ValueError("Release environment provenance must be a mapping.")

    evaluation = manifest["evaluation"]
    if not isinstance(evaluation.get("metrics"), dict):
        raise ValueError("Release evaluation metrics must be a mapping.")
    if not isinstance(evaluation.get("reports"), list):
        raise ValueError("Release evaluation reports must be a list.")

    if manifest["status"] in {"approved", "production"}:
        validate_release_approval_gate(manifest)
    return manifest


def validate_release_manifest(path: str | Path) -> dict[str, Any]:
    manifest_path = Path(path)
    manifest = load_yaml(manifest_path)
    return _validate_release_manifest(manifest, manifest_path.parent)


def validate_release_approval_gate(manifest: dict[str, Any]) -> None:
    unresolved = manifest["licensing"].get("unresolved_issues", [])
    if unresolved:
        raise ValueError(
            "Commercial release blocked by unresolved licence issues: "
            + ", ".join(str(issue) for issue in unresolved)
        )
    if not manifest["licensing"].get("asset_ids"):
        raise ValueError("Release must identify all reviewed licensing assets.")

    for section in ("technical_validation", "commercial_validation"):
        validation = manifest[section]
        if validation.get("status") != "approved":
            raise ValueError(f"{section.replace('_', ' ').title()} approval is required.")
        _validate_approval_record(validation.get("approval"), section)

    deployment = manifest["deployment"]
    if not deployment.get("compatible"):
        raise ValueError("Deployment compatibility must be approved.")
    _validate_approval_record(deployment.get("approval"), "deployment approval")

    artifacts = manifest["artifacts"]
    if not artifacts.get("checkpoint"):
        raise ValueError("A checkpoint artifact is required for release.")
    provenance = manifest["provenance"]
    if not provenance.get("experiments"):
        raise ValueError("At least one experiment manifest is required.")
    if not provenance.get("datasets"):
        raise ValueError("Dataset revision provenance is required.")
    if any(dataset.get("revision") is None for dataset in provenance["datasets"]):
        raise ValueError("Every release dataset must have a pinned revision.")
    if not provenance.get("splits"):
        raise ValueError("Dataset split provenance is required.")
    if not provenance.get("code_commit"):
        raise ValueError("A source code commit SHA is required.")
    if not provenance.get("dependency_lock"):
        raise ValueError("A dependency lock reference is required.")
    if not provenance.get("model_registry_record"):
        raise ValueError("A versioned model registry record is required.")
    if not evaluation_metrics_exist(manifest):
        raise ValueError("Evaluation metrics are required for release.")
    if not manifest.get("evaluation", {}).get("reports"):
        raise ValueError("Evaluation reports are required for release.")


def _validate_approval_record(approval: Any, description: str) -> None:
    required = {"status", "reviewer", "date", "evidence"}
    if not isinstance(approval, dict) or not required <= approval.keys():
        raise ValueError(f"{description} must record status, reviewer, date, and evidence.")
    if approval["status"] != "approved":
        raise ValueError(f"{description} approval status must be approved.")
    if not approval["reviewer"] or not approval["date"] or not approval["evidence"]:
        raise ValueError(f"{description} approval requires reviewer, date, and evidence.")


def evaluation_metrics_exist(manifest: dict[str, Any]) -> bool:
    return bool(manifest.get("evaluation", {}).get("metrics"))


def validate_release_index(index_path: str | Path) -> list[dict[str, Any]]:
    index_file = Path(index_path)
    index = load_yaml(index_file)
    releases = index.get("releases")
    if not isinstance(releases, list):
        raise ValueError("Release index releases must be a list.")
    root = index_file.parent.resolve()
    seen: set[str] = set()
    manifests: list[dict[str, Any]] = []
    for entry in releases:
        if not {"release_id", "status", "manifest"} <= entry.keys():
            raise ValueError("Release index entry is incomplete.")
        if entry["release_id"] in seen:
            raise ValueError(f"Duplicate release ID: {entry['release_id']}")
        seen.add(entry["release_id"])
        manifest_path = (index_file.parent / entry["manifest"]).resolve()
        try:
            manifest_path.relative_to(root)
        except ValueError as error:
            raise ValueError("Release manifest path escapes releases directory.") from error
        manifest = validate_release_manifest(manifest_path)
        if (
            manifest["release_id"] != entry["release_id"]
            or manifest["status"] != entry["status"]
        ):
            raise ValueError(
                f"Release index does not match manifest: {entry['manifest']}"
            )
        manifests.append(manifest)
    return manifests


def register_release(
    releases_root: str | Path,
    manifest: dict[str, Any],
) -> Path:
    release_id = manifest.get("release_id")
    if not isinstance(release_id, str) or not RELEASE_ID_PATTERN.fullmatch(release_id):
        raise ValueError("Release ID must be a safe, non-empty identifier.")
    root = Path(releases_root)
    index_path = root / "index.yaml"
    index: dict[str, Any] = {"registry_version": "1", "releases": []}
    if index_path.exists():
        index = load_yaml(index_path)
    entries = index.get("releases")
    if not isinstance(entries, list):
        raise ValueError("Release index releases must be a list.")
    if any(entry.get("release_id") == release_id for entry in entries):
        raise FileExistsError(f"Release ID already registered and immutable: {release_id}")

    release_directory = root / "records" / release_id
    release_directory.mkdir(parents=True, exist_ok=True)
    manifest_path = release_directory / "release_manifest.yaml"
    if manifest_path.exists():
        raise FileExistsError(f"Release manifest already exists and is immutable: {manifest_path}")
    _validate_release_manifest(manifest, manifest_path.parent)
    manifest_path.write_text(
        yaml.safe_dump(manifest, sort_keys=False, allow_unicode=False),
        encoding="utf-8",
    )
    entries.append(
        {
            "release_id": release_id,
            "status": manifest["status"],
            "manifest": manifest_path.relative_to(root).as_posix(),
        }
    )
    temporary_index = index_path.with_suffix(".yaml.tmp")
    temporary_index.write_text(
        yaml.safe_dump(index, sort_keys=False, allow_unicode=False),
        encoding="utf-8",
    )
    temporary_index.replace(index_path)
    return manifest_path
