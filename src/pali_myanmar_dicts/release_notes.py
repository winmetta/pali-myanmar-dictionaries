"""Release notes built from the repo's docs and the real manifest, checked to be current.

Every release must carry the master-database comparison, the licence and attribution text, the key
version and the asset list. The notes are generated, never typed by hand: `package-release.py`
writes `RELEASE_NOTES.md` and refuses to finish if the docs quote numbers that differ from the
data. `scripts/publish-release.sh` publishes that file.
"""

from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath

REPO_URL = "https://github.com/winmetta/pali-myanmar-dictionaries"
MASTER_DOC = Path("docs/master-databases.md")
LICENSES_DOC = Path("DATA-LICENSES.md")
PD_MASTER = "pali-myanmar-master-pd.db.zst"
FULL_MASTER = "pali-myanmar-master.db.zst"
SHARDS = "pali-lookup-shards.tar.zst"

# The headings every release's notes must contain. A test pins this list.
REQUIRED_HEADINGS = (
    "## What to download",
    "## Assets",
    "## Master databases: which one to download",
    "## Licences and attribution",
    "## Key version and package",
    "## Verify your download",
)

Manifest = dict[str, object]


def _n(value: object) -> str:
    return f"{int(value):,}"  # type: ignore[call-overload]


def expected_facts(manifest: Manifest) -> dict[str, str]:
    """Numbers the master-databases doc must quote, formatted as the doc writes them."""
    assets: dict[str, dict[str, object]] = manifest["assets"]  # type: ignore[assignment]
    pd, full = assets[PD_MASTER], assets[FULL_MASTER]
    return {
        "entries in the public-domain master": _n(pd["entries"]),
        "entries in the full master": _n(full["entries"]),
        "OCR rows added by the full master": _n(int(full["entries"]) - int(pd["entries"])),  # type: ignore[call-overload]
        "compressed size of the public-domain master": _n(pd["zst_bytes"]),
        "compressed size of the full master": _n(full["zst_bytes"]),
        "uncompressed size of the public-domain master": _n(pd["raw_bytes"]),
        "uncompressed size of the full master": _n(full["raw_bytes"]),
    }


def _quotes(doc_text: str, value: str) -> bool:
    """Whether the doc contains the number as a whole token (not inside a longer number)."""
    return re.search(rf"(?<![\d,]){re.escape(value)}(?![\d]|,\d)", doc_text) is not None


def stale_facts(doc_text: str, manifest: Manifest, *, counts_only: bool = False) -> list[str]:
    """Descriptions of the numbers the doc does not quote (so it is out of date)."""
    return [
        f"{what}: {value}"
        for what, value in expected_facts(manifest).items()
        if not _quotes(doc_text, value) and not (counts_only and "size" in what)
    ]


def _absolute_links(text: str, source: Path, tag: str) -> str:
    """Point relative Markdown links at the files as of the release tag."""

    def fix(match: re.Match[str]) -> str:
        target = match.group(2)
        if re.match(r"(?:[a-z]+:|#|/)", target):
            return match.group(0)
        path, _, anchor = target.partition("#")
        resolved = PurePosixPath(source.parent.as_posix(), path)
        parts: list[str] = []
        for part in resolved.parts:
            if part == "..":
                if parts:
                    parts.pop()
            elif part != ".":
                parts.append(part)
        url = f"{REPO_URL}/blob/{tag}/{'/'.join(parts)}" + (f"#{anchor}" if anchor else "")
        return f"{match.group(1)}({url})"

    return re.sub(r"(\[[^\]]*\])\(([^)\s]+)\)", fix, text)


def _body(path: Path, repo_root: Path, tag: str) -> str:
    """A doc without its first H1 heading, with its links made absolute for the tag."""
    text = (repo_root / path).read_text(encoding="utf-8")
    text = re.sub(r"\A# .*\n+", "", text)
    text = re.sub(r"^(#{2,})", r"#\1", text, flags=re.MULTILINE)
    text = text.replace(f"{REPO_URL}/blob/main/", f"{REPO_URL}/blob/{tag}/")
    return _absolute_links(text, path, tag).strip()


def _assets_table(manifest: Manifest) -> str:
    assets: dict[str, dict[str, object]] = manifest["assets"]  # type: ignore[assignment]
    rows = ["| File | Size | Entries |", "| --- | ---: | ---: |"]
    for name in sorted(assets):
        info = assets[name]
        entries = _n(info["entries"]) if "entries" in info else ""
        rows.append(f"| `{name}` | {_n(info['zst_bytes'])} bytes | {entries} |")
    pali_text: dict[str, object] = manifest["pali_text"]  # type: ignore[assignment]
    if "tarball" in pali_text:
        rows.append(f"| `{pali_text['tarball']}` | | |")
    return "\n".join(rows)


