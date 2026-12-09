import tempfile
import unittest
from pathlib import Path

from provenant_virchow.reproducibility.hashing import sha256_bytes, sha256_file


class HashingTests(unittest.TestCase):
    def test_sha256_file_matches_known_digest(self) -> None:
        import hashlib

        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "fixture.txt"
            path.write_text("abc", encoding="utf-8")
            self.assertEqual(sha256_file(path), hashlib.sha256(b"abc").hexdigest())

    def test_sha256_bytes_matches_known_digest(self) -> None:
        import hashlib

        self.assertEqual(sha256_bytes(b"abc"), hashlib.sha256(b"abc").hexdigest())

