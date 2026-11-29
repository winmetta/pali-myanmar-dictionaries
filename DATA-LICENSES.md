# Data Licenses, Formats & Provenance

Repository build scripts, schemas, and `@winmetta/pali-text` code are licensed under the **MIT License** ([LICENSE](LICENSE)).

## Release Assets & Formats

- **`.db.zst` / `.jsonl.zst`:** Zstandard-compressed (`zstd -19`) release files. Download with `./scripts/download-release.sh` or `curl`, verify against `SHA256SUMS`, and decompress with `zstd -d <file>.zst`.
- **`.db` (SQLite + FTS5):** Ready-to-query databases for apps and fast (`< 1 ms`) lookups (`pali-myanmar-master-pd.db` for `winmetta-pd-decision` & `CC0-1.0` only — `387,137` entries; `pali-myanmar-master.db` to also include `+39,243` `CC-BY-SA-4.0` OCR gap-fills for `tipitaka-abhidhana` — `426,380` entries). See [Master Databases: `pali-myanmar-master-pd.db` vs. `pali-myanmar-master.db`](https://github.com/winmetta/pali-myanmar-dictionaries/blob/main/docs/master-databases.md) for the full comparison and 29-volume coverage breakdown (`14c`, `20`, `21`, `24`, `25`, `4c`, `14b`).
- **`.jsonl` (UTF-8 JSON Lines):** One JSON object per entry with expanded `senses`, `citations`, and `extra` fields for Python/Rust/Go/JS pipelines and custom imports.
- **`pali-lookup-shards.tar.zst`:** The full master database (`pali-myanmar-master.db`, so it includes the `CC-BY-SA-4.0` OCR rows and carries their attribution in `sources.json`) split by the loose headword key into small JSON files for CDN lookups in a browser, without a server. See [docs/shards.md](docs/shards.md).
- **`winmetta-pali-text-<version>.tgz`:** The `@winmetta/pali-text` package (`npm pack`), MIT licensed, with the same `HEADWORD_KEY_VERSION` as the databases' `meta` table. Its integrity hash is in `manifest.json`; pin it in a lockfile by its release URL.
- **`Source code (zip)` / `Source code (tar.gz)`:** GitHub's automatic archive of the **Git repository** (scripts, schemas, tests, and docs only — **no** compiled `.db` or `.jsonl` dictionary data).

Compiled dictionary datasets in GitHub Releases carry the upstream data licenses and attributions below:

The `pndaza` repositories and Google Drive exports carry no `LICENSE` file and are treated as public domain (`winmetta-pd-decision`), based on the understanding that in the Theravāda tradition, monks and the Sangha are viewed as custodians preserving the Dhamma rather than "owners" selling intellectual property, while crediting `pndaza` and the original monastic/scholarly authors and digitizers wherever shipped:

- `tipitaka-abhidhana-proofed` (`pndaza/tipitaka_pali.db` `book=1` + `pndaza/abidan_new.db`)
- `u-hoke-sein` (`pndaza/tipitaka_pali.db` `book=2`; unverified PM3 enrichment is omitted by default)
- `dhatuattha-pankone` (`pndaza/tipitaka_pali.db` `book=3`, with exact `my-android.db` `♦မြ` restorations)
- `pali-dhatu-abhidhana` (`pndaza/tipitaka_pali.db` `book=4`)
- `pali-abhidhana-chok` (`tipitaka-app/my-android.db` `♦ချုပ်`)
- `visuddharama-abhidhana` (`tipitaka-app/my-android.db` `♦ဝိ` + template-verified untagged segments)
- `sutethana-thayokpya` (`pndaza/tupya.db`)
- `pitaka-thayokson` (`pndaza/sarupa.db`)
- `pitaka-vatthu-lamnyun` (`pndaza/vatthuguide.db`)
- `pitaka-lamnyun` (`pndaza/pitakaguide.db` + `pitaka_guide_topic.csv`)
- `u-hoke-sein-mep` (`pndaza/mep.db` + `pndaza/tipitaka_pali.db` `book=8`)
- `pali-myanmar-master-pd.db` (`winmetta-pd-decision` & `CC0-1.0` rows only)

## 1. CC BY-SA 4.0 + Required Attribution (`bthar-mx/tipitaka-abhidhana`)

Applies to the article segmentation, field structure, and romanization added by IEBH / BTHAR for OCR gap-fills in `tipitaka-abhidhana` (volumes `14c`, `20`, `21`, `24`, `25`, and missing entries in `4c` and `14b`) and `pali-myanmar-master.db`:

> "Tipiṭaka Pāḷi-Myanmā Abhidhāna — digitised, IEBH / BTHAR, <https://github.com/bthar-mx/tipitaka-abhidhana>"

Each OCR row is explicitly tagged with `license_id = "CC-BY-SA-4.0"` and `extra.ocr_source = "bthar-mx"`.

## 2. Auxiliary Lemmatizer Data (`CC0-1.0` & Permissive)

The `pali_lemmatizer` table in `pali-myanmar-master*.db` combines:

- `freococo/pali-words-myanmar-script.jsonl` (`CC0-1.0`)
- `tipitaka-pali-reader/tipitaka_pali.db` (`dpr_stem`, `dpr_breakup`)

## 3. Excluded Sources

- **`digitalpalidictionary/dpd-db`:** Non-commercial license (`dpdict.net`); strictly excluded from all releases.
- **`bksubhuti/Tipitaka-Pali-Projector` (`pm3`):** Upstream reuse rights are unverified; omitted from default `u-hoke-sein` and master releases.
