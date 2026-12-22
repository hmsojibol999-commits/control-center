import assert from "node:assert/strict";
import test from "node:test";
import { trimOutput } from "../trim-output.js";

const nums = (from: number, to: number) => Array.from({ length: to - from + 1 }, (_, i) => String(from + i));
const shownNumbers = (text: string) => text.split("\n").filter((l) => /^\d+$/.test(l)).length;
const hiddenCount = (text: string) => Number(/\[(\d+) lines hidden/.exec(text)?.[1]);

test("counts the lines the runner already cut", () => {
  // Same shape claude-exec.yml writes for 300 output lines: first 60, marker, last 200.
  const body = ["exit: 0 | output lines: 300", "---", ...nums(1, 60), "… [40 lines cut] …", ...nums(101, 300), ""].join("\n");
  const out = trimOutput(body);
  assert.equal(hiddenCount(out), 203);
  assert.equal(shownNumbers(out) + hiddenCount(out), 300);
});

test("counts right when the runner cut nothing, and keeps short output", () => {
  const out = trimOutput(["exit: 0 | output lines: 150", "---", ...nums(1, 150), ""].join("\n"));
  assert.equal(shownNumbers(out) + hiddenCount(out), 150);
  assert.equal(trimOutput("a\nb"), "a\nb");
});
