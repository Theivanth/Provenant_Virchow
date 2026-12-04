import csv
import tempfile
import unittest
from pathlib import Path

from provenant_virchow.data.splitting import validate_split_groups


class SplitTests(unittest.TestCase):
    def test_accepts_disjoint_group_splits(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "splits.csv"
            with path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=["group", "split"])
                writer.writeheader()
                writer.writerow({"group": "a", "split": "train"})
                writer.writerow({"group": "b", "split": "test"})
            result = validate_split_groups(path)
            self.assertEqual(result["train"], ["a"])
            self.assertEqual(result["test"], ["b"])

    def test_rejects_group_across_splits(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "splits.csv"
            with path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=["group", "split"])
                writer.writeheader()
                writer.writerow({"group": "a", "split": "train"})
                writer.writerow({"group": "a", "split": "test"})
            with self.assertRaisesRegex(ValueError, "overlap"):
                validate_split_groups(path)

