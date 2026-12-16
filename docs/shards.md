# Lookup shards (static files for web clients)

`pali-lookup-shards.tar.zst`, a release asset, is the compiled master database
split by the **loose headword key** (`headword_norm`) into small JSON files. A web
page computes the key of the typed word with `@winmetta/pali-text`, fetches the
one file that can hold it from a CDN and reads the entries. There is no server and
no query is sent anywhere but the file request, which carries only the first
letters of the key.

Build them with `scripts/build-shards.py <master.db> <out-dir>` (the release script
does this for `pali-myanmar-master.db`). The database must carry the `meta` table
(`headword_key_version`); `scripts/stamp-meta.py` adds it to an older build.

## Layout

```text
index.json        what is in the set and how to find a shard
sources.json      one row per dictionary, and the licence texts
s/<name>.json     the shards
```

- **Keys, not headwords.** The files are split by the key, so ဓမ္မ, ဓမမ and ဓမ္မာ
  share a file. Entries from different dictionaries are never merged: each entry
  keeps its `source_id`, volume and page.
- **Reverse dictionary included.** Since v0.3.0 the entries of type `myanmar_term`
  (`u-hoke-sein-mep`, the Burmese → English → Pāḷi dictionary) are in the shards:
  the headword is Burmese, `d` holds the Pāḷi equivalents and `x` the English.
  Earlier releases left them out. `index.json` lists any `excludedTypes` (now none).
- **Size.** About 8,800 files and 16 MB compressed with v0.2; v0.3.0 adds about 16 MB of JSON
  for the reverse dictionary. The largest shard stays under 1 MB.

## Finding a shard

1. `key = toHeadwordNorm(word)`.
2. `prefix = key[0:3]` (`startPrefix`).
3. While `prefix` is in `index.split` and the key is longer than it, extend `prefix`
   by one more character of the key. If the key is exactly a split prefix, the
   shard is that prefix's **exact-key** shard.
4. The file is `s/<name>.json`, where `<name>` is the prefix's code points in
   lowercase hex joined by `-` (`1013-1019-1019`), with a trailing `_` for an exact-key
   shard.
5. A missing file means no entry has that key.

Prefix suggestions ("Also matches") need a key at least as long as the shard's
prefix and only see that shard. A shorter key gets no suggestions.

Python's reference is `shard_for_key` and `shard_name` in
`src/pali_myanmar_dicts/shards.py`; the tests read every entry back through them.

## Files

`index.json`

| Field                                | Meaning                                                                                                     |
| ------------------------------------ | ----------------------------------------------------------------------------------------------------------- |
| `v`                                  | Format version (1)                                                                                          |
| `keyVersion`                         | `HEADWORD_KEY_VERSION` the keys were made with. A client built for another version must stop and report it. |
| `startPrefix`                        | Characters of the key in the first split (3)                                                                |
| `split`                              | Prefixes that were too big and were split by one more character                                             |
| `shards`, `entries`, `headwords`     | Counts                                                                                                      |
| `excludedTypes`, `largestShardBytes` | What was left out, and the largest file                                                                     |

`sources.json`: `sources` (`id`, `title`, `titleEn`, `author`, `year`, `kind`, `license`,
`rank` (display order, best first), `upstream`) and `licenses` (name, URL and, for
CC BY-SA 4.0, the attribution text the page must show).

`s/<name>.json`: `{"v":1,"k":<keyVersion>,"p":<prefix>,"w":[[key, headword, iast, entries], …]}`
sorted by key. Each entry has `s` (source id), `d` (definition text, exactly as
stored) and, only when present, `t` (part of speech), `e` (etymology), `x` (English
gloss, v0.3.0; only `u-hoke-sein-mep` has it), `v` (volume), `g` (printed page), `q` (`ocr` or `incomplete`; absent means `proofed`) and `l`
(licence when it differs from the dictionary's). Entries inside a group are in
`rank` order.

## Licences

The archive carries every licence the master database does, including CC BY-SA 4.0
OCR rows (`l: "CC-BY-SA-4.0"`). A page that shows those rows must show the
attribution in `sources.json` and the share-alike terms (see
[DATA-LICENSES.md](../DATA-LICENSES.md)).
