"""Unit tests for Stage 7 release packaging, checksums, and manifest."""

import hashlib
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


class Stage7Tests(unittest.TestCase):
    def test_package_release_creates_zst_manifest_and_sha256sums(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "package_release",
            Path(__file__).resolve().parents[1] / "scripts" / "package-release.py",
        )
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db = root / "sample.db"
            with closing(sqlite3.connect(db)) as conn:
                conn.execute("CREATE TABLE entries (headword TEXT, license_id TEXT)")
                conn.execute("INSERT INTO entries VALUES ('ဓမ္မ', 'winmetta-pd-decision')")
                conn.commit()
            jsonl = root / "sample.jsonl"
            jsonl.write_text('{"headword":"ဓမ္မ"}\n', encoding="utf-8")

            out = root / "release"
            repo_root = Path(__file__).resolve().parents[1]
            manifest = mod.package_release(
                artifacts=[db, jsonl],
                output_dir=out,
                version_tag="v0.1.0-test",
                repo_root=repo_root,
            )
            self.assertEqual(manifest["release"], "v0.1.0-test")
            self.assertIn("sample.db.zst", manifest["assets"])
            self.assertIn("sample.jsonl.zst", manifest["assets"])
            self.assertEqual(manifest["assets"]["sample.db.zst"]["entries"], 1)

            sums = (out / "SHA256SUMS").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(sums), 3)
            for line in sums:
                digest, fname = line.split("  ", 1)
                actual = hashlib.sha256((out / fname).read_bytes()).hexdigest()
                self.assertEqual(digest, actual)

            decompressed = root / "sample-out.jsonl"
            subprocess.run(
                ["zstd", "-d", "-q", "-o", str(decompressed), str(out / "sample.jsonl.zst")],
                check=True,
            )
            self.assertEqual(decompressed.read_bytes(), jsonl.read_bytes())
