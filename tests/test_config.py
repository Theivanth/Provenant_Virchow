import tempfile
import unittest
from pathlib import Path

from provenant_virchow.config.loader import load_yaml
from provenant_virchow.config.validation import (
    validate_dataset_config,
    validate_experiment_config,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ConfigTests(unittest.TestCase):
    def test_load_existing_dataset_config(self) -> None:
        config = load_yaml(PROJECT_ROOT / "configs/datasets/txl_pbc.yaml")
        validate_dataset_config(config)
        self.assertEqual(config["dataset_id"], "txl-pbc")

    def test_missing_experiment_fields_fail_clearly(self) -> None:
        with self.assertRaisesRegex(ValueError, "missing fields"):
            validate_experiment_config({"experiment_name": "baseline"})

    def test_unapproved_experiment_seed_fails(self) -> None:
        config = {
            "experiment_name": "test",
            "dataset": "txl-pbc",
            "model": "yolov8n",
            "seed": 99,
            "training": {},
            "evaluation": {},
            "device": "cpu",
            "outputs": {},
            "artifacts": {"upload": False},
        }
        with self.assertRaisesRegex(ValueError, "seed"):
            validate_experiment_config(config)

    def test_missing_yaml_file_has_helpful_error(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(FileNotFoundError):
                load_yaml(Path(temporary) / "missing.yaml")

