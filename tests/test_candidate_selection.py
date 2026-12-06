import json
import tempfile
import unittest
from pathlib import Path

from provenant_virchow.evaluation.selection import (
    validate_candidate_record_data,
    validate_five_seed_evidence,
)
from provenant_virchow.reproducibility.hashing import sha256_file


class CandidateSelectionTests(unittest.TestCase):
    def test_candidate_requires_exact_candidate_fields(self) -> None:
        candidate = {
            "candidate_id": "virchow-candidate",
            "model_id": "virchow",
            "model_version": "0.1.0",
            "status": "candidate",
            "architecture": "encoder-aggregator",
            "components": {"encoder": "selected", "aggregator": "selected"},
            "experiment_directories": ["experiment"] * 5,
            "metrics": {"auc": 0.9},
            "reports": ["evaluation/report.json"],
            "selection_rationale": "Selected from complete validation evidence.",
            "known_limitations": [],
            "licensing_status": "not_reviewed",
            "created_at": "2026-12-06",
        }
        self.assertEqual(
            validate_candidate_record_data(candidate)["candidate_id"],
            "virchow-candidate",
        )

    def test_five_seed_evidence_rejects_incomplete_seed_set(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            directories = []
            for seed in (42, 123, 2026, 7):
                directory = root / f"seed-{seed}"
                directory.mkdir()
                manifest = self._write_complete_manifest(directory, seed)
                directories.append(directory)
                self.assertIsInstance(manifest, dict)
            with self.assertRaisesRegex(ValueError, "Five-seed evidence"):
                validate_five_seed_evidence(directories)

    def test_five_seed_evidence_accepts_prescribed_seeds(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            directories = []
            for seed in (42, 123, 2026, 7, 21):
                directory = root / f"seed-{seed}"
                directory.mkdir()
                self._write_complete_manifest(directory, seed)
                directories.append(directory)
            evidence = validate_five_seed_evidence(directories)
            self.assertEqual(set(evidence["seeds"]), {42, 123, 2026, 7, 21})

    def _write_complete_manifest(
        self,
        directory: Path,
        seed: int,
    ) -> dict:
        config = directory / "config.yaml"
        config.write_text(
            f"experiment_name: test\nseed: {seed}\n",
            encoding="utf-8",
        )
        split = directory / "split.json"
        split.write_text(json.dumps({"train": [], "validation": [], "test": []}))
        checkpoint = directory / "model.pt"
        checkpoint.write_bytes(b"test checkpoint")
        manifest = {
            "experiment_id": f"TEST_SEED{seed}_001",
            "configuration": {
                "path": str(config),
                "sha256": sha256_file(config),
            },
            "dataset_revision": {"revision": "dataset-v1"},
            "split_manifest": {
                "path": str(split),
                "sha256": sha256_file(split),
            },
            "model_checkpoint": {
                "model_id": "test-model",
                "checkpoint": str(checkpoint),
                "sha256": sha256_file(checkpoint),
            },
            "code_revision": {
                "commit": "0123456789abcdef0123456789abcdef01234567",
                "working_tree_dirty": False,
            },
            "environment": {},
            "outputs": str(directory),
        }
        (directory / "reproducibility_manifest.json").write_text(
            json.dumps(manifest),
            encoding="utf-8",
        )
        return manifest


if __name__ == "__main__":
    unittest.main()
