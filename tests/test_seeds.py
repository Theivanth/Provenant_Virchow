import random
import unittest

from provenant_virchow.training.seeds import (
    PRESCRIBED_SEEDS,
    set_reproducible_seed,
    validate_seed,
)


class SeedTests(unittest.TestCase):
    def test_fixed_seed_protocol(self) -> None:
        self.assertEqual(PRESCRIBED_SEEDS, (42, 123, 2026, 7, 21))

    def test_rejects_unapproved_seed(self) -> None:
        with self.assertRaises(ValueError):
            validate_seed(99)

    def test_seed_applies_python_randomness(self) -> None:
        set_reproducible_seed(42)
        first = random.random()
        set_reproducible_seed(42)
        second = random.random()
        self.assertEqual(first, second)