def _key_section(manifest: Manifest, tag: str) -> str:
    pali_text: dict[str, object] = manifest["pali_text"]  # type: ignore[assignment]
    lines = [
        f"- **Headword key version:** `{manifest['headword_key_version']}`. Every database "
        f"records it in its `meta` table (with `schema_version`, `{manifest['schema_version']}`). "
        "A client built for another key version must stop and report it instead of silently "
        "missing entries.",
        f"- **`@winmetta/pali-text` {pali_text['version']}**"
        + (
            f", built from commit `{pali_text['git_commit']}`"
            if pali_text.get("git_commit")
            else ""
        )
        + ".",
    ]
    if "tarball" in pali_text:
        url = f"{REPO_URL}/releases/download/{tag}/{pali_text['tarball']}"
        lines.append(
            f"  - Tarball `{pali_text['tarball']}`, integrity `{pali_text['integrity']}`. "
            f"Pin it in a lockfile by its release URL, `{url}`."
        )
    lines.append(
        f"- **Lookup shards:** `{SHARDS}`, a CDN-ready split of the full master by the loose key "
        f"([format]({REPO_URL}/blob/{tag}/docs/shards.md))."
    )
    return "\n".join(lines)


def _what_to_download(manifest: Manifest) -> str:
    assets: dict[str, dict[str, object]] = manifest["assets"]  # type: ignore[assignment]
    pd, full, shards = assets[PD_MASTER], assets[FULL_MASTER], assets[SHARDS]
    pali_text: dict[str, object] = manifest["pali_text"]  # type: ignore[assignment]
    lines = [
        f"- **An app with no ShareAlike duty:** `{PD_MASTER}` ({_n(pd['entries'])} entries, "
        f"{_n(pd['zst_bytes'])} bytes). Public-domain and CC0 entries only; "
        "the lemmatizer's `dpr_*` rows have no confirmed licence (see `DATA-LICENSES.md`).",
        f"- **Full coverage of the 29-book _Tipiṭaka Abhidhāna_:** `{FULL_MASTER}` "
        f"({_n(full['entries'])} entries, {_n(full['zst_bytes'])} bytes). Adds CC BY-SA 4.0 OCR "
        "rows, so attribution and ShareAlike apply.",
        f"- **Lookup in a web page, with no server:** `{SHARDS}` "
        f"({_n(shards['zst_bytes'])} bytes). Upload the files to a CDN. From v0.3.0 it also "
        "holds the reverse dictionary (`u-hoke-sein-mep`, Burmese to English and Pāḷi), with the "
        "English in each entry's `x` field.",
    ]
    if "tarball" in pali_text:
        lines.append(
            f"- **The same text and key code in JavaScript:** `{pali_text['tarball']}` "
            "(`@winmetta/pali-text`)."
        )
    lines.append("- **One dictionary on its own:** its `<source_id>.db.zst` or `.jsonl.zst` below.")
    return "\n".join(lines)


VERIFY = """Download `SHA256SUMS` beside the files you need and check them:

```bash
shasum -a 256 -c --ignore-missing SHA256SUMS
```

Decompress with `zstd -d <file>.zst`. `manifest.json` lists every file's raw and compressed hash."""


def build_notes(manifest: Manifest, repo_root: Path, tag: str) -> str:
    """The release notes. Raises if the docs quote numbers that differ from the manifest."""
    for doc, counts_only in ((MASTER_DOC, False), (LICENSES_DOC, True)):
        text = (repo_root / doc).read_text(encoding="utf-8")
        stale = stale_facts(text, manifest, counts_only=counts_only)
        if stale:
            raise ValueError(f"{doc} is out of date for {tag}; update: " + "; ".join(stale))
    sections = [
        f"# pali-myanmar-dictionaries {tag}",
        "Open Myanmar Unicode Pāḷi–Myanmar dictionary datasets with source-book, volume and page "
        "attribution.",
        "## What to download\n\n" + _what_to_download(manifest),
        "## Assets\n\n" + _assets_table(manifest),
        "## Master databases: which one to download\n\n" + _body(MASTER_DOC, repo_root, tag),
        "## Licences and attribution\n\n" + _body(LICENSES_DOC, repo_root, tag),
        "## Key version and package\n\n" + _key_section(manifest, tag),
        "## Verify your download\n\n" + VERIFY,
    ]
    notes = "\n\n".join(sections) + "\n"
    missing = [heading for heading in REQUIRED_HEADINGS if heading not in notes]
    if missing:
        raise ValueError(f"Release notes lack required sections: {missing}")
    return notes


def write_notes(release_dir: Path, repo_root: Path) -> Path:
    """Write `RELEASE_NOTES.md` into a packaged release directory, from its `manifest.json`."""
    manifest = json.loads((release_dir / "manifest.json").read_text(encoding="utf-8"))
    path = release_dir / "RELEASE_NOTES.md"
    path.unlink(missing_ok=True)  # a failed run must never leave notes from an earlier one
    notes = build_notes(manifest, repo_root, str(manifest["release"]))
    path.write_text(notes, encoding="utf-8")
    return path
