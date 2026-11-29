"""Stage 6 compiler for `pali-myanmar-master.db` and `pali-myanmar-master-pd.db`."""

from __future__ import annotations

import json
import re
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from pali_myanmar_dicts.normalize import normalize_myanmar_text, to_headword_norm
from pali_myanmar_dicts.schema import init_sqlite_db
from pali_myanmar_dicts.translit import iast_to_myanmar
from pali_myanmar_dicts.zawgyi import has_zawgyi_codepoint_marker

PD_ALLOWED_LICENSES = ("winmetta-pd-decision", "CC0-1.0")
_IAST_TOKEN_RE = re.compile(r"[a-zA-ZāīūṅñṭḍṇḷṃĀĪŪṄÑṬḌṆḶṂ]+")


def _safe_iast_to_my(roman: str) -> str | None:
    if not roman or not roman.strip():
        return None
    try:
        my = normalize_myanmar_text(
            iast_to_myanmar(roman.strip()), single_line=True, check_zawgyi=False
        )
    except ValueError, KeyError:
        return None
    if not my or has_zawgyi_codepoint_marker(my):
        return None
    return my


def _convert_breakup_to_my(breakup: str) -> str | None:
    if not breakup or not breakup.strip():
        return None
    converted = _IAST_TOKEN_RE.sub(lambda m: _safe_iast_to_my(m.group(0)) or m.group(0), breakup)
    cleaned = normalize_myanmar_text(converted, single_line=True, check_zawgyi=False)
    return None if not cleaned or has_zawgyi_codepoint_marker(cleaned) else cleaned


def _attach_and_copy_sources(
    conn: sqlite3.Connection,
    source_dbs: list[Path],
    *,
    pd_only: bool,
) -> dict[str, int]:
    copied_entries = 0
    for idx, db_path in enumerate(source_dbs):
        alias = f"src_{idx}"
        conn.execute(f"ATTACH DATABASE ? AS {alias}", (str(db_path.resolve()),))
        try:
            conn.execute(f"INSERT OR IGNORE INTO sources SELECT * FROM {alias}.sources")
            if pd_only:
                conn.execute(
                    "UPDATE sources SET license_id = 'winmetta-pd-decision', "
                    "license_note = 'Win Metta public-domain decision (2026-11-26); "
                    "non-PD rows excluded.' "
                    f"WHERE source_id IN (SELECT source_id FROM {alias}.sources) "
                    "AND license_id NOT IN ('winmetta-pd-decision', 'CC0-1.0')"
                )
            conn.execute(
                f"INSERT OR IGNORE INTO source_volumes SELECT * FROM {alias}.source_volumes"
            )
            where_clause = (
                "WHERE license_id IN ('winmetta-pd-decision', 'CC0-1.0')" if pd_only else ""
            )
            before = conn.total_changes
            conn.execute(
                "INSERT INTO entries ("
                "source_id, entry_type, headword, headword_norm, headword_iast, homonym_no, "
                "pos, etymology, root_pali, definition_text, senses_json, english_gloss, "
                "volume_code, printed_page, printed_page_end, pdf_page, citations_json, "
                "extra_json, quality, license_id, content_hash"
                ") SELECT "
                "source_id, entry_type, headword, headword_norm, headword_iast, homonym_no, "
                "pos, etymology, root_pali, definition_text, senses_json, english_gloss, "
                "volume_code, printed_page, printed_page_end, pdf_page, citations_json, "
                "extra_json, quality, license_id, content_hash "
                f"FROM {alias}.entries {where_clause}"
            )
            copied_entries += conn.total_changes - before
        finally:
            conn.commit()
            conn.execute(f"DETACH DATABASE {alias}")
    return {"entries": copied_entries}


_LEM_INSERT_SQL = (
    "INSERT OR IGNORE INTO pali_lemmatizer "
    "(inflected_my, inflected_norm, inflected_iast, lemma_my, breakup_my, source_tag) "
    "VALUES (?,?,?,?,?,?)"
)


def _flush_lemmatizer_batch(
    conn: sqlite3.Connection,
    batch: list[tuple[str, str, str | None, str | None, str | None, str]],
) -> int:
    if not batch:
        return 0
    conn.executemany(_LEM_INSERT_SQL, batch)
    count = len(batch)
    batch.clear()
    return count


