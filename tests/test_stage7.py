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

    def test_package_release_adds_key_version_tarball_and_shards(self) -> None:
        import importlib.util
        import json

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
                conn.commit()
            shards = root / "shards"
            (shards / "s").mkdir(parents=True)
            (shards / "s" / "1000.json").write_text("{}", encoding="utf-8")
            (shards / "index.json").write_text(
                json.dumps({"shards": 1, "entries": 0, "headwords": 0}), encoding="utf-8"
            )
            tarball = root / "winmetta-pali-text-9.9.9.tgz"
            tarball.write_bytes(b"not really a tarball")

            out = root / "release"
            manifest = mod.package_release(
                artifacts=[db],
                output_dir=out,
                version_tag="v9",
                repo_root=Path(__file__).resolve().parents[1],
                extras=mod.ReleaseExtras(pali_text_tarball=tarball, shards_dir=shards),
            )
            self.assertEqual(manifest["headword_key_version"], 1)
            self.assertIn("pali-lookup-shards.tar.zst", manifest["assets"])
            pali_text = manifest["pali_text"]
            self.assertEqual(pali_text["tarball"], tarball.name)
            self.assertTrue(pali_text["integrity"].startswith("sha512-"))
            self.assertTrue((out / tarball.name).is_file())
            self.assertIn(tarball.name, (out / "SHA256SUMS").read_text(encoding="utf-8"))
            with closing(sqlite3.connect(db)) as conn:
                value = conn.execute(
                    "SELECT value FROM meta WHERE key = 'headword_key_version'"
                ).fetchone()
            self.assertEqual(value[0], "1")

    def test_stamping_twice_leaves_the_file_byte_for_byte_the_same(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "package_release",
            Path(__file__).resolve().parents[1] / "scripts" / "package-release.py",
        )
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "a.db"
            with closing(sqlite3.connect(db)) as conn:
                conn.execute("CREATE TABLE entries (id INTEGER)")
                conn.commit()
            mod._stamp(db)
            first = hashlib.sha256(db.read_bytes()).hexdigest()
            mod._stamp(db)
            self.assertEqual(hashlib.sha256(db.read_bytes()).hexdigest(), first)


class PackageReleaseSourceDirTests(unittest.TestCase):
    def test_source_dir_replaces_only_same_named_artifacts(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "package_release",
            Path(__file__).resolve().parents[1] / "scripts" / "package-release.py",
        )
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        defaults = (Path("dist/a/one.db"), Path("dist/b/two.db"))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "new").mkdir()
            (root / "new" / "two.db").touch()
            self.assertEqual(
                module.resolve_artifacts(defaults, [], root),
                [root / "dist/a/one.db", root / "dist/b/two.db"],
            )
            self.assertEqual(
                module.resolve_artifacts(defaults, [Path("new")], root),
                [root / "dist/a/one.db", root / "new" / "two.db"],
            )
