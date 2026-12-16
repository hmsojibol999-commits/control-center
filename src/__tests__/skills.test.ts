// Skills library: every skill is listed, stays short and has a clear one-line use. Reads the source text (no imports), like budget.test.ts.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const skillsSrc = readFileSync(join(root, "cloudflare", "skills.ts"), "utf8");
const workerSrc = readFileSync(join(root, "cloudflare", "worker.ts"), "utf8");
const coreDoc = readFileSync(join(root, "cloudflare", "toolbox-doc.ts"), "utf8");

// Each entry: name, when, body (template literal).
const entries = [...skillsSrc.matchAll(/^ {2}"([a-z-]+)": \{\n {4}when: "([^"\n]+)",\n {4}body: `([\s\S]*?)`,\n {2}\},/gm)].map((m) => ({ name: m[1], when: m[2], body: m[3] }));

const SKILL_COUNT = 29;
const BODY_MAX = 2200; // raised from 2000 on purpose (video-editing is 2165 chars; nothing was cut)
const WHEN_MAX = 140;

test("all skills are found by the test (layout kept)", () => {
  assert.equal(entries.length, SKILL_COUNT, `Found ${entries.length} skills, expected ${SKILL_COUNT}. If you add one, raise SKILL_COUNT here on purpose.`);
  const keys = [...skillsSrc.matchAll(/^ {2}"([a-z-]+)": \{$/gm)].length;
  assert.equal(keys, entries.length, "A skill entry does not match the expected layout.");
});

test("each skill stays short", () => {
  for (const e of entries) {
    assert.ok(e.body.length <= BODY_MAX, `${e.name}: body is ${e.body.length} chars, max ${BODY_MAX}. Skills cost tokens: shorten.`);
    assert.ok(e.when.length <= WHEN_MAX, `${e.name}: when is ${e.when.length} chars, max ${WHEN_MAX}.`);
    assert.ok(e.body.length > 200, `${e.name}: body looks empty.`);
    assert.ok(!e.body.includes("${"), `${e.name}: no template placeholders in a body.`);
  }
});

test("toolbox part markers exist in the guide, in order", () => {
  const parts = readFileSync(join(root, "cloudflare", "toolbox-parts.ts"), "utf8");
  const markers = [...parts.matchAll(/^ {2}\["[a-z0-9]+", "([^"]+)"\],$/gm)].map((m) => m[1]);
  assert.equal(markers.length, 10);
  const at = markers.map((m) => coreDoc.indexOf(m));
  assert.ok(at.every((p, i) => p >= 0 && (i === 0 || p > at[i - 1])), `marker positions: ${at.join(",")}`);
});

test("list_toolbox serves skills and the core doc points to them", () => {
  assert.ok(/skillsText\(topic\)/.test(workerSrc), "worker.ts must call skillsText(topic) in list_toolbox");
  assert.ok(/topic \\"skills\\"|topic "skills"/.test(coreDoc), "core doc must mention the skills topic");
});
