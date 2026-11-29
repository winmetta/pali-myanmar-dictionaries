#!/usr/bin/env python3
"""Add or refresh the `meta` table (key and schema versions) in already-built databases."""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pali_myanmar_dicts.schema import stamp_meta  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("databases", nargs="+", type=Path)
    for path in parser.parse_args().databases:
        conn = sqlite3.connect(path)
        try:
            stamp_meta(conn)
        finally:
            conn.close()
        print(f"stamped {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
