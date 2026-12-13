import assert from "node:assert/strict";
import test from "node:test";
import { runAnalyze, sibling, type AnalyzeIO, type Rel } from "../analyze-flow.js";

const ID = "a".repeat(32);

/** A fake runner: a dispatched run publishes its release at once. */
function fake(options: { whisper?: AnalyzeIO["whisper"]; chunks?: number; heard?: string }) {
  const files = new Map<string, Map<string, string>>();
  const bodies = new Map<string, string>();
  const dispatched: string[] = [];
  const words = (text: string) => text.split(" ").map((w, i) => ({ text: w, start: i, end: i + 0.5 }));
  const io: AnalyzeIO = {
    newId: () => ID,
    release: async (id): Promise<Rel | null> => files.has(id) ? { assets: [...files.get(id)!.keys()], body: bodies.get(id) ?? "" } : null,
    dispatch: async (id, payload: any) => {
      dispatched.push(payload.mode);
      if (payload.mode === "measure") {
        const chunks = Array.from({ length: options.chunks ?? 1 }, (_, i) => ({ file: `c${i}.mp3`, start: i * 60, end: i * 60 + 60 }));
        files.set(id, new Map([["report.json", "{}"], ["chunks.json", JSON.stringify(chunks)], ...chunks.map((c) => [c.file, "x"] as [string, string])]));
        bodies.set(id, "file: m | 3 s\nFINDINGS: none\nimages: ");
      } else {
        const name = payload.mode === "fallback" ? "transcript.json" : "second.json";
        files.set(id, new Map([[name, JSON.stringify({ words: words(options.heard ?? "one two three") })]]));
      }
    },
    read: async (id, name) => new TextEncoder().encode(files.get(id)!.get(name)!),
    write: async (id, name, text) => void files.get(id)!.set(name, text),
    remove: async (id) => void files.delete(id),
    whisper: options.whisper,
    sleep: async () => undefined,
    now: () => 0,
  };
  return { io, files, dispatched };
}

const answer = (text: string) => async () => ({ words: text.split(" ").map((w, i) => ({ word: w, start: i, end: i + 0.5 })) });

test("clean file: Cloudflare transcript, no second model, temp release removed", async () => {
  const f = fake({ whisper: answer("one two three") });
  const result = await runAnalyze(f.io, { url: "https://x/a.mp3", script: "One two three." });
  assert.equal(result.status, "done");
  assert.match((result as { text: string }).text, /Cloudflare[\s\S]*3\/3 words; 0 fault/);
  assert.deepEqual(f.dispatched, ["measure"]);
  assert.equal(f.files.size, 0);
});

test("quota error switches to the fallback and says so", async () => {
  const f = fake({ whisper: async () => { throw new Error("4006: daily neuron quota"); } });
  const result = await runAnalyze(f.io, { url: "https://x/a.mp3" });
  assert.match((result as { text: string }).text, /faster-whisper small\.en[\s\S]*quota used up/);
  assert.deepEqual(f.dispatched, ["measure", "fallback"]);
  assert.equal(f.files.size, 0);
});

test("a fault is checked by the second model", async () => {
  const f = fake({ whisper: answer("one three"), heard: "one three" });
  const result = await runAnalyze(f.io, { url: "https://x/a.mp3", script: "one two three" });
  assert.match((result as { text: string }).text, /missing 'two' \(2nd model agrees\)/);
  assert.deepEqual(f.dispatched, ["measure", "second"]);
});

test("long files are transcribed over several calls", async () => {
  let calls = 0;
  const f = fake({ chunks: 14, whisper: async () => { calls++; return { words: [{ word: "hi", start: 0, end: 1 }] }; } });
  const first = await runAnalyze(f.io, { url: "https://x/a.mp3" });
  assert.deepEqual(first, { status: "running", id: ID, step: "transcribing" });
  const second = await runAnalyze(f.io, { url: "https://x/a.mp3", id: ID });
  assert.equal(second.status, "done");
  assert.equal(calls, 14);
  assert.deepEqual(f.dispatched, ["measure"]);
});

test("bad input is refused", async () => {
  const f = fake({});
  await assert.rejects(runAnalyze(f.io, {}), /job_id or url/);
  await assert.rejects(runAnalyze(f.io, { url: "http://x" }), /https/);
  assert.notEqual(sibling(ID, 1), sibling(ID, 2));
});
