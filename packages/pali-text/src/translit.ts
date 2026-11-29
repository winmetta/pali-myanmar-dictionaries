/** Pāḷi transliteration between Myanmar script and IAST. Browser-safe. */
import { canonicalizeMyanmarSyllables } from "./index.js";
import {
  dependentVowels,
  independentVowels,
  renderCluster,
  romanToMyanmar,
} from "./cluster.js";

const myanmarToRoman = Object.fromEntries(
  Object.entries(romanToMyanmar).map(([a, b]) => [b, a]),
);
myanmarToRoman["ည"] = "ññ";
myanmarToRoman["ဿ"] = "ss";
const myIndependent: Record<string, string> = {
  ဣ: "i",
  ဤ: "ī",
  ဥ: "u",
  ဦ: "ū",
  ဧ: "e",
  ဩ: "o",
  ဪ: "au",
};
const myMedials: Record<string, string> = {
  "ျ": "y",
  "ြ": "r",
  "ွ": "v",
  "ှ": "h",
};
const myVowels: Record<string, string> = {
  "ါ": "ā",
  "ာ": "ā",
  "ိ": "i",
  "ီ": "ī",
  "ု": "u",
  "ူ": "ū",
  "ေ": "e",
  "ဲ": "ai",
};


/** Transliterate Roman Pāḷi to Myanmar script. */
export function iastToMyanmar(text: string): string {
  const normalized = text
    .normalize("NFC")
    .toLowerCase()
    .replaceAll("l\u0324", "ḷ")
    .replaceAll("l\u02f3", "ḷ")
    .replaceAll("ṁ", "ṃ")
    .replaceAll("ï", "i")
    .replaceAll("ü", "u")
    .replaceAll("ŭ", "ñ");
  const tokens =
    normalized.match(
      /kh|gh|ch|jh|ṭh|ḍh|th|dh|ph|bh|[kgṅcjñṭḍṇtdnpbmyrlvshḷāīūaiueoṃ]|[\s\S]/g,
    ) ?? [];
  const output: string[] = [];
  for (let index = 0; index < tokens.length;) {
    const token = tokens[index];
    if (token in romanToMyanmar) {
      const consonants: string[] = [];
      while (index < tokens.length && tokens[index] in romanToMyanmar)
        consonants.push(tokens[index++]);
      const vowel =
        tokens[index] in independentVowels ? tokens[index++] : undefined;
      output.push(renderCluster(consonants, vowel));
    } else if (token in independentVowels) {
      output.push(independentVowels[token]);
      index++;
    } else {
      output.push(token === "ṃ" ? "ံ" : token);
      index++;
    }
  }
  return canonicalizeMyanmarSyllables(output.join(""));
}

function renderMyanmarMatch(
  kinzi: string,
  base: string,
  subs: string,
  medials: string,
  e: string,
  vowels: string,
  aa: string,
  killer: string,
): string {
  let vowel = "";
  if (killer && !e && !vowels && !aa) vowel = "";
  else if (e && aa && !vowels) vowel = "o";
  else if (!e && !vowels && !aa) vowel = "a";
  else
    vowel =
      (e ? "e" : "") +
      [...vowels].map((v) => myVowels[v]).join("") +
      (aa ? "ā" : "");
  if (base === "အ" && !kinzi && !subs && !medials && !killer) return vowel;
  return (
    (kinzi ? "ṅ" : "") +
    (myanmarToRoman[base] ?? base) +
    [...subs]
      .filter((_, i) => i % 2 === 1)
      .map((c) => myanmarToRoman[c] ?? c)
      .join("") +
    [...medials].map((c) => myMedials[c]).join("") +
    vowel
  );
}

/** Transliterate Myanmar-script Pāḷi to IAST or BTHAR's ISO 15919 convention. */
export function myanmarToIast(
  text: string,
  options: { iso15919?: boolean } = {},
): string {
  const norm = canonicalizeMyanmarSyllables(
    text.replace(/[\u200b-\u200d\ufeff\u00ad]/g, ""),
  );
  const regex =
    /(\u1004\u103a\u1039)?([\u1000-\u1021\u103f])((?:\u1039[\u1000-\u1021])*)([\u103b-\u103e]*)(\u1031)?([\u102d-\u1030\u1032]*)([\u102b\u102c]*)(\u103a)?/g;
  let result = "";
  let position = 0;
  function nonSyllable(span: string): void {
    for (const char of span) {
      if (char === "ံ") result += "ṃ";
      else if (char in myIndependent) {
        const vowel = myIndependent[char];
        result +=
          options.iso15919 && result.endsWith("a") && ["i", "u"].includes(vowel)
            ? vowel === "i"
              ? "ï"
              : "ü"
            : vowel;
      } else if (char in myVowels) result += myVowels[char];
      else if (char in myMedials) result += myMedials[char];
      else if (char >= "၀" && char <= "၉")
        result += String(char.codePointAt(0)! - "၀".codePointAt(0)!);
      else if (!["့", "း", "္", "်"].includes(char)) result += char;
    }
  }
  for (const match of norm.matchAll(regex)) {
    nonSyllable(norm.slice(position, match.index));
    result += renderMyanmarMatch(
      ...(match.slice(1).map((value) => value ?? "") as [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]),
    );
    position = match.index + match[0].length;
  }
  nonSyllable(norm.slice(position));
  return options.iso15919
    ? result.replaceAll("ṃ", "ṁ").replaceAll("ḷ", "l\u0324")
    : result;
}
