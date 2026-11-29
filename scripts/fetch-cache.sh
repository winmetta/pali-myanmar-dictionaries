#!/usr/bin/env bash
# Re-populate missing raw upstream files in .cache/pali-dictionary/ and verify checksums.
set -euo pipefail

readonly DEFAULT_CACHE_DIR=".cache/pali-dictionary"
readonly GDRIVE_TIPITAKA_ID="1IfRijqiHclD0rS6KU31R3LGITMZc9vQp"
readonly GDRIVE_TPR_ID="14UPRD5i01J6FdaXQiJ9DjTgvjwyIsfwg"

usage() {
    cat <<'EOF'
Download missing raw upstream files into .cache/pali-dictionary/ and verify checksums.

Usage:
  fetch-cache.sh [flags]

Flags:
  -d, --cache-dir DIR   Target cache directory (default: .cache/pali-dictionary)
  -s, --skip-verify     Skip running scripts/verify-cache.py after downloading
  -h, --help            Show this help message

Examples:
  $ ./scripts/fetch-cache.sh
  $ ./scripts/fetch-cache.sh --cache-dir .cache/pali-dictionary --skip-verify
EOF
}

require_cmd() {
    local cmd="$1"
    if ! command -v "${cmd}" >/dev/null 2>&1; then
        printf 'Missing required command: %s\n' "${cmd}" >&2
        exit 1
    fi
}

fetch_if_missing() {
    local dest="$1"
    local url="$2"
    if [[ -f "${dest}" ]]; then
        return 0
    fi
    mkdir -p "$(dirname "${dest}")"
    printf 'Downloading %s\n' "${dest}"
    curl -fsSL -o "${dest}" "${url}"
}

fetch_pndaza_github() {
    local base="$1"
    fetch_if_missing "${base}/pndaza/abidan_new.db" \
        "https://raw.githubusercontent.com/pndaza/tipitaka_abidan_cross_platform/master/assets/database/tipitaka_abidan.db"
    fetch_if_missing "${base}/pndaza/tupya.db" \
        "https://raw.githubusercontent.com/pndaza/tupya-abidan/master/assets/database/tupya.db"
    fetch_if_missing "${base}/pndaza/sarupa.db" \
        "https://raw.githubusercontent.com/pndaza/pitaka-sarupa/master/assets/database/pitaka_sarupa.db"
    fetch_if_missing "${base}/pndaza/vatthuguide.db" \
        "https://raw.githubusercontent.com/pndaza/Vatthu_Guide/master/assets/database/vatthuguide.db"
    fetch_if_missing "${base}/pndaza/pitakaguide.db" \
        "https://raw.githubusercontent.com/pndaza/Pitaka_Guide/master/assets/database/pitakaguide.db"
    fetch_if_missing "${base}/pndaza/pitaka_guide_topic.csv" \
        "https://raw.githubusercontent.com/pndaza/pitaka_guide_cross_platform/master/assets/database/pitaka_guide_topic.csv"
    fetch_if_missing "${base}/pndaza/pitaka_guide_category.csv" \
        "https://raw.githubusercontent.com/pndaza/pitaka_guide_cross_platform/master/assets/database/pitaka_guide_category.csv"
    fetch_if_missing "${base}/pndaza/mep.db" \
        "https://raw.githubusercontent.com/pndaza/mep_dictionary/master/assets/database/mep.db"
    fetch_if_missing "${base}/tipitaka-app/my-android.db" \
        "https://raw.githubusercontent.com/pndaza/tipitaka.app/master/static/dicts/my-android.db"
    fetch_if_missing "${base}/tipitaka-app/my-u-hoke-sein.db" \
        "https://raw.githubusercontent.com/pndaza/tipitaka.app/master/static/dicts/my-u-hoke-sein.db"
}

