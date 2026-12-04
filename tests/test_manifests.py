import json
import tempfile
import unittest
from pathlib import Path

from provenant_virchow.reproducibility.manifest import (
    create_experiment_output_directory,
    generate_experiment_id,
    generate_reproducibility_manifest,
)


class ManifestTests(unittest.TestCase):
    def test_experiment_id_format(self) -> None:
        value = generate_experiment_id("camelyon17", "UNI-CLAM", 42)
        self.assertEqual(value, "CAMELYON17_UNI_CLAM_SEED42_001")

    def test_manifest_links_config_and_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = root / "experiment.yaml"
            config.write_text("experiment_name: test\n", encoding="utf-8")
            dependency_lock = root / "requirements-lock.txt"
            dependency_lock.write_text("package==1.0\n", encoding="utf-8")
            dataset_config = root / "dataset.yaml"
            dataset_config.write_text("dataset_id: test\nversion: '1'\n", encoding="utf-8")
            output = create_experiment_output_directory(root, "CAM17_TEST_SEED42_001")
            manifest = generate_reproducibility_manifest(
                experiment_id="CAM17_TEST_SEED42_001",
                experiment_config_path=config,
                dataset_revision={"revision": "abc"},
                split_manifest_path=None,
                model_provenance={"checkpoint": "test"},
                output_directory=output,
                repository_root=root,
                dependency_lock_path=dependency_lock,
                dataset_config_path=dataset_config,
            )
            manifest_path = output / "reproducibility_manifest.json"
            self.assertTrue(manifest_path.is_file())
            saved = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["experiment_id"], manifest["experiment_id"])
            self.assertIn("sha256", saved["configuration"])
            self.assertEqual(saved["schema_version"], "2")
            self.assertIn("sha256", saved["dependency_lock"])
            self.assertIn("sha256", saved["dataset_config"])

