"""The headword key version is in every database and agrees across Python and TypeScript."""

from __future__ import annotations

import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pali_myanmar_dicts.schema import (
    HEADWORD_KEY_VERSION,
    SCHEMA_VERSION,
    init_sqlite_db,
    stamp_meta,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


class KeyVersionTests(unittest.TestCase):
    def test_typescript_constant_matches_python(self) -> None:
        source = (REPO_ROOT / "packages/pali-text/src/index.ts").read_text(encoding="utf-8")
        match = re.search(r"export const HEADWORD_KEY_VERSION = (\d+);", source)
        self.assertIsNotNone(match)
        self.assertEqual(int(match.group(1)), HEADWORD_KEY_VERSION)

    def test_new_databases_carry_the_versions(self) -> None:
        for master in (False, True):
            with tempfile.TemporaryDirectory() as tmp:
                conn = init_sqlite_db(Path(tmp) / "x.db", include_master_tables=master)
                rows = dict(conn.execute("SELECT key, value FROM meta").fetchall())
                conn.close()
            self.assertEqual(rows["headword_key_version"], str(HEADWORD_KEY_VERSION))
            self.assertEqual(rows["schema_version"], str(SCHEMA_VERSION))

    def test_stamp_meta_adds_the_table_to_an_old_database_and_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            conn = sqlite3.connect(Path(tmp) / "old.db")
            stamp_meta(conn)
            stamp_meta(conn)
            count = conn.execute("SELECT count(*) FROM meta").fetchone()[0]
            conn.close()
        self.assertEqual(count, 2)

    def test_key_vectors_file_is_current(self) -> None:
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts/gen-key-vectors.py"), "--check"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
