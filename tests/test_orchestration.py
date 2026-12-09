import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from provenant_virchow.orchestration.artifacts import build_artifact_record
from provenant_virchow.orchestration.experiment import prepare_experiment
from provenant_virchow.orchestration.kaggle import (
    package_kaggle_experiment,
    submit_kernel,
)
from provenant_virchow.orchestration.results import collect_result_archive


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class OrchestrationTests(unittest.TestCase):
    def test_prepare_experiment_creates_unique_output(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = root / "experiment.yaml"
            config.write_text(
                """
experiment_name: local-test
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
            experiment_id, output, _ = prepare_experiment(
                config,
                root / "experiments",
            )
            self.assertEqual(experiment_id, "TXL_PBC_YOLOV8N_SEED42_001")
            self.assertTrue((output / "config.yaml").is_file())
            self.assertTrue((output / "preparation.json").is_file())

    def test_package_contains_prepared_config(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            experiment = root / "experiment"
            experiment.mkdir()
            (experiment / "config.yaml").write_text("seed: 42\n", encoding="utf-8")
            package = package_kaggle_experiment(experiment, root / "packages")
            with zipfile.ZipFile(package) as archive:
                self.assertIn("config.yaml", archive.namelist())

    def test_submit_kernel_loads_project_env_without_overriding_environment(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            kernel_directory = Path(temporary) / "kernel"
            kernel_directory.mkdir()
            with (
                patch.dict(os.environ, {}, clear=True),
                patch("provenant_virchow.orchestration.kaggle.load_dotenv") as load_env,
                patch("kaggle.api.kaggle_api_extended.KaggleApi") as kaggle_api,
            ):
                os.environ["KAGGLE_API_TOKEN"] = "existing-environment-token"
                api_instance = kaggle_api.return_value
                api_instance.kernels_push.return_value = {"id": "test/kernel"}

                result = submit_kernel(
                    kernel_directory,
                    username="test",
                    kernel_slug="kernel",
                )

                load_env.assert_called_once_with(
                    dotenv_path=PROJECT_ROOT / ".env",
                    override=False,
                )
                api_instance.authenticate.assert_called_once()
                self.assertEqual(result, {"id": "test/kernel"})

    def test_collect_and_validate_result_archive(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            experiment_id = "TXL_PBC_YOLOV8N_SEED42_001"
            archive = root / "result.zip"
            with zipfile.ZipFile(archive, "w") as output:
                output.writestr(
                    "reproducibility_manifest.json",
                    json.dumps({"experiment_id": experiment_id}),
                )
            collected = collect_result_archive(archive, experiment_id, root / "collected")
            self.assertEqual(collected.name, experiment_id)

    def test_collect_result_archive_rejects_path_traversal_experiment_id(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "result.zip"
            with zipfile.ZipFile(archive, "w") as output:
                output.writestr(
                    "reproducibility_manifest.json",
                    json.dumps({"experiment_id": "escaped"}),
                )

            with self.assertRaisesRegex(ValueError, "Experiment ID"):
                collect_result_archive(archive, "../escaped", root / "collected")

            self.assertFalse((root / "escaped").exists())

    def test_artifact_record_requires_valid_type_and_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "result.zip"
            path.write_bytes(b"fixture")
            record = build_artifact_record(
                repository_id="org/results",
                repository_type="model",
                revision="abc123",
                artifact_path=str(path),
                experiment_id="TXL_PBC_YOLOV8N_SEED42_001",
            )
            self.assertEqual(record["revision"], "abc123")
            self.assertIn("sha256", record)


if __name__ == "__main__":
    unittest.main()
