import unittest
from pathlib import Path

from provenant_virchow.orchestration.pipelines import (
    DATASET_RUNNERS,
    resolve_existing_runner,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class PipelineIntegrationTests(unittest.TestCase):
    def test_all_frozen_dataset_runners_are_registered(self) -> None:
        self.assertEqual(
            set(DATASET_RUNNERS),
            {"txl-pbc", "gram-stain", "camelyon17", "raabin-wbc"},
        )

    def test_existing_runners_resolve_without_execution(self) -> None:
        for dataset_id in DATASET_RUNNERS:
            runner = resolve_existing_runner(dataset_id, PROJECT_ROOT)
            self.assertTrue(runner.is_file(), runner)

    def test_unknown_dataset_runner_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "No frozen dataset runner"):
            resolve_existing_runner("unknown", PROJECT_ROOT)
