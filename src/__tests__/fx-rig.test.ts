// FX.rig (scripts/fx-rig.js): pure motion math.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const win: any = {};
new Function("window", readFileSync(join(root, "scripts", "fx-rig.js"), "utf8"))(win);
const rig = win.FX.rig;
const near = (a: number, b: number, e = 0.01) => assert.ok(Math.abs(a - b) <= e, `${a} != ${b}`);

test("rig: timeline steps follow each other and may overlap", () => {
  const at = rig.timeline([["a", 1], ["b", 2, -0.5]]);
  assert.deepEqual(at(0.75), { a: 0.75, b: 0.125 });
  assert.deepEqual(at(9), { a: 1, b: 1 });
});

test("rig: path has constant speed on uneven points", () => {
  const p = rig.path([[0, 0, 0], [1, 0, 0], [10, 0, 0]]);
  near(p(0).pos[0], 0);
  near(p(0.5).pos[0], 5, 0.05);
  near(p(1).pos[0], 10);
  near(p(0.5).dir[0], 1);
});

test("rig: gear and crank", () => {
  near(rig.gear(Math.PI, 20, 40), -Math.PI / 2);
  near(rig.crank(0, 1, 3).slider, 4);
  near(rig.crank(Math.PI, 1, 3).slider, 2);
});

test("rig: spring lags, overshoots, settles, and does not depend on call order", () => {
  const step = (t: number) => (t < 1 ? 0 : 1);
  const first = rig.spring(step, 1.3);
  near(rig.spring(step, 0.9), 0);
  assert.ok(rig.spring(step, 1.05) < 0.5, "lags");
  assert.ok(Math.max(...[1.2, 1.25, 1.3].map((t) => rig.spring(step, t))) > 1, "overshoots");
  near(rig.spring(step, 3), 1);
  assert.equal(rig.spring(step, 1.3), first);
});
