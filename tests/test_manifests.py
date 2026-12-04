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
            output = create_experiment_output_directory(root, "CAM17_TEST_SEED42_001")
            manifest = generate_reproducibility_manifest(
                experiment_id="CAM17_TEST_SEED42_001",
                experiment_config_path=config,
                dataset_revision={"revision": "abc"},
                split_manifest_path=None,
                model_provenance={"checkpoint": "test"},
                output_directory=output,
                repository_root=root,
            )
            manifest_path = output / "reproducibility_manifest.json"
            self.assertTrue(manifest_path.is_file())
            saved = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["experiment_id"], manifest["experiment_id"])
            self.assertIn("sha256", saved["configuration"])

