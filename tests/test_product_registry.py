import json
import tempfile
import unittest
from pathlib import Path

import yaml

from provenant_virchow.approvals import (
    COMMERCIAL_CHECKS,
    TECHNICAL_CHECKS,
    validate_commercial_review,
    validate_technical_review,
)
from provenant_virchow.config.loader import load_yaml
from provenant_virchow.deployment import (
    build_inference_response,
    validate_inference_request,
)
from provenant_virchow.evaluation.selection import (
    validate_candidate_record_data,
    validate_five_seed_evidence,
)
from provenant_virchow.licensing import (
    audit_license_dependency_coverage,
    validate_license_conflicts,
    validate_license_dependency_coverage,
    validate_license_registry,
)
from provenant_virchow.model_registry import (
    register_model_version,
    validate_model_registry_index,
    validate_model_registry_record,
    validate_production_promotion,
)
from provenant_virchow.releases import (
    register_release,
    validate_release_approval_gate,
    validate_release_index,
    validate_release_manifest,
)
from provenant_virchow.reproducibility.hashing import sha256_file


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ProductRegistryTests(unittest.TestCase):
    def test_licensing_registry_validates(self) -> None:
        registry = validate_license_registry(
            PROJECT_ROOT / "licensing" / "registry.yaml"
        )
        self.assertGreaterEqual(len(registry["assets"]), 1)

    def test_license_conflicts_validate(self) -> None:
        conflicts = validate_license_conflicts(
            PROJECT_ROOT / "licensing" / "conflicts.yaml"
        )
        self.assertGreaterEqual(len(conflicts["conflicts"]), 1)

    def test_locked_dependencies_are_registered(self) -> None:
        registry = validate_license_dependency_coverage(
            PROJECT_ROOT / "licensing" / "registry.yaml",
            PROJECT_ROOT / "requirements-lock.txt",
        )
        self.assertGreaterEqual(len(registry["assets"]), 1)

    def test_dependency_audit_reports_missing_entries_without_raising(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            registry_path = root / "registry.yaml"
            registry_path.write_text(
                "assets:\n"
                "  - asset_id: package-present\n"
                "    asset_name: present\n"
                "    asset_category: python-package\n"
                "    source_url: https://example.invalid\n"
                "    owner: example\n"
                "    version: '1'\n"
                "    licence_name: unknown\n"
                "    commercial_use: unknown\n"
                "    review_status: not_reviewed\n",
                encoding="utf-8",
            )
            lock_path = root / "requirements-lock.txt"
            lock_path.write_text("present==1\nmissing==2\n", encoding="utf-8")
            self.assertEqual(
                audit_license_dependency_coverage(registry_path, lock_path),
                ["missing"],
            )

    def test_registry_contains_frozen_datasets_and_models(self) -> None:
        registry = validate_license_registry(
            PROJECT_ROOT / "licensing" / "registry.yaml"
        )
        asset_ids = {asset["asset_id"] for asset in registry["assets"]}
        for asset_id in (
            "dataset-txl-pbc",
            "dataset-gram-stain",
            "dataset-camelyon17",
            "dataset-raabin-wbc",
        ):
            self.assertIn(asset_id, asset_ids)

    def test_model_template_validates(self) -> None:
        record = validate_model_registry_record(
            PROJECT_ROOT
            / "model_registry"
            / "models"
            / "virchow-template.yaml"
        )
        self.assertEqual(record["status"], "research")

    def test_registered_model_versions_are_immutable(self) -> None:
        record = load_yaml(
            PROJECT_ROOT
            / "model_registry"
            / "records"
            / "virchow"
            / "0.0.0.yaml"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            saved = register_model_version(root, record)
            self.assertTrue(saved.is_file())
            with self.assertRaises(FileExistsError):
                register_model_version(root, record)

    def test_registry_index_points_to_valid_record(self) -> None:
        records = validate_model_registry_index(
            PROJECT_ROOT / "model_registry" / "index.yaml"
        )
        self.assertEqual(len(records), 1)

    def test_production_promotion_requires_every_approval(self) -> None:
        record = {
            "status": "approved",
            "approval": {
                "technical_validation": self._approval("approved"),
                "licensing_review": self._approval("approved"),
                "commercial_use_approval": self._approval("approved"),
                "deployment_approval": self._approval("pending"),
            },
        }
        with self.assertRaises(ValueError):
            validate_production_promotion(record)

    def test_production_promotion_does_not_require_licensing_approval(self) -> None:
        record = {
            "status": "approved",
            "architecture": "example",
            "datasets": [{"dataset_id": "dataset"}],
            "training": {
                "experiment_ids": ["experiment"],
                "split_definitions": ["split"],
            },
            "checkpoints": [{"sha256": "a" * 64}],
            "evaluation": {"metrics": {"accuracy": 0.9}},
            "code_commit": "b" * 40,
            "licensing": {"status": "manual_review_required"},
            "approval": {
                "technical_validation": self._approval("approved"),
                "licensing_review": self._approval("pending"),
                "commercial_use_approval": self._approval("pending"),
                "deployment_approval": self._approval("approved"),
            },
        }
        validate_production_promotion(record)

    def test_technical_review_requires_all_checks_and_reviewer_evidence(self) -> None:
        review = {
            "status": "approved",
            "checks": {name: True for name in TECHNICAL_CHECKS},
            "approval": self._approval("approved"),
        }
        validate_technical_review(review)
        review["checks"]["performance"] = False
        with self.assertRaisesRegex(ValueError, "checks incomplete"):
            validate_technical_review(review)

    def test_commercial_review_requires_manual_evidence(self) -> None:
        review = {
            "status": "approved",
            "checks": {name: True for name in COMMERCIAL_CHECKS},
            "approval": self._approval("approved"),
        }
        review["checks"]["third_party_licensing"] = False
        review["checks"]["dataset_commercial_permissions"] = False
        review["checks"]["pretrained_weight_permissions"] = False
        review["checks"]["redistribution_hosting_rights"] = False
        review["checks"]["attribution_obligations"] = False
        review["checks"]["required_agreements"] = False
        validate_commercial_review(review)
        review["approval"]["evidence"] = []
        with self.assertRaisesRegex(ValueError, "evidence"):
            validate_commercial_review(review)

    def test_release_template_validates(self) -> None:
        manifest = validate_release_manifest(
            PROJECT_ROOT / "releases" / "release-template.yaml"
        )
        self.assertIsInstance(manifest, dict)

    def test_release_registry_is_append_only(self) -> None:
        manifest = load_yaml(
            PROJECT_ROOT / "releases" / "release-template.yaml"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            saved = register_release(root, manifest)
            self.assertTrue(saved.is_file())
            self.assertEqual(len(validate_release_index(root / "index.yaml")), 1)
            with self.assertRaises(FileExistsError):
                register_release(root, manifest)

    def test_release_checkpoint_hash_is_verified(self) -> None:
        manifest = load_yaml(
            PROJECT_ROOT / "releases" / "release-template.yaml"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "checkpoint.bin").write_bytes(b"checkpoint")
            manifest["artifacts"]["checkpoint"] = {
                "path": "checkpoint.bin",
                "sha256": "0" * 64,
            }
            manifest_path = root / "release.yaml"
            manifest_path.write_text(
                yaml.safe_dump(manifest),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                validate_release_manifest(manifest_path)

    def test_release_experiment_configuration_hash_must_match(self) -> None:
        manifest = load_yaml(
            PROJECT_ROOT / "releases" / "release-template.yaml"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "experiment.yaml").write_text(
                "seed: 42\n",
                encoding="utf-8",
            )
            experiment_manifest = {
                "experiment_id": "EXPERIMENT_001",
                "configuration": {"sha256": "f" * 64},
            }
            experiment_path = root / "experiment.json"
            experiment_path.write_text(
                json.dumps(experiment_manifest),
                encoding="utf-8",
            )
            manifest["provenance"]["experiments"] = [
                {
                    "experiment_id": "EXPERIMENT_001",
                    "manifest": {
                        "path": "experiment.json",
                        "sha256": sha256_file(experiment_path),
                    },
                    "configuration": {
                        "path": "experiment.yaml",
                        "sha256": sha256_file(root / "experiment.yaml"),
                    },
                    "dataset_configuration": None,
                }
            ]
            release_path = root / "release.yaml"
            release_path.write_text(
                yaml.safe_dump(manifest),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "checksum does not match"):
                validate_release_manifest(release_path)

    def test_release_gate_requires_complete_provenance(self) -> None:
        approved = {
            "licensing": {"unresolved_issues": ["manual-review-needed"]},
            "technical_validation": {
                "status": "approved",
                "checks": {name: True for name in TECHNICAL_CHECKS},
                "approval": {
                    "status": "approved",
                    "reviewer": "reviewer",
                    "date": "2026-12-04",
                    "evidence": ["report"],
                    "notes": "reviewed",
                },
            },
            "commercial_validation": {
                "status": "pending",
                "checks": {name: False for name in COMMERCIAL_CHECKS},
                "approval": {
                    "status": "pending",
                    "reviewer": None,
                    "date": None,
                    "evidence": [],
                    "notes": None,
                },
            },
            "deployment": {
                "compatible": True,
                "approval": {
                    "status": "approved",
                    "reviewer": "reviewer",
                    "date": "2026-12-04",
                    "evidence": ["deployment-check"],
                    "notes": "reviewed",
                },
            },
            "artifacts": {"checkpoint": {"path": "model.pt", "sha256": "a" * 64}},
            "provenance": {},
            "evaluation": {"metrics": {"accuracy": 0.9}},
        }
        with self.assertRaisesRegex(ValueError, "experiment manifest"):
            validate_release_approval_gate(approved)

    @staticmethod
    def _approval(status: str) -> dict[str, object]:
        if status == "pending":
            return {
                "status": status,
                "reviewer": None,
                "date": None,
                "evidence": [],
                "notes": None,
            }
        return {
            "status": status,
            "reviewer": "project-owner",
            "date": "2026-12-04",
            "evidence": ["review-record"],
            "notes": "Review documented.",
        }

    def test_inference_request_and_response_contract(self) -> None:
        payload = validate_inference_request({"inputs": [{"image": "base64"}]})
        response = build_inference_response(
            model_id="virchow",
            model_version="1.0.0",
            predictions=[{"class": "example"}],
        )
        self.assertEqual(payload["inputs"][0]["image"], "base64")
        self.assertEqual(response["model_version"], "1.0.0")


if __name__ == "__main__":
    unittest.main()
