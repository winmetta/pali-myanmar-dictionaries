#!/usr/bin/env python3
"""Validate `pali-myanmar-master*.db` integrity, license isolation, and golden queries."""

from __future__ import annotations

import argparse
import sqlite3
import time
from contextlib import closing
from pathlib import Path


def _timed_query(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> tuple[list, float]:
    t0 = time.perf_counter()
    rows = conn.execute(sql, params).fetchall()
    ms = (time.perf_counter() - t0) * 1000.0
    return rows, ms


def _run_golden_queries(conn: sqlite3.Connection) -> dict[str, float]:
    timings: dict[str, float] = {}
    rows, ms = _timed_query(
        conn,
        "SELECT e.source_id, s.priority_rank, e.headword "
        "FROM entries e JOIN sources s ON s.source_id = e.source_id "
        "WHERE e.headword = ? ORDER BY s.priority_rank",
        ("ဓမ္မ",),
    )
    if len({r[0] for r in rows}) < 3:
        raise ValueError(f"Expected multi-book hits for ဓမ္မ, got {len(rows)}")
    timings["exact_ms"] = round(ms, 2)

    rows, ms = _timed_query(
        conn, "SELECT DISTINCT source_id FROM entries WHERE headword_norm = ?", ("ဓမမ",)
    )
    if len(rows) < 3:
        raise ValueError("Loose unstacked lookup failed for ဓမမ")
    timings["loose_ms"] = round(ms, 2)

    rows, ms = _timed_query(
        conn, "SELECT count(*) FROM entries WHERE headword_iast = ?", ("dhamma",)
    )
    if rows[0][0] < 3:
        raise ValueError("Roman IAST lookup failed for dhamma")
    timings["iast_ms"] = round(ms, 2)

    rows, ms = _timed_query(
        conn,
        "SELECT DISTINCT l.lemma_my FROM pali_lemmatizer l WHERE l.inflected_my = ?",
        ("ဓမ္မေန",),
    )
    if not any(r[0] == "ဓမ္မ" for r in rows):
        raise ValueError(f"Inflected lemmatizer lookup failed for ဓမ္မေန: {rows}")
    timings["lemmatizer_ms"] = round(ms, 2)

    rows, ms = _timed_query(
        conn, "SELECT count(*) FROM entries_fts WHERE entries_fts MATCH ?", ('headword : "ကုသလ"',)
    )
    if rows[0][0] < 1:
        raise ValueError("FTS5 lookup failed for ကုသလ")
    timings["fts5_ms"] = round(ms, 2)

    for name, val in timings.items():
        if val >= 10.0:
            raise ValueError(f"Query {name} exceeded 10ms budget: {val}ms")
    return timings


def validate_master_db(db_path: Path, *, pd_only: bool = False) -> dict[str, object]:
    with closing(sqlite3.connect(f"file:{db_path.resolve()}?mode=ro", uri=True)) as conn:
        if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError(f"SQLite integrity failure: {db_path}")
        if conn.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise ValueError(f"SQLite foreign-key failure: {db_path}")

        src_count = conn.execute("SELECT count(*) FROM sources").fetchone()[0]
        vol_count = conn.execute("SELECT count(*) FROM source_volumes").fetchone()[0]
        entry_count = conn.execute("SELECT count(*) FROM entries").fetchone()[0]
        lem_count = conn.execute("SELECT count(*) FROM pali_lemmatizer").fetchone()[0]
        if src_count != 11:
            raise ValueError(f"Expected 11 sources, got {src_count}")
        if vol_count != 32:
            raise ValueError(f"Expected 32 source_volumes, got {vol_count}")
        if pd_only:
            non_pd = conn.execute(
                "SELECT count(*) FROM entries "
                "WHERE license_id NOT IN ('winmetta-pd-decision', 'CC0-1.0')"
            ).fetchone()[0]
            if non_pd:
                raise ValueError(f"Found {non_pd} non-PD entries in {db_path}")

        timings = _run_golden_queries(conn)
        print(
            f"{db_path.name}: {src_count} sources, {vol_count} volumes, "
            f"{entry_count} entries, {lem_count} lemmatizer rows | timings={timings}"
        )
        return {
            "sources": src_count,
            "volumes": vol_count,
            "entries": entry_count,
            "lemmatizer": lem_count,
            "timings": timings,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, default=Path("dist/stage6"), nargs="?")
    args = parser.parse_args()
    validate_master_db(args.directory / "pali-myanmar-master.db", pd_only=False)
    validate_master_db(args.directory / "pali-myanmar-master-pd.db", pd_only=True)


if __name__ == "__main__":
    main()
