/**
 * Browser-safe core: Myanmar normalization and the loose headword key. Pāḷi transliteration is in
 * `@winmetta/pali-text/translit`; the Sinhala tables (builder only) are in `.../sinhala`.
 */

/**
 * Version of the loose headword key (`toHeadwordNorm`). A change to the key's behaviour is a major
 * package release, bumps this number and needs regenerated datasets. Clients and datasets must
 * agree on it, and a client that finds another version stops instead of missing entries.
 */
export const HEADWORD_KEY_VERSION = 1;

const ranks: Record<string, number> = {
  "\u103b": 1,
  "\u103c": 2,
  "\u103d": 3,
  "\u103e": 4,
  "\u1031": 5,
  "\u102d": 6,
  "\u102e": 6,
  "\u102f": 7,
  "\u1030": 7,
  "\u1032": 8,
  "\u102b": 9,
  "\u102c": 9,
  "\u1036": 10,
  "\u1037": 11,
  "\u103a": 12,
  "\u1038": 13,
};

/** Reorder Myanmar syllables using the current Python implementation's rules. */
export function canonicalizeMyanmarSyllables(text: string): string {
  let current = text
    .normalize("NFC")
    .replace(
      /\u1025(?=[\u102b\u102c\u1031\u1039\u103a\u103e]|\u1037\u103a)/g,
      "\u1009",
    );
  for (;;) {
    const swapped = current.replace(
      /([\u102b-\u1038\u103b-\u103e]+)((?:\u1039[\u1000-\u1021\u1050-\u1055])+)/g,
      "$2$1",
    );
    if (swapped === current) break;
    current = swapped;
  }
  return current
    .replace(
      /\u1004\u103a\u1039|([\u1000-\u102a\u103f\u104e\u1050-\u1055](?:\u1039[\u1000-\u1021\u1050-\u1055])*)([\u102b-\u1032\u1036-\u1038\u103a-\u103e]{2,})/g,
      (full: string, base: string | undefined, marks: string | undefined) => {
        if (base === undefined || marks === undefined) return full;
        const unique: string[] = [];
        for (const char of marks)
          if (!unique.includes(char) || char === "\u103a") unique.push(char);
        return (
          base +
          unique.sort((a, b) => (ranks[a] ?? 99) - (ranks[b] ?? 99)).join("")
        );
      },
    )
    .normalize("NFC");
}

/** Detect the same suspicious code-point patterns used by the Python gate. */
export function hasZawgyiCodepointMarker(text: string): boolean {
  return /[\u1060-\u1097\u1033\u1034\u105a]|(?<![\u1000-\u1021\u1039\u103b-\u103f\u1050-\u1055])\u1031|\u1039(?![\u1000-\u1021\u1050-\u1055])/.test(
    text,
  );
}

export function normalizeMyanmarText(
  text: string,
  options: { singleLine?: boolean; checkZawgyi?: boolean } = {},
): string {
  let cleaned = text
    .replace(/[\u200b-\u200d\ufeff\u00ad]/g, "")
    .replace(/\r\n?/g, "\n");
  if (options.singleLine)
    cleaned = cleaned
      .replace(/\n/g, " ")
      .replace(/[ \t\f\v]+/g, " ")
      .trim();
  else
    cleaned = cleaned
      .split("\n")
      .map((line) => line.replace(/[ \t\f\v]+/g, " ").trim())
      .join("\n")
      .replace(/\n{3,}/g, "\n\n")
      .trim();
  const normalized = canonicalizeMyanmarSyllables(cleaned);
  if (options.checkZawgyi !== false && hasZawgyiCodepointMarker(normalized))
    throw new Error("Residual Zawgyi sequence detected");
  return normalized;
}

/** Create a loose lookup key compatible with the current Python dataset builder. */
export function toHeadwordNorm(text: string): string {
  return normalizeMyanmarText(text, { singleLine: true, checkZawgyi: false })
    .replace(
      /(?:(?<![\u1000-\u103f])\u1009(?![\u102b-\u102d\u102f-\u103e])|(?<!\u1039)\u1009(?=\u102e))/g,
      "\u1025",
    )
    .normalize("NFC")
    .replace(/[\s\-–—_.,;:!?"'“”‘’()\[\]{}၊။…/\\+=0-9၀-၉]+/g, "")
    .replace(/\u1004\u103a\u1039(?=[\u1000-\u1004])/g, "\u1036")
    .replaceAll("\u102b", "\u102c")
    .replaceAll("\u103f", "သသ")
    .replaceAll("\u103e", "ဟ")
    .replaceAll("\u1039", "")
    .normalize("NFC");
}
