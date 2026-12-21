#!/usr/bin/env python3
"""Compile Stage 6 master SQLite databases (`pali-myanmar-master*.db`)."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pali_myanmar_dicts.stage6 import compile_master_db  # noqa: E402

DEFAULT_SOURCE_DBS = (
    Path("dist/stage2-release-v1/u-hoke-sein.db"),
    Path("dist/stage2-release-v1/dhatuattha-pankone.db"),
    Path("dist/stage2-release-v1/pali-dhatu-abhidhana.db"),
    Path("dist/stage3-v1/pali-abhidhana-chok.db"),
    Path("dist/stage3-v1/visuddharama-abhidhana.db"),
    Path("dist/stage4-v1/tipitaka-abhidhana.db"),
    Path("dist/stage5-v1/sutethana-thayokpya.db"),
    Path("dist/stage5-v1/pitaka-thayokson.db"),
    Path("dist/stage5-v1/pitaka-vatthu-lamnyun.db"),
    Path("dist/stage5-v1/pitaka-lamnyun.db"),
    Path("dist/stage5-v1/u-hoke-sein-mep.db"),
)


def resolve_source_dbs(defaults: tuple[Path, ...], source_dirs: list[Path]) -> list[Path]:
    """Return the default source databases, each replaced by a same-named file in a source dir."""
    resolved = []
    for default in defaults:
        chosen = default
        for folder in source_dirs:
            if (folder / default.name).is_file():
                chosen = folder / default.name
        resolved.append(chosen)
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("dist/stage6"))
    parser.add_argument(
        "--tpr-db",
        type=Path,
        default=Path(".cache/pali-dictionary/tipitaka-pali-reader/tipitaka_pali.db"),
    )
    parser.add_argument(
        "--freococo-jsonl",
        type=Path,
        default=Path(".cache/pali-dictionary/freococo/pali-words-myanmar-script.jsonl"),
    )
    parser.add_argument(
        "--variant",
        choices=("all", "pd", "both"),
        default="both",
        help="Which master variant(s) to build",
    )
    parser.add_argument(
        "--source-dir",
        type=Path,
        action="append",
        default=[],
        help="Take a source database from this folder instead of its default folder when a "
        "file of the same name is there (repeatable; the last folder wins). Used to rebuild "
        "the master databases from one rebuilt source without overwriting the other builds.",
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    source_dbs = resolve_source_dbs(DEFAULT_SOURCE_DBS, args.source_dir)

    if args.variant in ("all", "both"):
        res = compile_master_db(
            source_dbs=source_dbs,
            output_path=args.output_dir / "pali-myanmar-master.db",
            tpr_db=args.tpr_db,
            freococo_jsonl=args.freococo_jsonl,
            pd_only=False,
        )
        print(f"pali-myanmar-master.db: {res}")
    if args.variant in ("pd", "both"):
        res_pd = compile_master_db(
            source_dbs=source_dbs,
            output_path=args.output_dir / "pali-myanmar-master-pd.db",
            tpr_db=args.tpr_db,
            freococo_jsonl=args.freococo_jsonl,
            pd_only=True,
        )
        print(f"pali-myanmar-master-pd.db: {res_pd}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
