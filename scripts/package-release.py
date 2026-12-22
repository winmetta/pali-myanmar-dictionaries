#!/usr/bin/env python3
"""Package compiled Stage 2–6 datasets with `zstd -19`, `SHA256SUMS`, and `manifest.json`."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pali_myanmar_dicts.release_notes import write_notes  # noqa: E402
from pali_myanmar_dicts.schema import (  # noqa: E402
    HEADWORD_KEY_VERSION,
    SCHEMA_VERSION,
    stamp_meta,
)
from pali_myanmar_dicts.shards import build_shards  # noqa: E402

SHARDS_ARCHIVE = "pali-lookup-shards.tar"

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


@dataclass(frozen=True)
class ReleaseExtras:
    """Files published beside the datasets: the `npm pack` tarball and the lookup shards."""

    pali_text_tarball: Path | None = None
    shards_dir: Path | None = None


def _git_commit(repo_root: Path) -> str | None:
    result = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() or None if result.returncode == 0 else None


def _integrity(path: Path) -> str:
    """The npm `integrity` value (sha512, base64) a consumer's lockfile pins."""
    digest = hashlib.sha512(path.read_bytes()).digest()
    return "sha512-" + base64.b64encode(digest).decode("ascii")


def _already_stamped(conn: sqlite3.Connection) -> bool:
    try:
        rows = dict(conn.execute("SELECT key, value FROM meta"))
    except sqlite3.OperationalError:
        return False
    return rows.get("headword_key_version") == str(HEADWORD_KEY_VERSION) and rows.get(
        "schema_version"
    ) == str(SCHEMA_VERSION)


def _stamp(db_path: Path) -> None:
    """Stamp the versions, but never rewrite a file that already has them.

    Even an identical write changes SQLite's file header, so re-stamping on every run made the
    compressed size and checksum differ between two builds of the same data.
    """
    with closing(sqlite3.connect(db_path)) as conn:
        if not _already_stamped(conn):
            stamp_meta(conn)


def _tar_shards(shards_dir: Path, destination: Path) -> Path:
    archive = destination / SHARDS_ARCHIVE
    with tarfile.open(archive, "w") as tar:
        for path in sorted(shards_dir.rglob("*")):
            if path.is_file():
                tar.add(path, arcname=str(path.relative_to(shards_dir)), recursive=False)
    return archive


def _compress(src: Path, output_dir: Path) -> dict[str, object]:
    zst_path = output_dir / f"{src.name}.zst"
    subprocess.run(["zstd", "-19", "--force", "-q", "-o", str(zst_path), str(src)], check=True)
    info: dict[str, object] = {
        "raw_bytes": src.stat().st_size,
        "raw_sha256": _sha256(src),
        "zst_bytes": zst_path.stat().st_size,
        "zst_sha256": _sha256(zst_path),
    }
    if src.suffix == ".db":
        info.update(_db_stats(src))
    return info


def _pali_text_manifest(
    repo_root: Path, tarball: Path | None, output_dir: Path
) -> dict[str, object]:
    package = json.loads((repo_root / "packages/pali-text/package.json").read_text("utf-8"))
    meta: dict[str, object] = {
        "version": package["version"],
        "headword_key_version": HEADWORD_KEY_VERSION,
        "git_commit": _git_commit(repo_root),
    }
    if tarball is not None:
        shutil.copy2(tarball, output_dir / tarball.name)
        meta.update(
            {
                "tarball": tarball.name,
                "tarball_sha256": _sha256(tarball),
                "integrity": _integrity(tarball),
            }
        )
    return meta


