// FX.clip.time (scripts/fx-clip.js): which footage second a video time shows. Decoding is tested in scripts/test_visual_inputs.py.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = readFileSync(join(root, "scripts", "fx-clip.js"), "utf8");

function load(): any {
  const win: any = { FX: {} };
  new Function("window", src)(win);
  return win.FX;
}
const near = (a: number, b: number, m = "") => assert.ok(Math.abs(a - b) < 1e-9, `${m} ${a} vs ${b}`);

test("start, from and rate map video time to footage time", () => {
  const { time } = load().clip;
  near(time(0.5, { at: 1, from: 2 }, 10), 2.0005, "before at: first frame");
  near(time(3, { at: 1, from: 2, rate: 0.5 }, 10), 3.0005);
});

test("end: holds the last moment, or loops inside from..to", () => {
  const { time } = load().clip;
  near(time(99, {}, 4), 3.999);
  near(time(2.5, { from: 1, to: 3, loop: true }, 10), 1.5005);
});

test("a frame time never lands in the frame before it", () => {
  const { time } = load().clip;
  for (let n = 0; n < 90; n++) assert.equal(Math.floor(time(n / 30, {}, 10) * 30), n);
});
