/** Sinhala-script Pāḷi tables and conversion. For the dataset builder only; never import in a browser. */
import { canonicalizeMyanmarSyllables } from "./index.js";
import { independentVowels, renderCluster } from "./cluster.js";
import { myanmarToIast } from "./translit.js";

const sinhalaConsonants: Record<string, string> = {
  ක: "k",
  ඛ: "kh",
  ග: "g",
  ඝ: "gh",
  ඞ: "ṅ",
  ච: "c",
  ඡ: "ch",
  ජ: "j",
  ඣ: "jh",
  ඤ: "ñ",
  ට: "ṭ",
  ඨ: "ṭh",
  ඩ: "ḍ",
  ඪ: "ḍh",
  ණ: "ṇ",
  ත: "t",
  ථ: "th",
  ද: "d",
  ධ: "dh",
  න: "n",
  ප: "p",
  ඵ: "ph",
  බ: "b",
  භ: "bh",
  ම: "m",
  ය: "y",
  ර: "r",
  ල: "l",
  ව: "v",
  ස: "s",
  හ: "h",
  ළ: "ḷ",
};
const sinhalaIndependent: Record<string, string> = {
  අ: "a",
  ආ: "ā",
  ඉ: "i",
  ඊ: "ī",
  උ: "u",
  ඌ: "ū",
  එ: "e",
  ඒ: "e",
  ඔ: "o",
  ඕ: "o",
};
const sinhalaDependent: Record<string, string> = {
  "ා": "ā",
  "ි": "i",
  "ී": "ī",
  "ු": "u",
  "ූ": "ū",
  "ෙ": "e",
  "ේ": "e",
  "ො": "o",
  "ෝ": "o",
};
const sinhalaIndependentFromDependent: Record<string, string> = {
  "ා": "ආ",
  "ි": "ඉ",
  "ී": "ඊ",
  "ු": "උ",
  "ූ": "ඌ",
  "ෙ": "එ",
  "ේ": "එ",
  "ො": "ඔ",
  "ෝ": "ඔ",
};
const velars = ["k", "kh", "g", "gh", "ṅ"];

/** Repair source-specific encoding artifacts, returning each repair applied. */
export function cleanSinhalaHeadword(text: string): {
  text: string;
  notes: string[];
} {
  let raw = text.trim().normalize("NFC");
  const notes: string[] = [];
  for (const [old, replacement, note] of [
    ["උ්", "ඤ්", "repaired_indep_u_virama_to_nya"],
    ["ඌ්", "ඤ්", "repaired_indep_uu_virama_to_nya"],
    ["අංන්හි", "අන්හි", "repaired_anhi_prefix"],
  ]) {
    if (raw.includes(old)) {
      raw = raw.replaceAll(old, replacement);
      notes.push(note);
    }
  }
  const cleaned: string[] = [];
  const chars = [...raw];
  for (let i = 0; i < chars.length; i++) {
    const char = chars[i],
      prev = cleaned.at(-1) ?? "",
      next = chars[i + 1] ?? "";
    let emitted = char,
      note = "";
    if (char === "්" && !(prev in sinhalaConsonants)) {
      emitted = "";
      note = "dropped_stray_virama";
    } else if (char in sinhalaDependent && prev === "අ") {
      cleaned.pop();
      emitted = sinhalaIndependentFromDependent[char];
      note = "folded_a_plus_dep_vowel";
    } else if (
      char in sinhalaDependent &&
      (prev in sinhalaDependent || prev in sinhalaIndependent)
    ) {
      emitted = "";
      note = "dropped_duplicate_dep_vowel";
    } else if (char in sinhalaDependent && !(prev in sinhalaConsonants)) {
      emitted = "";
      note = "dropped_orphan_dep_vowel";
    } else if (char === "–") {
      emitted = "-";
      note = "normalized_en_dash";
    } else if (char === "\u1064") {
      emitted =
        next in sinhalaConsonants && velars.includes(sinhalaConsonants[next])
          ? "ඞ්"
          : prev in sinhalaDependent && next
            ? "ං"
            : "";
      note = "repaired_zawgyi_kinzi";
    } else if (char === "\u108d") {
      emitted = "ං";
      note = "repaired_zawgyi_108d";
    } else if (char === "\u1037") {
      emitted = prev === "ං" ? "" : "ං";
      note = "repaired_dot_below";
    } else if (["၌", "၏"].includes(char)) {
      emitted = "";
      note = `stripped_stray_${char.codePointAt(0)!.toString(16).padStart(4, "0")}`;
    } else if (char === "ං" && prev === "ං") {
      emitted = "";
      note = "collapsed_duplicate_anusvara";
    }
    cleaned.push(...emitted);
    if (note) notes.push(note);
  }
  return { text: cleaned.join(""), notes };
}

