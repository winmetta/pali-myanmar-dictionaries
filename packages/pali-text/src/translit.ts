/**
 * Pāḷi transliteration between Myanmar script and IAST. Browser-safe.
 *
 * The conversion itself is `@winmetta/pali-script`. This file keeps the two things that package
 * leaves out: the ISO 15919 spelling used by BTHAR, and a lenient reading of Roman input that
 * folds `l̤`, `ï`, `ü` and `ŭ` onto IAST. Text that is not Pāḷi passes through unchanged.
 */
import { transliterate } from "@winmetta/pali-script";

const lenient = { strict: false } as const;

/** Transliterate Roman Pāḷi to Myanmar script. */
export function iastToMyanmar(text: string): string {
  const folded = text
    .normalize("NFC")
    .replaceAll("l\u0324", "ḷ")
    .replaceAll("l\u02f3", "ḷ")
    .replaceAll("ï", "i")
    .replaceAll("ü", "u")
    .replaceAll("ŭ", "ñ");
  return transliterate(folded, "iast", "mymr", lenient);
}

/**
 * Transliterate Myanmar-script Pāḷi to IAST, or to BTHAR's ISO 15919 convention (`ṁ`, `l̤`, and
 * `ï` / `ü` for an independent `ဣ` / `ဥ` after a syllable that ends in `a`).
 */
export function myanmarToIast(
  text: string,
  options: { iso15919?: boolean } = {},
): string {
  if (!options.iso15919) return transliterate(text, "mymr", "iast", lenient);
  let result = "";
  // An independent ဣ or ဥ starts a new syllable, so each piece converts on its own.
  for (const piece of text.split(/(?=[\u1023\u1025])/)) {
    const roman = transliterate(piece, "mymr", "iast", lenient);
    const mark = piece[0] === "\u1023" ? "i" : piece[0] === "\u1025" ? "u" : "";
    result +=
      mark && roman.startsWith(mark) && result.endsWith("a")
        ? (mark === "i" ? "ï" : "ü") + roman.slice(1)
        : roman;
  }
  return result.replaceAll("ṃ", "ṁ").replaceAll("ḷ", "l\u0324");
}
