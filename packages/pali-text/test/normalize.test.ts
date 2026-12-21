import { test } from "node:test";
import { strict as assert } from "node:assert";
import {
  canonicalizeMyanmarSyllables,
  hasZawgyiCodepointMarker,
  normalizeMyanmarText,
  toHeadwordNorm,
} from "../dist/index.js";

test("normalizes canonical and loose Myanmar forms", () => {
  assert.equal(
    normalizeMyanmarText("က\u200b\u102c\u1031\u103cင\u1038\u103a", {
      singleLine: true,
    }),
    "ကြောင်း",
  );
  assert.equal(canonicalizeMyanmarSyllables("ဣနြ္ဒိယ"), "ဣန္ဒြိယ");
  for (const [left, right] of [
    ["ဓမ္မ", "ဓမမ"],
    ["ပဉှ", "ပဉဟ"],
    ["သင်္ဃ", "သံဃ"],
    ["သဿတ", "သသသတ"],
  ]) {
    assert.equal(toHeadwordNorm(left), toHeadwordNorm(right));
  }
  assert.equal(hasZawgyiCodepointMarker("\u1031မတ္တာ"), true);
  assert.throws(() => normalizeMyanmarText("\u1031မတ္တာ"));
});

test("transliterates reference words in both directions", async () => {
  const { iastToMyanmar, myanmarToIast } =
    await import("../dist/translit.js");
  for (const [myanmar, iast] of [
    ["ဗုဒ္ဓ", "buddha"],
    ["သင်္ခါရ", "saṅkhāra"],
    ["ပညာ", "paññā"],
    ["ကမ္မဋ္ဌာန", "kammaṭṭhāna"],
    ["ဒုဿ", "dussa"],
  ]) {
    assert.equal(myanmarToIast(myanmar), iast);
    assert.equal(iastToMyanmar(iast), myanmar);
  }
});

test("uses the printed-book tall and short aa, the same as Python", async () => {
  const { iastToMyanmar } = await import("../dist/translit.js");
  const { sinhalaToMyanmar, iastToSinhala } = await import("../dist/sinhala.js");
  for (const [iast, myanmar] of [
    ["sikkhā", "သိက္ခာ"],
    ["dānaṃ", "ဒါနံ"],
    ["buddhā", "ဗုဒ္ဓါ"],
    ["jivhā", "ဇိဝှါ"],
    ["dvāra", "ဒွါရ"],
    ["kāya", "ကာယ"],
    ["sāra", "သာရ"],
  ]) {
    assert.equal(iastToMyanmar(iast), myanmar);
    assert.equal(sinhalaToMyanmar(iastToSinhala(iast)), myanmar);
  }
});

test("reads ISO 15919 spellings and keeps ï and ü", async () => {
  const { iastToMyanmar, myanmarToIast } = await import("../dist/translit.js");
  assert.equal(iastToMyanmar("saṁgha"), iastToMyanmar("saṃgha"));
  assert.equal(iastToMyanmar("kuḷa"), iastToMyanmar("kul\u0324a"));
  assert.equal(myanmarToIast("သံဃ", { iso15919: true }), "saṁgha");
  assert.equal(myanmarToIast("ကဣ", { iso15919: true }), "kaï");
  assert.equal(myanmarToIast("ကဣ"), "kai");
});

test("transliterates Sinhala Pāḷi in both directions", async () => {
  const { sinhalaToMyanmar, myanmarToSinhala } =
    await import("../dist/sinhala.js");
  for (const [sinhala, myanmar] of [
    ["බුද්ධ", "ဗုဒ္ဓ"],
    ["සඞ්ඛාර", "သင်္ခါရ"],
    ["අකතඤ්ඤුතා", "အကတညုတာ"],
  ]) {
    assert.equal(sinhalaToMyanmar(sinhala), myanmar);
    assert.equal(myanmarToSinhala(myanmar), sinhala);
  }
  assert.equal(sinhalaToMyanmar("සංඝ", { vocabulary: new Set(["သံဃ"]) }), "သံဃ");
});

test("headword key matches the golden vectors from the Python oracle", async () => {
  const { readFile } = await import("node:fs/promises");
  const { HEADWORD_KEY_VERSION } = await import("../dist/index.js");
  const file = JSON.parse(
    await readFile(
      new URL("../../../schemas/headword-key-vectors.json", import.meta.url),
      "utf8",
    ),
  );
  assert.equal(file.keyVersion, HEADWORD_KEY_VERSION);
  assert.ok(file.vectors.length > 50);
  for (const { input, key } of file.vectors)
    assert.equal(toHeadwordNorm(input), key, input);
});
