#!/usr/bin/env python3
"""Write or check `schemas/headword-key-vectors.json`, the headword key's golden vectors.

The Python `to_headword_norm` is the oracle. The TypeScript package and the platform's tests read
the same file, so the key cannot drift between them. Run with `--check` in CI.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from pali_myanmar_dicts.normalize import to_headword_norm  # noqa: E402
from pali_myanmar_dicts.schema import HEADWORD_KEY_VERSION  # noqa: E402

VECTORS_PATH = REPO_ROOT / "schemas" / "headword-key-vectors.json"

# Spelling variants that must collide (the first of each pair is a printed form).
INPUTS = [
    "ဓမ္မ",
    "ဓမမ",
    "ဓမ္မာ",
    "ပဉှ",
    "ပဉဟ",
    "စက္ကသမာရူဠှ",
    "စကကသမာရူဠဟ",
    "သင်္ဃ",
    "သံဃ",
    "ဥပ္ပါဒ",
    "ဉပ္ပါဒ",
    "သဿတ",
    "သသသတ",
    "ဒုဿ",
    "ဒုသသ",
    "ဗုဒ္ဓ",
    "ဗုဒ္ဓါ",
    "ကမ္မဋ္ဌာန",
    "သင်္ခါရ",
    "သင်္ခါရာ",
    "ပညာ",
    "ပညါ",
    "အနု-ဒဿေတိ",
    "ဥဿေတိ",
    "ပရိတဿေယျ",
    "ဒုဿေယျုံ",
    "နိဿေဏိမဇ္ဈ",
    "ဝဿေတွာ",
    "အဿေရီ",
    "ဥဿေဓေတိ",
    "ဒဿေယျာထ",
    "လက်ဉီး",
    "လက်ဦး",
    "ဉပေက္ခာ",
    "ဥပေက္ခာ",
    "ကြောင်း",
    "ကျွန်ုပ်",
    "မြန်မာ",
    " ဓမ္မ ",
    "ဓမ္မ။",
    "၁ဓမ္မ",
    # From the winmetta-platform vectors.
    "ဥပ္ပာဒ",
    "ဥာဏ",
    "ဉာဏ",
    "ဉေယျ",
    "ဣနြ္ဒိယ",
    "ပိနဲ္န",
    "မင်္ဂလာ",
    "ဗုဒ္ဓ ၁၂၃",
    "ဓမ္မ-ပဒ",
    "သတ္တ",
    "ပါဠိ",
    "ပါဋိ",
    "သီလ",
    "သမာဓိ",
    "နိဗ္ဗာန",
    "ဘာဝနာ",
    "ကမ္မ",
    "ပဉ္စ",
    "ဒုက္ခ",
    "အနိစ္စ",
    "  ဓမ္မ  ",
    "ဓမ္မ​ပဒ",
    "ဥ",
    "ဉ",
    "ဦး",
    "ဉီး",
]


def build() -> dict[str, object]:
    return {
        "keyVersion": HEADWORD_KEY_VERSION,
        "vectors": [{"input": text, "key": to_headword_norm(text)} for text in INPUTS],
    }


def render(data: dict[str, object]) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the file is out of date")
    args = parser.parse_args()
    text = render(build())
    if args.check:
        if not VECTORS_PATH.is_file() or VECTORS_PATH.read_text(encoding="utf-8") != text:
            print(f"{VECTORS_PATH} is out of date; run scripts/gen-key-vectors.py", file=sys.stderr)
            return 1
        return 0
    VECTORS_PATH.write_text(text, encoding="utf-8")
    print(f"Wrote {len(INPUTS)} vectors to {VECTORS_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
