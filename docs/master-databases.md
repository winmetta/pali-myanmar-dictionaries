# Master Databases: `pali-myanmar-master-pd.db` vs. `pali-myanmar-master.db`

Every release provides two complete SQLite + FTS5 master databases (and matching `.jsonl` exports) built from the same 11 dictionary sources, 32 `source_volumes`, and `1,354,213` `pali_lemmatizer` rows. The only difference between them is whether **CC BY-SA 4.0 OCR gap-fills** for the 29-book _Tipiṭaka Pāḷi–Myanmar Abhidhāna_ (`tipitaka-abhidhana`) are included.

## Quick Comparison

| Aspect                                      | `pali-myanmar-master-pd.db`                                                           | `pali-myanmar-master.db`                                                         |
| ------------------------------------------- | ------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| **Total entries**                           | `387,137`                                                                             | `426,380` (`+39,243` OCR rows)                                                   |
| **Compressed size (`.db.zst`)**             | `164,746,034` bytes (`~157 MiB`)                                                      | `179,057,767` bytes (`~171 MiB`)                                                 |
| **Uncompressed size (`.db`)**               | `877,142,016` bytes (`~836 MiB`)                                                      | `942,850,048` bytes (`~899 MiB`)                                                 |
| **Licenses in `entries`**                   | `winmetta-pd-decision` only                                                           | `winmetta-pd-decision` + `CC-BY-SA-4.0`                                          |
| **Auxiliary `pali_lemmatizer` rows**        | `1,354,213` (licence partly unconfirmed, see below)                                   | `1,354,213` (licence partly unconfirmed, see below)                              |
| **ShareAlike (`CC-BY-SA-4.0`) obligations** | **None**                                                                              | **Yes** — redistributing derivatives requires `CC BY-SA 4.0` + attribution       |
| **Best for**                                | Proprietary, closed-source, App Store, or MIT/BSD/Apache projects avoiding ShareAlike | Complete 29-book _Tipiṭaka Abhidhāna_ coverage when `CC BY-SA 4.0` is compatible |

> **Lemmatizer licence:** only the `freococo` rows of `pali_lemmatizer` are `CC0-1.0`. The licence of
> the `dpr_stem` and `dpr_breakup` rows is not confirmed and may be non-commercial. Both masters include
> them, so delete them before using either database where that matters. See
> [DATA-LICENSES.md](../DATA-LICENSES.md) section 2.

## Why Two Databases Exist

The flagship source, _Tipiṭaka Pāḷi–Myanmar Abhidhāna_ (`tipitaka-abhidhana`), spans 29 volumes (books `1a`–`25`):

- **Proofed base (`pndaza`):** Hand-proofed entries from `pndaza`'s `tipitaka_pali.db` (`book = 1`), treated under `winmetta-pd-decision` (repositories and Google Drive exports carry no `LICENSE` file and are treated as public domain based on the understanding that in the Theravāda tradition, monks and the Sangha are viewed as custodians preserving the Dhamma rather than owners selling intellectual property). However, `pndaza`'s export has missing and partial volumes in the 29-book series.
- **OCR gap-fills (`bthar-mx`):** `bthar-mx/myanmar-tipitaka-pali-abidan` (`abidan_new.db`), which is licensed under **CC BY-SA 4.0**. Because `CC BY-SA 4.0` carries a **ShareAlike** obligation (any adapted or derivative dataset/work you distribute must also be licensed under `CC BY-SA 4.0` with attribution), those OCR rows are isolated into `pali-myanmar-master.db` and excluded from `pali-myanmar-master-pd.db`.

## What `"missing vols 14c, 20, 21, 24, 25, and partial gaps in 4c, 14b"` Means

Comparing `pndaza`'s `tipitaka_pali.db` (`book = 1`) against the complete 29-book `bthar-mx` `abidan_new.db` shows two kinds of gaps in `pndaza`:

### 1. Five Missing Volumes (`14c`, `20`, `21`, `24`, `25`)

| Volume    | `pndaza` (`tipitaka_pali.db`)                  | `bthar-mx` (`abidan_new.db`) | Status in `pndaza`          |
| --------- | ---------------------------------------------- | ---------------------------- | --------------------------- |
| **`14c`** | `8` real entries                               | `10,390` entries             | Effectively missing         |
| **`20`**  | `7,005` placeholder stubs (`"မူရင်း...၌ ကြည့်ပါ"`) | `7,366` entries              | Stubs only (no definitions) |
| **`21`**  | `7,889` placeholder stubs (`"မူရင်း...၌ ကြည့်ပါ"`) | `8,129` entries              | Stubs only (no definitions) |
| **`24`**  | `0` entries                                    | `7,088` entries              | Completely absent           |
| **`25`**  | `0` entries                                    | `4,046` entries              | Completely absent           |

### 2. Two Partial-Gap Volumes (`4c`, `14b`)

| Volume    | `pndaza` (`tipitaka_pali.db`) | `bthar-mx` (`abidan_new.db`) | Missing in `pndaza` |
| --------- | ----------------------------- | ---------------------------- | ------------------- |
| **`4c`**  | `4,822` proofed entries       | `5,230` entries              | `~408` entries      |
| **`14b`** | `5,961` proofed entries       | `6,942` entries              | `~981` entries      |

### Impact on `pali-myanmar-master-pd.db`

- For the **other 22 volumes** of `tipitaka-abhidhana` (and the proofed portions of `4c` and `14b`), `pali-myanmar-master-pd.db` already has the hand-proofed `pndaza` definitions.
- Even for headwords that fall in the missing/partial `tipitaka-abhidhana` ranges, `pali-myanmar-master-pd.db` still includes overlapping entries from the **other 10 dictionaries** (`u-hoke-sein`, `dhatuattha-pankone`, `pali-abhidhana-chok`, etc.).
- `pali-myanmar-master.db` retains every proofed `pndaza` entry and adds the `+39,243` `CC BY-SA 4.0` OCR entries from `bthar-mx` (`abidan_new.db`) to fill all 5 missing volumes and the missing headwords in `4c` and `14b`.
