#!/usr/bin/env bash
# Publish a packaged release directory to GitHub with the generated RELEASE_NOTES.md.
# This is the only way releases are published, so the notes always carry the master-database
# comparison, the licences and the key version (see AGENTS.md, "Releases").
set -euo pipefail

readonly REPO="winmetta/pali-myanmar-dictionaries"

usage() {
    cat <<'USAGE'
Usage: publish-release.sh [--draft] <release-dir>

Verifies SHA256SUMS, regenerates RELEASE_NOTES.md from manifest.json and the current docs (failing
if they are out of date), then creates the GitHub Release named
in its manifest.json with every file in the directory attached. Use --draft to review it first.
USAGE
}

require_files() {
    local dir="$1" file
    for file in manifest.json SHA256SUMS; do
        if [ ! -f "${dir}/${file}" ]; then
            printf 'Missing %s in %s (run scripts/package-release.py first)\n' "${file}" "${dir}" >&2
            return 1
        fi
    done
}

verify_checksums() {
    local dir="$1"
    (cd "${dir}" && if command -v sha256sum >/dev/null 2>&1; then sha256sum -c SHA256SUMS; else shasum -a 256 -c SHA256SUMS; fi)
}

release_tag() {
    python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["release"])' "$1/manifest.json"
}

main() {
    local draft=() dir=""
    while [ "$#" -gt 0 ]; do
        case "$1" in
        --draft) draft=(--draft) ;;
        -h | --help)
            usage
            return 0
            ;;
        *) dir="$1" ;;
        esac
        shift
    done
    if [ -z "${dir}" ]; then
        usage >&2
        return 1
    fi
    require_files "${dir}"
    verify_checksums "${dir}" >/dev/null
    # Rebuild the notes from the manifest and the current docs: a stale file is never published.
    python3 "$(dirname "${BASH_SOURCE[0]}")/release-notes.py" "${dir}" >/dev/null
    local tag
    tag="$(release_tag "${dir}")"
    for heading in "## What to download" "## Master databases: which one to download" "## Licences and attribution" "## Key version and package"; do
        grep -qF "${heading}" "${dir}/RELEASE_NOTES.md" || {
            printf 'RELEASE_NOTES.md lacks "%s"\n' "${heading}" >&2
            return 1
        }
    done
    printf 'Creating release %s from %s\n' "${tag}" "${dir}"
    local files=()
    while IFS= read -r file; do files+=("${file}"); done < <(find "${dir}" -maxdepth 1 -type f ! -name RELEASE_NOTES.md | sort)
    gh release create "${tag}" --repo "${REPO}" --title "${tag}" --notes-file "${dir}/RELEASE_NOTES.md" \
        "${draft[@]+"${draft[@]}"}" "${files[@]}"
}

main "$@"
