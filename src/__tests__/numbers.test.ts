import assert from "node:assert/strict";
import test from "node:test";
import { compareToScript, tokens } from "../compare.js";

const heard = (text: string) => text.split(" ").map((w, i) => ({ text: w, start: i, end: i + 0.5 }));

test("a hyphenated word and a digit match the written words", () => {
  const result = compareToScript("after the ten-hour flight, twenty-five times", heard("after the 10 -hour flight 25 times"));
  assert.deepEqual(result.diffs, []);
});

test("decimals and long numbers are left alone", () => {
  assert.deepEqual(tokens("3.5 and 1000"), ["35", "and", "1000"]);
});
