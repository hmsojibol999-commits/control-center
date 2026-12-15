import assert from "node:assert/strict";
import test from "node:test";
import { MAX_EVENTS, applyOp, injectBase, mimeFor, parseOp, safePreviewPath, summarizeArgs, type LiveEvent } from "../live-core.js";

test("summary shows paths first, then one more field", () => {
  const s = summarizeArgs({ changes: [{ path: "a.ts", content: "x" }, { path: "b.ts" }], message: "fix it", branch: "dev" });
  assert.equal(s, "a.ts, b.ts | branch: dev");
});

test("summary hides secrets", () => {
  const s = summarizeArgs({ command: "curl -H 'Authorization: Bearer abc123' https://x", token: "zzz" });
  assert.ok(!s.includes("abc123"));
  assert.ok(s.includes("***"));
  assert.equal(summarizeArgs({ token: "zzz", name: "n" }), "n");
  assert.equal(summarizeArgs(undefined), "");
});

test("summary is cut to one short line", () => {
  const s = summarizeArgs({ command: "echo " + "x".repeat(500) + "\nsecond line" });
  assert.ok(s.length <= 90);
  assert.ok(s.endsWith("…"));
  assert.ok(!s.includes("\n"));
});

test("end after start updates the same event", () => {
  let list: LiveEvent[] = [];
  list = applyOp(list, { op: "start", id: 1, t: 100, name: "check", summary: "dev" }).list;
  assert.equal(list[0].status, "run");
  const done = applyOp(list, { op: "end", id: 1, t: 100, name: "check", status: "ok", ms: 5000 });
  assert.equal(done.list.length, 1);
  assert.equal(done.event.status, "ok");
  assert.equal(done.event.ms, 5000);
  assert.equal(done.event.summary, "dev");
});

test("end that arrives before start is not overwritten by the start", () => {
  let list: LiveEvent[] = [];
  list = applyOp(list, { op: "end", id: 2, t: 200, name: "ship", status: "err", ms: 40 }).list;
  const late = applyOp(list, { op: "start", id: 2, t: 200, name: "ship", summary: "dev to main" });
  assert.equal(late.list.length, 1);
  assert.equal(late.event.status, "err");
  assert.equal(late.event.summary, "dev to main");
});

test("event list keeps only the newest events", () => {
  let list: LiveEvent[] = [];
  for (let i = 0; i < MAX_EVENTS + 25; i++) list = applyOp(list, { op: "start", id: i, t: i, name: "t" }).list;
  assert.equal(list.length, MAX_EVENTS);
  assert.equal(list[list.length - 1].id, MAX_EVENTS + 24);
});

test("parseOp rejects bad input and trims long text", () => {
  assert.equal(parseOp(null), null);
  assert.equal(parseOp({ op: "nope", id: 1, name: "x" }), null);
  assert.equal(parseOp({ op: "start", id: "1", name: "x" }), null);
  const op = parseOp({ op: "start", id: 3, name: "x".repeat(100), summary: "y".repeat(500) });
  assert.ok(op);
  assert.equal(op.name.length, 60);
  assert.equal(op.summary?.length, 200);
});

test("preview paths: safe ones pass, tricks are refused", () => {
  assert.equal(safePreviewPath("examples/html/test-short.html"), "examples/html/test-short.html");
  assert.equal(safePreviewPath("/projects/hello/index.html"), "projects/hello/index.html");
  assert.equal(safePreviewPath("examples/a%20b.html"), "examples/a b.html");
  for (const bad of ["../x", "a/../b", "%2e%2e/x", ".github/workflows/ci.yml", ".env", "a//b", "a%00b", "a\\b", "", "/", "%E0%A4%A"]) {
    assert.equal(safePreviewPath(bad), null, `should refuse: ${bad}`);
  }
});

test("unknown tool fields: first short plain field, never long text", () => {
  assert.equal(summarizeArgs({ topic: "libs", html: "x".repeat(500) }), "topic: libs");
  assert.equal(summarizeArgs({ html: "x".repeat(500) }), "");
});

test("mime types", () => {
  assert.equal(mimeFor("a/b.html"), "text/html; charset=utf-8");
  assert.equal(mimeFor("x.GLB"), "model/gltf-binary");
  assert.equal(mimeFor("x.unknown"), "application/octet-stream");
});

test("base tag points at the folder of the previewed file", () => {
  const withHead = injectBase("<html><head><title>t</title></head><body></body></html>", "tok", "examples/html/a.html");
  assert.ok(withHead.includes('<head><base href="/live/tok/file/examples/html/">'));
  const bare = injectBase("<p>hi</p>", "tok", "index.html");
  assert.ok(bare.startsWith('<base href="/live/tok/file/">'));
});
