# Data Licenses & Provenance

Repository build scripts, schemas, and `@winmetta/pali-text` code are licensed under the **MIT License** ([LICENSE](LICENSE)).

Compiled dictionary datasets in GitHub Releases carry the upstream data licenses and attributions below:

## 1. Public-Domain Decision (`winmetta-pd-decision`)

The `pndaza` repositories and Google Drive exports carry no `LICENSE` file. On **2026-11-26**, Win Metta decided to treat the digitized traditional Theravāda dictionary texts from `pndaza` as public domain, while crediting `pndaza` and the original monastic/scholarly authors and digitizers wherever shipped:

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

## 2. CC BY-SA 4.0 + Required Attribution (`bthar-mx/tipitaka-abhidhana`)

Applies to the article segmentation, field structure, and romanization added by IEBH / BTHAR for OCR gap-fills in `tipitaka-abhidhana` (volumes `14c`, `20`, `21`, `24`, `25`, and missing entries in `4c` and `14b`) and `pali-myanmar-master.db`:

> "Tipiṭaka Pāḷi-Myanmā Abhidhāna — digitised, IEBH / BTHAR, <https://github.com/bthar-mx/tipitaka-abhidhana>"

Each OCR row is explicitly tagged with `license_id = "CC-BY-SA-4.0"` and `extra.ocr_source = "bthar-mx"`.

## 3. Auxiliary Lemmatizer Data (`CC0-1.0` & Permissive)

The `pali_lemmatizer` table in `pali-myanmar-master*.db` combines:

- `freococo/pali-words-myanmar-script.jsonl` (`CC0-1.0`)
- `tipitaka-pali-reader/tipitaka_pali.db` (`dpr_stem`, `dpr_breakup`)

## 4. Excluded Sources

- **`digitalpalidictionary/dpd-db`:** Non-commercial license (`dpdict.net`); strictly excluded from all releases.
- **`bksubhuti/Tipitaka-Pali-Projector` (`pm3`):** Upstream reuse rights are unverified; omitted from default `u-hoke-sein` and master releases.
