import tempfile
import unittest
from pathlib import Path

from provenant_virchow.orchestration.kaggle_runner import run_kaggle_experiment


class KaggleRunnerTests(unittest.TestCase):
    def test_dry_run_creates_required_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = root / "experiment.yaml"
            config.write_text(
                """
experiment_name: kaggle-dry-run
dataset: txl-pbc
model: yolov8n
seed: 42
training: {}
evaluation: {}
device: cpu
outputs: {}
artifacts:
  upload: false
""".strip(),
                encoding="utf-8",
            )
            experiment_id, output = run_kaggle_experiment(
                config,
                root / "experiments",
                repository_root=root,
                dry_run=True,
            )
            self.assertTrue((output / "config.yaml").is_file())
            self.assertTrue((output / "environment.txt").is_file())
            self.assertTrue((output / "run.log").is_file())
            self.assertTrue((output / "reproducibility_manifest.json").is_file())
            self.assertIn("dry-run-ready", (output / "run.log").read_text())

    def test_unknown_dataset_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = root / "experiment.yaml"
            config.write_text(
                """
experiment_name: unknown
dataset: not-in-scope
model: yolov8n
seed: 42
training: {}
evaluation: {}
device: cpu
outputs: {}
artifacts:
  upload: false
""".strip(),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "Unknown frozen dataset"):
                run_kaggle_experiment(
                    config,
                    root / "experiments",
                    repository_root=root,
                    dry_run=True,
                )
            self.assertFalse((root / "experiments").exists())
