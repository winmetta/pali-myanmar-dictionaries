/** Roman Pāḷi to Myanmar tables and cluster rendering, used by the Sinhala conversion (Myanmar ⇄ IAST is `@winmetta/pali-script`). */

export const romanToMyanmar: Record<string, string> = {
  kh: "ခ",
  gh: "ဃ",
  ch: "ဆ",
  jh: "ဈ",
  ṭh: "ဌ",
  ḍh: "ဎ",
  th: "ထ",
  dh: "ဓ",
  ph: "ဖ",
  bh: "ဘ",
  k: "က",
  g: "ဂ",
  ṅ: "င",
  c: "စ",
  j: "ဇ",
  ñ: "ဉ",
  ṭ: "ဋ",
  ḍ: "ဍ",
  ṇ: "ဏ",
  t: "တ",
  d: "ဒ",
  n: "န",
  p: "ပ",
  b: "ဗ",
  m: "မ",
  y: "ယ",
  r: "ရ",
  l: "လ",
  v: "ဝ",
  s: "သ",
  h: "ဟ",
  ḷ: "ဠ",
};
export const independentVowels: Record<string, string> = {
  ā: "အာ",
  a: "အ",
  ī: "ဤ",
  i: "ဣ",
  ū: "ဦ",
  u: "ဥ",
  e: "ဧ",
  o: "ဩ",
};
export const dependentVowels: Record<string, string> = {
  a: "",
  i: "ိ",
  ī: "ီ",
  u: "ု",
  ū: "ူ",
  e: "ေ",
};

export function renderCluster(consonants: string[], vowel?: string): string {
  const remaining = [...consonants];
  let prefix = "";
  if (
    remaining.length >= 2 &&
    remaining[0] === "ṅ" &&
    ["k", "kh", "g", "gh", "ṅ"].includes(remaining[1])
  ) {
    prefix = "င်္";
    remaining.shift();
  }
  const medials: string[] = [];
  if (
    remaining.length >= 2 &&
    remaining.at(-1) === "h" &&
    ["ñ", "ṇ", "n", "m", "y", "l", "v", "ḷ"].includes(remaining.at(-2)!)
  ) {
    medials.unshift("ှ");
    remaining.pop();
  }
  if (
    remaining.length >= 2 &&
    remaining.at(-1) === "v" &&
    remaining.at(-2) !== "v"
  ) {
    medials.unshift("ွ");
    remaining.pop();
  }
  if (
    remaining.length >= 2 &&
    remaining.at(-1) === "r" &&
    remaining.at(-2) !== "r"
  ) {
    medials.unshift("ြ");
    remaining.pop();
  }
  if (remaining.length >= 2 && remaining.at(-1) === "y") {
    medials.unshift("ျ");
    remaining.pop();
  }
  const med = medials.join("");
  let base: string;
  let subs: string;
  if (remaining.join(" ") === "s s" && !prefix) {
    base = "ဿ";
    subs = "";
  } else if (remaining.join(" ") === "ñ ñ" && !prefix) {
    base = "ည";
    subs = "";
  } else {
    base = romanToMyanmar[remaining[0]];
    subs = remaining
      .slice(1)
      .map((c) => "္" + romanToMyanmar[c])
      .join("");
  }
  const cluster = base + subs + med;
  if (vowel === undefined) return prefix + cluster + "်";
  if (vowel in dependentVowels)
    return prefix + cluster + dependentVowels[vowel];
  // The printed Sixth Synod books: tall after ခ ဂ င ဒ ပ ဝ (the top letter of a stack), and a medial
  // makes it short except ဒွ ခွ ဝှ. Same rule as `@winmetta/pali-script`.
  const tall = med
    ? !subs && ["ဒွ", "ခွ", "ဝှ"].includes(base + med)
    : ["ခ", "ဂ", "င", "ဒ", "ပ", "ဝ"].includes(base);
  return prefix + cluster + (vowel === "o" ? "ေ" : "") + (tall ? "ါ" : "ာ");
}
