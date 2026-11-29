// JSON Lines adapter for the in-repository builder. Package code stays browser compatible.
import { createInterface } from "node:readline";
import { toHeadwordNorm } from "@winmetta/pali-text";
import { myanmarToIast } from "@winmetta/pali-text/translit";

for await (const line of createInterface({ input: process.stdin })) {
  const word = JSON.parse(line);
  process.stdout.write(
    JSON.stringify([toHeadwordNorm(word), myanmarToIast(word)]) + "\n",
  );
}
