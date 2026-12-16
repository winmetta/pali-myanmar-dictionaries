"""Static lookup shards for web clients: a master database split by the loose headword key.

A client computes the key of the typed word (`@winmetta/pali-text`), finds its shard with
`shard_for_key`, fetches that one JSON file and reads the entries. Shards are keyed by
`headword_norm`, so spelling variants (ဓမ္မ, ဓမမ, ဓမ္မာ) share a file. See docs/shards.md.
"""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

from pali_myanmar_dicts.schema import HEADWORD_KEY_VERSION

SHARD_FORMAT = 1
START_PREFIX = 3
MAX_PREFIX = 8
DEFAULT_MAX_BYTES = 1_000_000
# Nothing is left out: the Burmese → English → Pāḷi reverse dictionary (`myanmar_term`, only
# `u-hoke-sein-mep`) is in the shards since v0.3.0, with its English gloss in `x`.
DEFAULT_EXCLUDED_TYPES: tuple[str, ...] = ()

CC_BY_SA_ATTRIBUTION = (
    "Tipiṭaka Pāḷi-Myanmā Abhidhāna — digitised, IEBH / BTHAR, "
    "https://github.com/bthar-mx/tipitaka-abhidhana"
)
LICENSES = {
    "winmetta-pd-decision": {"name": "Public domain (Win Metta decision, 2026-11-26)"},
    "CC0-1.0": {"name": "CC0 1.0", "url": "https://creativecommons.org/publicdomain/zero/1.0/"},
    "CC-BY-SA-4.0": {
        "name": "CC BY-SA 4.0",
        "url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "attribution": CC_BY_SA_ATTRIBUTION,
    },
}

Entry = dict[str, object]
Group = tuple[str, str, str | None, list[Entry]]  # key, headword, iast, entries


def shard_name(prefix: str, *, exact: bool = False) -> str:
    """File stem for a shard: the prefix's code points in hex, `_` marking the exact-key shard."""
    stem = "-".join(f"{ord(ch):x}" for ch in prefix)
    return f"{stem}_" if exact else stem


def shard_for_key(key: str, split: set[str]) -> tuple[str, bool]:
    """The prefix (and whether it is the exact-key shard of a split prefix) holding `key`."""
    prefix = key[:START_PREFIX]
    while prefix in split:
        if len(key) == len(prefix):
            return prefix, True
        prefix = key[: len(prefix) + 1]
    return prefix, False


def _entry(row: sqlite3.Row, source_license: dict[str, str]) -> Entry:
    entry: Entry = {"s": row["source_id"], "d": row["definition_text"] or ""}
    for field, short in (
        ("pos", "t"),
        ("etymology", "e"),
        ("volume_code", "v"),
        ("printed_page", "g"),
    ):
        if row[field] is not None and row[field] != "":
            entry[short] = row[field]
    if row["english_gloss"]:
        entry["x"] = row["english_gloss"]
    if row["quality"] != "proofed":
        entry["q"] = row["quality"]
    if row["license_id"] != source_license[row["source_id"]]:
        entry["l"] = row["license_id"]
    return entry


def read_groups(
    conn: sqlite3.Connection, excluded_types: Iterable[str] = DEFAULT_EXCLUDED_TYPES
) -> list[Group]:
    """All entries grouped by (key, headword), best dictionary first, sorted by key."""
    conn.row_factory = sqlite3.Row
    source_license = {
        r["source_id"]: r["license_id"] for r in conn.execute("SELECT * FROM sources")
    }
    excluded = tuple(excluded_types)
    marks = ",".join("?" for _ in excluded) or "''"
    rows = conn.execute(
        "SELECT e.*, s.priority_rank FROM entries e JOIN sources s USING (source_id) "
        f"WHERE e.entry_type NOT IN ({marks}) AND e.headword_norm != '' "
        "ORDER BY e.headword_norm, e.headword, s.priority_rank, e.volume_code, "
        "e.printed_page, e.id",
        excluded,
    )
    grouped: dict[tuple[str, str], tuple[str | None, list[Entry]]] = {}
    for row in rows:
        slot = grouped.setdefault(
            (row["headword_norm"], row["headword"]), (row["headword_iast"], [])
        )
        slot[1].append(_entry(row, source_license))
    return [(key, head, iast, entries) for (key, head), (iast, entries) in grouped.items()]