def _populate_dpr_stem(conn: sqlite3.Connection, tpr: sqlite3.Connection) -> int:
    count = 0
    batch: list[tuple[str, str, str | None, str | None, str | None, str]] = []
    for word, stem in tpr.execute("SELECT word, stem FROM dpr_stem"):
        inf_my = _safe_iast_to_my(word)
        lem_my = _safe_iast_to_my(stem)
        inf_norm = to_headword_norm(inf_my) if inf_my else ""
        if inf_my and lem_my and inf_norm:
            batch.append((inf_my, inf_norm, word.strip(), lem_my, None, "dpr_stem"))
            if len(batch) >= 20_000:
                count += _flush_lemmatizer_batch(conn, batch)
    return count + _flush_lemmatizer_batch(conn, batch)


def _populate_dpr_breakup(conn: sqlite3.Connection, tpr: sqlite3.Connection) -> int:
    count = 0
    batch: list[tuple[str, str, str | None, str | None, str | None, str]] = []
    for word, breakup in tpr.execute("SELECT word, breakup FROM dpr_breakup"):
        inf_my = _safe_iast_to_my(word)
        brk_my = _convert_breakup_to_my(breakup)
        inf_norm = to_headword_norm(inf_my) if inf_my else ""
        if inf_my and brk_my and inf_norm:
            batch.append((inf_my, inf_norm, word.strip(), None, brk_my, "dpr_breakup"))
            if len(batch) >= 20_000:
                count += _flush_lemmatizer_batch(conn, batch)
    return count + _flush_lemmatizer_batch(conn, batch)


def _populate_lemmatizer_from_tpr(conn: sqlite3.Connection, tpr_db: Path) -> dict[str, int]:
    if not tpr_db.is_file():
        return {"dpr_stem": 0, "dpr_breakup": 0}
    with closing(sqlite3.connect(f"file:{tpr_db.resolve()}?mode=ro", uri=True)) as tpr:
        return {
            "dpr_stem": _populate_dpr_stem(conn, tpr),
            "dpr_breakup": _populate_dpr_breakup(conn, tpr),
        }


def _populate_lemmatizer_from_freococo(conn: sqlite3.Connection, freococo_jsonl: Path) -> int:
    if not freococo_jsonl.is_file():
        return 0
    batch: list[tuple[str, str, None, str, None, str]] = []
    inserted = 0
    with freococo_jsonl.open(encoding="utf-8") as handle:
        for line in handle:
            obj = json.loads(line)
            raw = (obj.get("pali_word") or "").strip()
            if not raw or has_zawgyi_codepoint_marker(raw):
                continue
            word_my = normalize_myanmar_text(raw, single_line=True, check_zawgyi=False)
            norm = to_headword_norm(word_my)
            if not word_my or not norm:
                continue
            batch.append((word_my, norm, None, word_my, None, "freococo"))
            if len(batch) >= 20_000:
                conn.executemany(
                    "INSERT OR IGNORE INTO pali_lemmatizer "
                    "(inflected_my, inflected_norm, inflected_iast, lemma_my, breakup_my, "
                    "source_tag) VALUES (?,?,?,?,?,?)",
                    batch,
                )
                inserted += len(batch)
                batch.clear()
    if batch:
        conn.executemany(
            "INSERT OR IGNORE INTO pali_lemmatizer "
            "(inflected_my, inflected_norm, inflected_iast, lemma_my, breakup_my, "
            "source_tag) VALUES (?,?,?,?,?,?)",
            batch,
        )
        inserted += len(batch)
    return inserted


def compile_master_db(
    *,
    source_dbs: list[Path],
    output_path: Path,
    tpr_db: Path | None = None,
    freococo_jsonl: Path | None = None,
    pd_only: bool = False,
) -> dict[str, int]:
    """Compile `pali-myanmar-master.db` or `pali-myanmar-master-pd.db` atomically."""
    if output_path.exists():
        raise FileExistsError(f"Output already exists: {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix=f".{output_path.stem}-", dir=output_path.parent) as tmp:
        staged = Path(tmp) / output_path.name
        conn = init_sqlite_db(staged, include_master_tables=True)
        try:
            _attach_and_copy_sources(conn, source_dbs, pd_only=pd_only)
            if tpr_db is not None:
                _populate_lemmatizer_from_tpr(conn, tpr_db)
            if freococo_jsonl is not None:
                _populate_lemmatizer_from_freococo(conn, freococo_jsonl)
            conn.commit()
            conn.execute("VACUUM")
            conn.execute("ANALYZE")
            entry_count = conn.execute("SELECT count(*) FROM entries").fetchone()[0]
            lem_count = conn.execute("SELECT count(*) FROM pali_lemmatizer").fetchone()[0]
            src_count = conn.execute("SELECT count(*) FROM sources").fetchone()[0]
        finally:
            conn.close()
        staged.replace(output_path)
    return {"sources": src_count, "entries": entry_count, "lemmatizer": lem_count}
