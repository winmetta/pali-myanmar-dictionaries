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
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    source_dbs = list(DEFAULT_SOURCE_DBS)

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
