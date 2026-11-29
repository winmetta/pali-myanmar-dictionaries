#!/usr/bin/env bash
# Download and verify a public GitHub Release of winmetta/pali-myanmar-dictionaries.
set -euo pipefail

readonly DEFAULT_REPO="winmetta/pali-myanmar-dictionaries"
readonly DEFAULT_TAG="v0.1.0"
readonly DEFAULT_OUT="dist/release"

usage() {
    cat <<'EOF'
Download and verify a pali-myanmar-dictionaries GitHub Release.

Usage:
  download-release.sh [flags]

Flags:
  -t, --tag TAG       Release tag to download (default: v0.1.0)
  -o, --out DIR       Destination directory (default: dist/release)
  -a, --asset NAME    Specific asset to fetch (default: pali-myanmar-master-pd.db.zst)
  -d, --decompress    Decompress downloaded .zst archive with zstd
  -h, --help          Show this help message

Examples:
  $ ./scripts/download-release.sh --tag v0.1.0 --decompress
  $ ./scripts/download-release.sh --asset pali-myanmar-master.db.zst -o /tmp/dicts
EOF
}

require_cmd() {
    local cmd="$1"
    if ! command -v "${cmd}" >/dev/null 2>&1; then
        printf 'Missing required command: %s\n' "${cmd}" >&2
        exit 1
    fi
}

verify_sha256() {
    local dir="$1"
    local file="$2"
    local sums="${dir}/SHA256SUMS"
    if command -v sha256sum >/dev/null 2>&1; then
        (cd "${dir}" && grep "  ${file}\$" "${sums}" | sha256sum -c -)
    else
        (cd "${dir}" && grep "  ${file}\$" "${sums}" | shasum -a 256 -c -)
    fi
}

download_file() {
    local url="$1"
    local dest="$2"
    curl -fsSL -o "${dest}" "${url}"
}

main() {
    local tag="${DEFAULT_TAG}"
    local out_dir="${DEFAULT_OUT}"
    local asset="pali-myanmar-master-pd.db.zst"
    local decompress="false"

    while [[ $# -gt 0 ]]; do
        case "$1" in
        -t | --tag)
            tag="$2"
            shift 2
            ;;
        -o | --out)
            out_dir="$2"
            shift 2
            ;;
        -a | --asset)
            asset="$2"
            shift 2
            ;;
        -d | --decompress)
            decompress="true"
            shift
            ;;
        -h | --help)
            usage
            exit 0
            ;;
        *)
            printf 'Unknown option: %s\n' "$1" >&2
            usage >&2
            exit 2
            ;;
        esac
    done

    require_cmd curl
    mkdir -p "${out_dir}"
    local base_url="https://github.com/${DEFAULT_REPO}/releases/download/${tag}"

    download_file "${base_url}/SHA256SUMS" "${out_dir}/SHA256SUMS"
    download_file "${base_url}/manifest.json" "${out_dir}/manifest.json"
    download_file "${base_url}/${asset}" "${out_dir}/${asset}"

    verify_sha256 "${out_dir}" "manifest.json"
    verify_sha256 "${out_dir}" "${asset}"

    if [[ "${decompress}" == "true" ]]; then
        require_cmd zstd
        zstd -d -f -q "${out_dir}/${asset}"
    fi
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    main "$@"
fi