fetch_palinlp2() {
    local base="$1"
    local file
    for file in fullGrammar5.xml indeclinables.xml irregularNoun.txt irregularNumerals.txt \
        irregularVerbBases.txt sandhiMerge.in sandhiSplit.in; do
        fetch_if_missing "${base}/pndaza/palinlp2/${file}" \
            "https://raw.githubusercontent.com/pndaza/PaliNLP2/master/${file}"
    done
}

fetch_bthar() {
    local base="$1"
    local bthar_raw="https://raw.githubusercontent.com/bthar-mx/tipitaka-abhidhana/main"
    local book
    fetch_if_missing "${base}/bthar-mx/LICENSE" "${bthar_raw}/LICENSE"
    fetch_if_missing "${base}/bthar-mx/LICENSE-DATA.md" "${bthar_raw}/LICENSE-DATA.md"
    for book in 01 02 03 4a 4b 4c 05 06 07 08 09 10 11 12 13 14 14b 14c \
        15 16 17 18 19 20 21 22 23 24 25; do
        fetch_if_missing "${base}/bthar-mx/ocr/${book}/articles.jsonl" \
            "${bthar_raw}/ocr/${book}/articles.jsonl"
    done
}

fetch_other_raw() {
    local base="$1"
    fetch_if_missing "${base}/freococo/pali-words-myanmar-script.jsonl" \
        "https://huggingface.co/datasets/freococo/pali-words-myanmar-script/resolve/main/pali-words-myanmar-script.jsonl"
    fetch_if_missing "${base}/tipitaka-pali-projector/pm3_Pali_Myanmar_Dictionary_@U_Hau_Sein_2018.js" \
        "https://raw.githubusercontent.com/bksubhuti/Tipitaka-Pali-Projector/master/tipitaka_projector_data/dictionary/pm3_Pali_Myanmar_Dictionary_@U_Hau_Sein_2018.js"
}

fetch_gdrive_archives() {
    local base="$1"
    local tmp_zip
    if [[ ! -f "${base}/pndaza/tipitaka_pali.db" ]]; then
        require_cmd unzip
        mkdir -p "${base}/pndaza"
        tmp_zip="$(mktemp)"
        curl -fsSL -o "${tmp_zip}" \
            "https://drive.google.com/uc?export=download&id=${GDRIVE_TIPITAKA_ID}"
        unzip -oj "${tmp_zip}" "*tipitaka_pali.db" -d "${base}/pndaza"
        rm -f "${tmp_zip}"
    fi

    if [[ ! -f "${base}/tipitaka-pali-reader/tipitaka_pali.db" ]]; then
        local seven_zip=""
        if command -v 7zz >/dev/null 2>&1; then
            seven_zip="7zz"
        elif command -v 7z >/dev/null 2>&1; then
            seven_zip="7z"
        else
            printf 'Missing 7z/7zz to extract tipitaka-pali-reader/tipitaka_pali.db\n' >&2
            exit 1
        fi
        mkdir -p "${base}/tipitaka-pali-reader"
        local tmp_7z
        tmp_7z="$(mktemp)"
        curl -fsSL -o "${tmp_7z}" \
            "https://drive.google.com/uc?export=download&id=${GDRIVE_TPR_ID}"
        "${seven_zip}" e -y "-o${base}/tipitaka-pali-reader" "${tmp_7z}" "tipitaka_pali.db"
        rm -f "${tmp_7z}"
    fi
}

main() {
    local cache_dir="${DEFAULT_CACHE_DIR}"
    local skip_verify="false"

    while [[ $# -gt 0 ]]; do
        case "$1" in
        -d | --cache-dir)
            cache_dir="$2"
            shift 2
            ;;
        -s | --skip-verify)
            skip_verify="true"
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
    fetch_pndaza_github "${cache_dir}"
    fetch_palinlp2 "${cache_dir}"
    fetch_bthar "${cache_dir}"
    fetch_other_raw "${cache_dir}"
    fetch_gdrive_archives "${cache_dir}"

    if [[ "${skip_verify}" != "true" ]]; then
        require_cmd python3
        python3 scripts/verify-cache.py --cache-dir "${cache_dir}"
    fi
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    main "$@"
fi
