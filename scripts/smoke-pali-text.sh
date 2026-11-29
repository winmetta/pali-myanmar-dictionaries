#!/usr/bin/env bash
# Pack @winmetta/pali-text, install the tarball into an empty project, import every public entry
# point there, and check the browser entry points stay small and free of Node APIs and Sinhala tables.
set -euo pipefail

readonly BROWSER_BUDGET_GZIP=3072  # bytes: "." (normalization and the key)
readonly TRANSLIT_BUDGET_GZIP=6144 # bytes: ".", "./translit" and the shared tables together

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "${work}"' EXIT

gzip_bytes() {
    gzip -9 -c "$@" | wc -c | tr -d ' '
}

pack_package() {
    local filename
    filename="$(cd "${root}" && npm pack -w @winmetta/pali-text --pack-destination "${work}" --json |
        node -e 'process.stdout.write(JSON.parse(require("fs").readFileSync(0, "utf8"))[0].filename)')"
    printf '%s/%s\n' "${work}" "${filename}"
}

check_browser_files() {
    local dist="$1"
    local sizes_index sizes_translit
    sizes_index="$(gzip_bytes "${dist}/index.js")"
    sizes_translit="$(gzip_bytes "${dist}/index.js" "${dist}/translit.js" "${dist}/cluster.js")"
    if [ "${sizes_index}" -gt "${BROWSER_BUDGET_GZIP}" ] || [ "${sizes_translit}" -gt "${TRANSLIT_BUDGET_GZIP}" ]; then
        printf 'Browser entry points over budget: index %s B, with translit %s B (gzip)\n' \
            "${sizes_index}" "${sizes_translit}" >&2
        return 1
    fi
    if grep -lE 'sinhala\.js|from "node:|require\(' "${dist}/index.js" "${dist}/translit.js" "${dist}/cluster.js"; then
        printf 'A browser entry point refers to Sinhala tables or a Node API\n' >&2
        return 1
    fi
}

import_entry_points() {
    local tarball="$1"
    mkdir "${work}/project"
    (
        cd "${work}/project"
        npm init -y >/dev/null
        npm install --no-audit --no-fund --ignore-scripts "${tarball}" >/dev/null
        node --input-type=module -e '
            import { HEADWORD_KEY_VERSION, toHeadwordNorm } from "@winmetta/pali-text";
            import { myanmarToIast } from "@winmetta/pali-text/translit";
            import { sinhalaToMyanmar } from "@winmetta/pali-text/sinhala";
            if (HEADWORD_KEY_VERSION !== 1) throw new Error("key version");
            if (toHeadwordNorm("ဓမ္မ") !== toHeadwordNorm("ဓမမ")) throw new Error("key");
            if (myanmarToIast("ဗုဒ္ဓ") !== "buddha") throw new Error("translit");
            if (sinhalaToMyanmar("බුද්ධ") !== "ဗုဒ္ဓ") throw new Error("sinhala");
        '
        test -f node_modules/@winmetta/pali-text/dist/index.d.ts
    )
}

main() {
    local tarball
    tarball="$(pack_package)"
    import_entry_points "${tarball}"
    check_browser_files "${work}/project/node_modules/@winmetta/pali-text/dist"
    printf 'pali-text smoke test passed (%s)\n' "$(basename "${tarball}")"
}

main "$@"
