"""Static lookup shards: every entry is found through its key, and big prefixes are split."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from pali_myanmar_dicts.schema import HEADWORD_KEY_VERSION, init_sqlite_db
from pali_myanmar_dicts.shards import (
    build_shards,
    shard_for_key,
    shard_name,
)


def _make_db(path: Path, rows: list[tuple[str, str, str, str, str]]) -> None:
    """rows: (source_id, headword, key, definition, entry_type)."""
    conn = init_sqlite_db(path, include_master_tables=True)
    for rank, source in enumerate(("a", "b"), start=1):
        conn.execute(
            "INSERT INTO sources VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                source,
                f"title-{source}",
                None,
                "author",
                "1950",
                "lexicon",
                1,
                "winmetta-pd-decision",
                "note",
                "https://example.org",
                rank,
            ),
        )
        conn.execute(
            "INSERT INTO source_volumes (source_id, volume_code) VALUES (?, '1')", (source,)
        )
    for number, (source, head, key, definition, kind) in enumerate(rows):
        conn.execute(
            "INSERT INTO entries (source_id, entry_type, headword, headword_norm, definition_text, "
            "volume_code, printed_page, quality, license_id, content_hash) "
            "VALUES (?,?,?,?,?,'1',?, 'proofed', 'winmetta-pd-decision', ?)",
            (source, kind, head, key, definition, number + 1, f"h{number}"),
        )
        if kind == "myanmar_term":
            conn.execute(
                "UPDATE entries SET english_gloss = 'body' WHERE content_hash = ?", (f"h{number}",)
            )
    conn.commit()
    conn.close()


def _lookup(out: Path, key: str) -> list[list[object]]:
    index = json.loads((out / "index.json").read_text(encoding="utf-8"))
    prefix, exact = shard_for_key(key, set(index["split"]))
    path = out / "s" / f"{shard_name(prefix, exact=exact)}.json"
    if not path.is_file():
        return []
    return [w for w in json.loads(path.read_text(encoding="utf-8"))["w"] if w[0] == key]


class ShardTests(unittest.TestCase):
    def test_round_trip_split_and_ordering(self) -> None:
        keys = ["ဓမမ", "ဓမမာ", "ဓမမတ", "ဓမမပဒ", "ဓမမက", "ဓမမခ", "ဓမမဂ", "ဥ", "ပါ"]
        rows = [
            ("b", "ဓမ္မ", "ဓမမ", "from b", "pali_term"),
            ("a", "ဓမ္မ", "ဓမမ", "from a", "pali_term"),
        ]
        rows += [("a", key, key, "x" * 80, "pali_term") for key in keys[1:]]
        rows.append(("a", "ကိုယ်", "ကိုယ်", "burmese side", "myanmar_term"))
        with tempfile.TemporaryDirectory() as tmp:
            db, out = Path(tmp) / "m.db", Path(tmp) / "out"
            _make_db(db, rows)
            index = build_shards(db, out, max_bytes=300)
            self.assertEqual(index["keyVersion"], HEADWORD_KEY_VERSION)
            self.assertIn("ဓမမ", index["split"])
            for key in keys:
                self.assertTrue(_lookup(out, key), key)
            reverse = _lookup(out, "ကိုယ်")  # reverse entries are included, with their English gloss
            self.assertEqual(len(reverse), 1)
            self.assertEqual(reverse[0][3][0]["x"], "body")
            self.assertNotIn("x", _lookup(out, "ဥ")[0][3][0])
            groups = _lookup(out, "ဓမမ")
            self.assertEqual(
                [e["d"] for e in groups[0][3]], ["from a", "from b"]
            )  # best source first
            self.assertEqual(index["entries"], len(rows))
            self.assertEqual(index["excludedTypes"], [])

    def test_refuses_a_database_without_the_key_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "m.db"
            _make_db(db, [("a", "ဓမ္မ", "ဓမမ", "d", "pali_term")])
            import sqlite3

            conn = sqlite3.connect(db)
            conn.execute("DELETE FROM meta")
            conn.commit()
            conn.close()
            with self.assertRaises(ValueError):
                build_shards(db, Path(tmp) / "out")


if __name__ == "__main__":
    unittest.main()
