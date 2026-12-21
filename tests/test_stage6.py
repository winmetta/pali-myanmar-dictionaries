"""Unit and integration tests for Stage 6 master database compiler."""

import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from pali_myanmar_dicts.schema import compute_content_hash, init_sqlite_db
from pali_myanmar_dicts.stage6 import compile_master_db


def _make_source_db(path: Path, source_id: str, rank: int, rows: list[tuple[str, str]]) -> None:
    conn = init_sqlite_db(path)
    try:
        conn.execute(
            "INSERT INTO sources (source_id,title_my,entry_kind,license_id,license_note,"
            "upstream_url,priority_rank) VALUES (?,?,?,?,?,?,?)",
            (source_id, source_id, "lexicon", "winmetta-pd-decision", "PD", "https://ex", rank),
        )
        for headword, lic in rows:
            rec = {
                "source_id": source_id,
                "entry_type": "pali_term",
                "headword": headword,
                "headword_norm": headword,
                "headword_iast": "dhamma",
                "definition_text": f"def-{headword}",
                "quality": "ocr" if lic == "CC-BY-SA-4.0" else "proofed",
                "license_id": lic,
            }
            chash = compute_content_hash(rec)
            conn.execute(
                "INSERT INTO entries (source_id,entry_type,headword,headword_norm,headword_iast,"
                "definition_text,quality,license_id,content_hash) VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    source_id,
                    "pali_term",
                    headword,
                    headword,
                    "dhamma",
                    f"def-{headword}",
                    rec["quality"],
                    lic,
                    chash,
                ),
            )
        conn.commit()
    finally:
        conn.close()


class Stage6Tests(unittest.TestCase):
    def test_compile_master_variants_and_lemmatizer(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            s1 = root / "s1.db"
            s2 = root / "s2.db"
            _make_source_db(s1, "book-a", 1, [("ဓမ္မ", "winmetta-pd-decision")])
            _make_source_db(
                s2,
                "book-b",
                2,
                [("ဓမ္မ", "winmetta-pd-decision"), ("ပဝ", "CC-BY-SA-4.0")],
            )

            tpr = root / "tpr.db"
            with closing(sqlite3.connect(tpr)) as conn:
                conn.execute("CREATE TABLE dpr_stem (word TEXT, stem TEXT)")
                conn.execute("CREATE TABLE dpr_breakup (word TEXT, breakup TEXT)")
                conn.execute("INSERT INTO dpr_stem VALUES ('dhammena', 'dhamma')")
                conn.execute(
                    "INSERT INTO dpr_breakup VALUES ('dhammadānaṃ', 'dhamma-dānaṃ (dhamma, dāna)')"
                )
                conn.commit()

            freococo = root / "freococo.jsonl"
            freococo.write_text(
                json.dumps({"word_id": 1, "pali_word": "ဓမ္မ"}, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )

            master = root / "master.db"
            res = compile_master_db(
                source_dbs=[s1, s2],
                output_path=master,
                tpr_db=tpr,
                freococo_jsonl=freococo,
                pd_only=False,
            )
            self.assertEqual(res, {"sources": 2, "entries": 3, "lemmatizer": 3})

            master_pd = root / "master-pd.db"
            res_pd = compile_master_db(
                source_dbs=[s1, s2],
                output_path=master_pd,
                tpr_db=tpr,
                freococo_jsonl=freococo,
                pd_only=True,
            )
            self.assertEqual(res_pd, {"sources": 2, "entries": 2, "lemmatizer": 3})

            with closing(sqlite3.connect(master)) as conn:
                self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                lem = conn.execute(
                    "SELECT lemma_my FROM pali_lemmatizer WHERE inflected_my = 'ဓမ္မေန'"
                ).fetchone()
                self.assertEqual(lem[0], "ဓမ္မ")
                fts = conn.execute(
                    "SELECT count(*) FROM entries_fts WHERE entries_fts MATCH 'headword : \"ဓမ္မ\"'"
                ).fetchone()[0]
                self.assertEqual(fts, 2)


class BuildMasterScriptTests(unittest.TestCase):
    def test_source_dir_replaces_only_same_named_defaults(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "build_master",
            Path(__file__).resolve().parents[1] / "scripts" / "build-master.py",
        )
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        defaults = (Path("a/one.db"), Path("b/two.db"))
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory, "first"), Path(directory, "second")
            first.mkdir()
            second.mkdir()
            (first / "two.db").touch()
            (second / "two.db").touch()
            self.assertEqual(module.resolve_source_dbs(defaults, []), list(defaults))
            self.assertEqual(
                module.resolve_source_dbs(defaults, [first]), [defaults[0], first / "two.db"]
            )
            self.assertEqual(
                module.resolve_source_dbs(defaults, [first, second]),
                [defaults[0], second / "two.db"],
            )