def package_release(
    *,
    artifacts: list[Path],
    output_dir: Path,
    version_tag: str,
    repo_root: Path,
    extras: ReleaseExtras | None = None,
) -> dict[str, object]:
    """Compress artifacts with `zstd -19` and write `manifest.json` and `SHA256SUMS`."""
    extras = extras or ReleaseExtras()
    output_dir.mkdir(parents=True, exist_ok=True)
    assets: dict[str, dict[str, object]] = {}
    checksum_lines: list[str] = []

    sources = list(artifacts)
    with tempfile.TemporaryDirectory() as scratch:
        if extras.shards_dir is not None:
            sources.append(_tar_shards(extras.shards_dir, Path(scratch)))
        for src in sources:
            if not src.is_file():
                raise FileNotFoundError(f"Missing release artifact: {src}")
            if src.suffix == ".db":
                _stamp(src)
            info = _compress(src, output_dir)
            assets[f"{src.name}.zst"] = info
            checksum_lines.append(f"{info['zst_sha256']}  {src.name}.zst")
        if extras.shards_dir is not None:
            index = json.loads((extras.shards_dir / "index.json").read_text("utf-8"))
            assets[f"{SHARDS_ARCHIVE}.zst"].update(
                {
                    "shards": index["shards"],
                    "entries": index["entries"],
                    "headwords": index["headwords"],
                }
            )

    pali_text_meta = _pali_text_manifest(repo_root, extras.pali_text_tarball, output_dir)
    if extras.pali_text_tarball is not None:
        checksum_lines.append(f"{pali_text_meta['tarball_sha256']}  {pali_text_meta['tarball']}")

    manifest = {
        "release": version_tag,
        "headword_key_version": HEADWORD_KEY_VERSION,
        "schema_version": SCHEMA_VERSION,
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


def _pack_pali_text(repo_root: Path, destination: Path) -> Path:
    """Build the package and write its `npm pack` tarball into `destination`."""
    result = subprocess.run(
        [
            "npm",
            "pack",
            "-w",
            "@winmetta/pali-text",
            "--pack-destination",
            str(destination),
            "--json",
        ],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
    )
    return destination / json.loads(result.stdout)[0]["filename"]


def resolve_artifacts(
    defaults: tuple[Path, ...], source_dirs: list[Path], repo_root: Path
) -> list[Path]:
    """Return each default artifact path, replaced by a same-named file in a source dir."""
    resolved = []
    for default in defaults:
        chosen = repo_root / default
        for folder in source_dirs:
            if (repo_root / folder / default.name).is_file():
                chosen = repo_root / folder / default.name
        resolved.append(chosen)
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", default="v0.2.0")
    parser.add_argument("--output-dir", type=Path, default=Path("dist/release-v0.2.0"))
    parser.add_argument(
        "--shards-from",
        type=Path,
        default=Path("dist/stage6-v1/pali-myanmar-master.db"),
        help="master database the lookup shards are built from",
    )
    parser.add_argument(
        "--source-dir",
        type=Path,
        action="append",
        default=[],
        help="Take an artifact from this folder instead of its default folder when a file of "
        "the same name is there (repeatable; the last folder wins). The lookup shards are "
        "built from the master database found this way.",
    )
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    artifacts = resolve_artifacts(DEFAULT_ARTIFACTS, args.source_dir, repo_root)
    shards_from = resolve_artifacts((args.shards_from,), args.source_dir, repo_root)[0]
    for artifact in artifacts:
        if artifact.suffix == ".db" and artifact.is_file():
            _stamp(artifact)  # shards require the key version in the database
    with tempfile.TemporaryDirectory() as scratch:
        tarball = _pack_pali_text(repo_root, Path(scratch))
        shards_dir = Path(scratch) / "shards"
        build_shards(shards_from, shards_dir)
        manifest = package_release(
            artifacts=artifacts,
            output_dir=args.output_dir,
            version_tag=args.tag,
            repo_root=repo_root,
            extras=ReleaseExtras(pali_text_tarball=tarball, shards_dir=shards_dir),
        )
    print(f"Packaged {len(manifest['assets'])} assets into {args.output_dir}")
    try:
        print(f"Wrote {write_notes(args.output_dir, repo_root)}")
    except ValueError as error:
        print(
            f"error: {error}\nFix the docs, then run scripts/release-notes.py {args.output_dir}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