def _group_json(group: Group) -> list[object]:
    key, headword, iast, entries = group
    return [key, headword, iast, entries]


def _size(group: Group) -> int:
    return len(json.dumps(_group_json(group), ensure_ascii=False, separators=(",", ":")).encode())


def plan_shards(
    groups: list[Group], max_bytes: int
) -> tuple[dict[tuple[str, bool], list[Group]], set[str]]:
    """Split prefixes that are too big. Returns the shards by (prefix, exact) and the split set."""
    split: set[str] = set()
    shards: dict[tuple[str, bool], list[Group]] = {}
    pending: list[tuple[str, list[Group]]] = []
    by_start: dict[str, list[Group]] = defaultdict(list)
    for group in groups:
        by_start[group[0][:START_PREFIX]].append(group)
    pending.extend(by_start.items())
    while pending:
        prefix, members = pending.pop()
        total = sum(_size(g) for g in members)
        longest = max(len(g[0]) for g in members)
        if total <= max_bytes or len(prefix) >= MAX_PREFIX or longest <= len(prefix):
            shards[(prefix, False)] = members
            continue
        split.add(prefix)
        children: dict[str, list[Group]] = defaultdict(list)
        for group in members:
            if len(group[0]) == len(prefix):
                shards.setdefault((prefix, True), []).append(group)
            else:
                children[group[0][: len(prefix) + 1]].append(group)
        pending.extend(children.items())
    return shards, split


def _source_rows(conn: sqlite3.Connection) -> list[dict[str, object]]:
    conn.row_factory = sqlite3.Row
    return [
        {
            "id": r["source_id"],
            "title": r["title_my"],
            "titleEn": r["title_pali_en"],
            "author": r["author_my"],
            "year": r["pub_year"],
            "kind": r["entry_kind"],
            "license": r["license_id"],
            "rank": r["priority_rank"],
            "upstream": r["upstream_url"],
        }
        for r in conn.execute("SELECT * FROM sources ORDER BY priority_rank")
    ]


def _write_json(path: Path, data: object) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    path.write_text(text, encoding="utf-8")
    return len(text.encode("utf-8"))


def build_shards(
    db_path: Path,
    out_dir: Path,
    *,
    max_bytes: int = DEFAULT_MAX_BYTES,
    excluded_types: Iterable[str] = DEFAULT_EXCLUDED_TYPES,
) -> dict[str, object]:
    """Write `index.json`, `sources.json` and `s/<name>.json` for a master database."""
    if out_dir.exists():
        raise FileExistsError(f"Output already exists: {out_dir}")
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        version = conn.execute(
            "SELECT value FROM meta WHERE key = 'headword_key_version'"
        ).fetchone()
        if version is None or int(version[0]) != HEADWORD_KEY_VERSION:
            raise ValueError("Database key version is missing or differs from the package")
        groups = read_groups(conn, excluded_types)
        sources = _source_rows(conn)
    finally:
        conn.close()
    shards, split = plan_shards(groups, max_bytes)
    biggest = 0
    for (prefix, exact), members in shards.items():
        body = {
            "v": SHARD_FORMAT,
            "k": HEADWORD_KEY_VERSION,
            "p": prefix,
            "w": [_group_json(g) for g in members],
        }
        size = _write_json(out_dir / "s" / f"{shard_name(prefix, exact=exact)}.json", body)
        biggest = max(biggest, size)
    _write_json(
        out_dir / "sources.json", {"v": SHARD_FORMAT, "sources": sources, "licenses": LICENSES}
    )
    index = {
        "v": SHARD_FORMAT,
        "keyVersion": HEADWORD_KEY_VERSION,
        "startPrefix": START_PREFIX,
        "split": sorted(split),
        "shards": len(shards),
        "entries": sum(len(g[3]) for g in groups),
        "headwords": len(groups),
        "excludedTypes": sorted(excluded_types),
        "largestShardBytes": biggest,
    }
    _write_json(out_dir / "index.json", index)
    return index
