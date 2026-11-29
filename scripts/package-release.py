#!/usr/bin/env python3
"""Package compiled Stage 2–6 datasets with `zstd -19`, `SHA256SUMS`, and `manifest.json`."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path

DEFAULT_ARTIFACTS = (
    Path("dist/stage2-release-v1/u-hoke-sein.db"),
    Path("dist/stage2-release-v1/u-hoke-sein.jsonl"),
    Path("dist/stage2-release-v1/dhatuattha-pankone.db"),
    Path("dist/stage2-release-v1/dhatuattha-pankone.jsonl"),
    Path("dist/stage2-release-v1/pali-dhatu-abhidhana.db"),
    Path("dist/stage2-release-v1/pali-dhatu-abhidhana.jsonl"),
    Path("dist/stage3-v1/pali-abhidhana-chok.db"),
    Path("dist/stage3-v1/pali-abhidhana-chok.jsonl"),
    Path("dist/stage3-v1/visuddharama-abhidhana.db"),
    Path("dist/stage3-v1/visuddharama-abhidhana.jsonl"),
    Path("dist/stage4-v1/tipitaka-abhidhana.db"),
    Path("dist/stage4-v1/tipitaka-abhidhana.jsonl"),
    Path("dist/stage4-v1/tipitaka-abhidhana-proofed.db"),
    Path("dist/stage4-v1/tipitaka-abhidhana-proofed.jsonl"),
    Path("dist/stage5-v1/sutethana-thayokpya.db"),
    Path("dist/stage5-v1/sutethana-thayokpya.jsonl"),
    Path("dist/stage5-v1/pitaka-thayokson.db"),
    Path("dist/stage5-v1/pitaka-thayokson.jsonl"),
    Path("dist/stage5-v1/pitaka-vatthu-lamnyun.db"),
    Path("dist/stage5-v1/pitaka-vatthu-lamnyun.jsonl"),
    Path("dist/stage5-v1/pitaka-lamnyun.db"),
    Path("dist/stage5-v1/pitaka-lamnyun.jsonl"),
    Path("dist/stage5-v1/u-hoke-sein-mep.db"),
    Path("dist/stage5-v1/u-hoke-sein-mep.jsonl"),
    Path("dist/stage6-v1/pali-myanmar-master.db"),
    Path("dist/stage6-v1/pali-myanmar-master-pd.db"),
)


def _sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _db_stats(db_path: Path) -> dict[str, object]:
    with closing(sqlite3.connect(f"file:{db_path.resolve()}?mode=ro", uri=True)) as conn:
        entries, headwords = conn.execute(
            "SELECT count(*), count(DISTINCT headword) FROM entries"
        ).fetchone()
        licenses = sorted(
            r[0] for r in conn.execute("SELECT DISTINCT license_id FROM entries").fetchall()
        )
        return {"entries": entries, "headwords": headwords, "licenses": licenses}


def package_release(
    *,
    artifacts: list[Path],
    output_dir: Path,
    version_tag: str,
    repo_root: Path,
) -> dict[str, object]:
    """Compress artifacts with `zstd -19` and write `manifest.json` and `SHA256SUMS`."""
    output_dir.mkdir(parents=True, exist_ok=True)
    pali_text_pkg = repo_root / "packages/pali-text/package.json"
    pali_text_dist = repo_root / "packages/pali-text/dist/index.js"
    pali_text_meta = {
        "version": json.loads(pali_text_pkg.read_text(encoding="utf-8"))["version"],
        "compiled_sha256": _sha256(pali_text_dist) if pali_text_dist.is_file() else None,
    }

    assets: dict[str, dict[str, object]] = {}
    checksum_lines: list[str] = []

    for src in artifacts:
        if not src.is_file():
            raise FileNotFoundError(f"Missing release artifact: {src}")
        zst_name = f"{src.name}.zst"
        zst_path = output_dir / zst_name
        subprocess.run(
            ["zstd", "-19", "--force", "-q", "-o", str(zst_path), str(src)],
            check=True,
        )
        zst_hash = _sha256(zst_path)
        info: dict[str, object] = {
            "raw_bytes": src.stat().st_size,
            "raw_sha256": _sha256(src),
            "zst_bytes": zst_path.stat().st_size,
            "zst_sha256": zst_hash,
        }
        if src.suffix == ".db":
            info.update(_db_stats(src))
        assets[zst_name] = info
        checksum_lines.append(f"{zst_hash}  {zst_name}")

    manifest = {
        "release": version_tag,
        "pali_text": pali_text_meta,
        "assets": assets,
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    checksum_lines.append(f"{_sha256(manifest_path)}  manifest.json")
    checksum_lines.sort(key=lambda line: line.split("  ", 1)[1])
    (output_dir / "SHA256SUMS").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", default="v0.1.0")
    parser.add_argument("--output-dir", type=Path, default=Path("dist/release-v0.1.0"))
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    manifest = package_release(
        artifacts=[repo_root / p for p in DEFAULT_ARTIFACTS],
        output_dir=args.output_dir,
        version_tag=args.tag,
        repo_root=repo_root,
    )
    print(f"Packaged {len(manifest['assets'])} assets into {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
