# Raw Cache Sources (`.cache/pali-dictionary/`)

`.cache/pali-dictionary/` is gitignored because its raw upstream inputs total `~6.2 GB`. Every file required by Stages 0–7 is listed with its expected size and SHA-256 checksum in [schemas/cache-manifest.json](../schemas/cache-manifest.json).

## Quick Re-Population

Run the helper script from the repository root to download any missing files into `.cache/pali-dictionary/` and verify all checksums against `schemas/cache-manifest.json`:

```bash
./scripts/fetch-cache.sh
python3 scripts/verify-cache.py
```

If an archive tool (`unzip` for `pndaza/tipitaka_pali.db` or `7z`/`7zz` for `tipitaka-pali-reader/tipitaka_pali.db`) is missing, the script prints the manual extraction step.

## Google Drive Backup (Manual Fallback)

If any upstream URL below breaks or is removed in the future, a full backup of `.cache/pali-dictionary/` is stored in Google Drive:

- **Backup folder:** <https://drive.google.com/drive/folders/1NWU154mcvfYrsmi6-uAomxqgM6lV4YBH?usp=sharing>
- **Access:** Readable by anyone signed in with an `@winmetta.org` email address.
- **How to use:** Download only the missing file or subfolder manually from the browser into `.cache/pali-dictionary/<subdir>/`, then run `python3 scripts/verify-cache.py` to verify its size and SHA-256 against `schemas/cache-manifest.json`. (Kept as a manual fallback because Google Drive blocks automated `curl` downloads on files over 100 MB with a virus-scan confirmation page.)

## Upstream URLs (52 Manifest Files)

### 1. `pndaza` GitHub Repositories & Google Drive

| Cache Path                         | Upstream Source                                                                                                                 | Notes                      |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- | -------------------------- |
| `pndaza/tipitaka_pali.db`          | `https://drive.google.com/uc?export=download&id=1IfRijqiHclD0rS6KU31R3LGITMZc9vQp` (from `pndaza/Tipitaka_Pali_Android` README) | Zip archive (`582 MB` DB)  |
| `pndaza/abidan_new.db`             | `https://raw.githubusercontent.com/pndaza/tipitaka_abidan_cross_platform/master/assets/database/tipitaka_abidan.db`             | 29-book page index         |
| `pndaza/tupya.db`                  | `https://raw.githubusercontent.com/pndaza/tupya-abidan/master/assets/database/tupya.db`                                         | Stage 5 topical lexicon    |
| `pndaza/sarupa.db`                 | `https://raw.githubusercontent.com/pndaza/pitaka-sarupa/master/assets/database/pitaka_sarupa.db`                                | Stage 5 enumerative        |
| `pndaza/vatthuguide.db`            | `https://raw.githubusercontent.com/pndaza/Vatthu_Guide/master/assets/database/vatthuguide.db`                                   | Stage 5 stories (Zawgyi)   |
| `pndaza/pitakaguide.db`            | `https://raw.githubusercontent.com/pndaza/Pitaka_Guide/master/assets/database/pitakaguide.db`                                   | Stage 5 3-vol concordance  |
| `pndaza/pitaka_guide_topic.csv`    | `https://raw.githubusercontent.com/pndaza/pitaka_guide_cross_platform/master/assets/database/pitaka_guide_topic.csv`            | Concordance topic CSV      |
| `pndaza/pitaka_guide_category.csv` | `https://raw.githubusercontent.com/pndaza/pitaka_guide_cross_platform/master/assets/database/pitaka_guide_category.csv`         | Concordance categories CSV |
| `pndaza/mep.db`                    | `https://raw.githubusercontent.com/pndaza/mep_dictionary/master/assets/database/mep.db`                                         | Stage 5 reverse MEP        |
| `pndaza/palinlp2/*` (7 files)      | `https://raw.githubusercontent.com/pndaza/PaliNLP2/master/<filename>`                                                           | Grammar & sandhi tables    |
| `tipitaka-app/my-android.db`       | `https://raw.githubusercontent.com/pndaza/tipitaka.app/master/static/dicts/my-android.db`                                       | Stage 3 (`♦ချုပ်`, `♦ဝိ`)     |
| `tipitaka-app/my-u-hoke-sein.db`   | `https://raw.githubusercontent.com/pndaza/tipitaka.app/master/static/dicts/my-u-hoke-sein.db`                                   | Stage 1 Sinhala audit      |

### 2. `bthar-mx/tipitaka-abhidhana` (`CC-BY-SA-4.0`, 31 files)

- `bthar-mx/LICENSE`: `https://raw.githubusercontent.com/bthar-mx/tipitaka-abhidhana/main/LICENSE`
- `bthar-mx/LICENSE-DATA.md`: `https://raw.githubusercontent.com/bthar-mx/tipitaka-abhidhana/main/LICENSE-DATA.md`
- `bthar-mx/ocr/<book>/articles.jsonl` for all 29 books (`01..03, 4a..4c, 05..14, 14b, 14c, 15..25`):
  `https://raw.githubusercontent.com/bthar-mx/tipitaka-abhidhana/main/ocr/<book>/articles.jsonl`

### 3. `tipitaka-pali-reader`, `freococo`, & Optional `pm3`

| Cache Path                                                                | Upstream Source                                                                                                                                                 | Notes                                      |
| ------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ |
| `tipitaka-pali-reader/tipitaka_pali.db`                                   | `https://drive.google.com/uc?export=download&id=14UPRD5i01J6FdaXQiJ9DjTgvjwyIsfwg` (from `bksubhuti/tipitaka-pali-reader`)                                      | `.7z` archive (`dpr_stem`, `dpr_breakup`)  |
| `freococo/pali-words-myanmar-script.jsonl`                                | `https://huggingface.co/datasets/freococo/pali-words-myanmar-script/resolve/main/pali-words-myanmar-script.jsonl`                                               | `CC0-1.0` canonical Pāḷi headwords         |
| `tipitaka-pali-projector/pm3_Pali_Myanmar_Dictionary_@U_Hau_Sein_2018.js` | `https://raw.githubusercontent.com/bksubhuti/Tipitaka-Pali-Projector/master/tipitaka_projector_data/dictionary/pm3_Pali_Myanmar_Dictionary_@U_Hau_Sein_2018.js` | Optional `--include-pm3` only (unverified) |
