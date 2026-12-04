from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ScaffoldTests(unittest.TestCase):
    def test_required_stage_one_directories_exist(self) -> None:
        required = [
            "configs/datasets",
            "configs/models",
            "configs/experiments",
            "configs/infrastructure",
            "src/provenant_virchow/config",
            "src/provenant_virchow/data",
            "src/provenant_virchow/models",
            "src/provenant_virchow/features",
            "src/provenant_virchow/training",
            "src/provenant_virchow/evaluation",
            "src/provenant_virchow/orchestration",
            "src/provenant_virchow/reproducibility",
            "pipelines/txl_pbc",
            "pipelines/gram_stain",
            "pipelines/camelyon17",
            "pipelines/raabin_wbc",
            "kaggle/templates",
            "kaggle/runners",
            "scripts",
            "tests",
            "docs",
        ]
        for relative in required:
            self.assertTrue((PROJECT_ROOT / relative).is_dir(), relative)

    def test_frozen_configuration_templates_exist(self) -> None:
        for name in ("txl_pbc", "gram_stain", "camelyon17", "raabin_wbc"):
            self.assertTrue((PROJECT_ROOT / "configs/datasets" / f"{name}.yaml").is_file())
        for name in (
            "yolov8n",
            "uni",
            "virchow2",
            "prov_gigapath",
            "conch",
            "phikon",
            "pathoduet",
            "clam",
        ):
            self.assertTrue((PROJECT_ROOT / "configs/models" / f"{name}.yaml").is_file())


if __name__ == "__main__":
    unittest.main()

