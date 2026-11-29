"""Release notes always carry the required sections and fail when the docs are out of date."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from pali_myanmar_dicts.release_notes import (
    FULL_MASTER,
    LICENSES_DOC,
    MASTER_DOC,
    PD_MASTER,
    REQUIRED_HEADINGS,
    SHARDS,
    build_notes,
    expected_facts,
    stale_facts,
    write_notes,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _manifest(pd_entries: int = 387_137) -> dict[str, object]:
    def db(entries: int, zst: int, raw: int) -> dict[str, object]:
        return {"entries": entries, "zst_bytes": zst, "raw_bytes": raw, "zst_sha256": "0" * 64}

    return {
        "release": "v9.9.9",
        "headword_key_version": 1,
        "schema_version": 2,
        "pali_text": {"version": "0.1.0", "tarball": "p.tgz", "integrity": "sha512-x"},
        "assets": {
            PD_MASTER: db(pd_entries, 164_721_569, 877_142_016),
            FULL_MASTER: db(426_380, 179_041_702, 942_850_048),
            SHARDS: {"zst_bytes": 1, "raw_bytes": 2},
        },
    }


class ReleaseNotesTests(unittest.TestCase):
    def test_headings_are_pinned(self) -> None:
        self.assertEqual(
            REQUIRED_HEADINGS,
            (
                "## What to download",
                "## Assets",
                "## Master databases: which one to download",
                "## Licences and attribution",
                "## Key version and package",
                "## Verify your download",
            ),
        )

    def test_notes_carry_every_section_and_tag_links(self) -> None:
        notes = build_notes(_manifest(), REPO_ROOT, "v9.9.9")
        for heading in REQUIRED_HEADINGS:
            self.assertIn(heading, notes)
        self.assertIn("387,137", notes)
        self.assertIn("blob/v9.9.9/", notes)
        self.assertNotIn("](docs/", notes)
        self.assertNotIn("blob/main/", notes)

    def test_out_of_date_docs_stop_the_release(self) -> None:
        with self.assertRaises(ValueError) as caught:
            build_notes(_manifest(pd_entries=400_000), REPO_ROOT, "v9.9.9")
        self.assertIn("400,000", str(caught.exception))
        self.assertTrue(stale_facts("nothing", _manifest()))
        self.assertEqual(len(expected_facts(_manifest())), 7)

    def test_a_number_inside_a_longer_number_does_not_count(self) -> None:
        manifest = _manifest()
        facts = expected_facts(manifest)
        doc = " ".join(f"1{value}" for value in facts.values())  # 1387,137 etc. are not matches
        self.assertEqual(len(stale_facts(doc, manifest)), len(facts))
        doc = " ".join(f"`{value}`," for value in facts.values())  # a comma after is fine
        self.assertEqual(stale_facts(doc, manifest), [])
        self.assertTrue(stale_facts(" ".join(f"{value},000" for value in facts.values()), manifest))

    def test_write_notes_reads_the_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "manifest.json").write_text(json.dumps(_manifest()), encoding="utf-8")
            path = write_notes(Path(tmp), REPO_ROOT)
            self.assertTrue(
                path.read_text(encoding="utf-8").startswith("# pali-myanmar-dictionaries v9.9.9")
            )

    def test_a_failed_run_removes_stale_notes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "manifest.json").write_text(
                json.dumps(_manifest(pd_entries=400_000)), encoding="utf-8"
            )
            stale = Path(tmp) / "RELEASE_NOTES.md"
            stale.write_text("old notes", encoding="utf-8")
            with self.assertRaises(ValueError):
                write_notes(Path(tmp), REPO_ROOT)
            self.assertFalse(stale.exists())

    def test_the_docs_exist(self) -> None:
        self.assertTrue((REPO_ROOT / MASTER_DOC).is_file())
        self.assertTrue((REPO_ROOT / LICENSES_DOC).is_file())


if __name__ == "__main__":
    unittest.main()