type PaliToken = ["C" | "V" | "M" | "O", string];
function sinhalaTokens(text: string, kinzi: boolean): PaliToken[] {
  const chars = [...text],
    tokens: PaliToken[] = [];
  for (let i = 0; i < chars.length;) {
    const char = chars[i++];
    if (char in sinhalaConsonants) {
      tokens.push(["C", sinhalaConsonants[char]]);
      if (chars[i] === "්") i++;
      else if (chars[i] in sinhalaDependent)
        tokens.push(["V", sinhalaDependent[chars[i++]]]);
      else tokens.push(["V", "a"]);
    } else if (char in sinhalaIndependent)
      tokens.push(["V", sinhalaIndependent[char]]);
    else if (char === "ං") {
      const next = chars[i] ?? "";
      if (
        kinzi &&
        next in sinhalaConsonants &&
        velars.includes(sinhalaConsonants[next])
      )
        tokens.push(["C", "ṅ"]);
      else tokens.push(["M", "ṃ"]);
    } else tokens.push(["O", char]);
  }
  return tokens;
}
function renderPaliTokens(tokens: PaliToken[]): string {
  const output: string[] = [];
  for (let i = 0; i < tokens.length;) {
    const [kind, value] = tokens[i++];
    if (kind === "C") {
      const consonants = [value];
      while (i < tokens.length && tokens[i][0] === "C")
        consonants.push(tokens[i++][1]);
      const vowel =
        i < tokens.length && tokens[i][0] === "V" ? tokens[i++][1] : undefined;
      output.push(renderCluster(consonants, vowel));
    } else if (kind === "V") output.push(independentVowels[value]);
    else output.push(kind === "M" ? "ံ" : value);
  }
  return canonicalizeMyanmarSyllables(output.join(""));
}
/** Transliterate Sinhala Pāḷi, optionally choosing the spelling in a reference vocabulary. */
export function sinhalaToMyanmar(
  text: string,
  options: { vocabulary?: ReadonlySet<string> } = {},
): string {
  const cleaned = cleanSinhalaHeadword(text).text;
  const kinzi = renderPaliTokens(sinhalaTokens(cleaned, true));
  if (
    !options.vocabulary ||
    !cleaned.includes("ං") ||
    options.vocabulary.has(kinzi)
  )
    return kinzi;
  const anusvara = renderPaliTokens(sinhalaTokens(cleaned, false));
  return options.vocabulary.has(anusvara) ? anusvara : kinzi;
}

const romanToSinhala = Object.fromEntries(
  Object.entries(sinhalaConsonants).map(([sinhala, roman]) => [roman, sinhala]),
);
const romanToSinhalaIndependent: Record<string, string> = {
  a: "අ",
  ā: "ආ",
  i: "ඉ",
  ī: "ඊ",
  u: "උ",
  ū: "ඌ",
  e: "එ",
  o: "ඔ",
};
const romanToSinhalaDependent: Record<string, string> = {
  a: "",
  ā: "ා",
  i: "ි",
  ī: "ී",
  u: "ු",
  ū: "ූ",
  e: "ෙ",
  o: "ො",
};

/** Transliterate IAST Pāḷi to canonical Sinhala spelling. */
export function iastToSinhala(text: string): string {
  const normalized = text
    .normalize("NFC")
    .toLowerCase()
    .replaceAll("ṁ", "ṃ")
    .replaceAll("ï", "i")
    .replaceAll("ü", "u")
    .replaceAll("ŭ", "ñ");
  const tokens =
    normalized.match(
      /kh|gh|ch|jh|ṭh|ḍh|th|dh|ph|bh|[kgṅcjñṭḍṇtdnpbmyrlvshḷāīūaiueoṃ]|[\s\S]/g,
    ) ?? [];
  const output: string[] = [];
  for (let i = 0; i < tokens.length; i++) {
    const token = tokens[i];
    if (token in romanToSinhala) {
      output.push(romanToSinhala[token]);
      if (i + 1 < tokens.length && tokens[i + 1] in romanToSinhalaDependent)
        output.push(romanToSinhalaDependent[tokens[++i]]);
      else output.push("්");
    } else if (token in romanToSinhalaIndependent)
      output.push(romanToSinhalaIndependent[token]);
    else output.push(token === "ṃ" ? "ං" : token);
  }
  return output.join("").normalize("NFC");
}

/** Transliterate Myanmar-script Pāḷi to Sinhala via IAST. */
export function myanmarToSinhala(text: string): string {
  return iastToSinhala(myanmarToIast(text));
}
