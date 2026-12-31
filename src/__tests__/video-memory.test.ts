import assert from "node:assert/strict";
import test from "node:test";
import { applyVideo, emptyChannel, openVideoLine } from "../video-memory-lib.js";

const day = "2026-12-23";
const word = (value: string) => ({ type: "word", value });

test("a used or reserved item cannot be taken again", () => {
  const c = emptyChannel();
  applyVideo(c, { action: "start", title: "one", items: [word("Discuss about")] }, day);
  assert.match(applyVideo(c, { action: "check", items: [word("discuss  about!")] }, day).text, /Already used/);
  applyVideo(c, { action: "done", improve: "faster hook" }, day);
  assert.throws(() => applyVideo(c, { action: "start", title: "two", items: [{ type: "grammar", value: "discuss about" }], better: "x" }, day), /Already used/);
});

test("the next agent sees the unfinished video; a second one cannot start", () => {
  const c = emptyChannel();
  applyVideo(c, { action: "start", title: "one", items: [word("apple")] }, day);
  applyVideo(c, { action: "save", next: "render" }, day);
  assert.match(openVideoLine(c), /one \| next: render/);
  assert.throws(() => applyVideo(c, { action: "start", title: "two", items: [word("pear")] }, day), /unfinished/);
  applyVideo(c, { action: "drop" }, day);
  assert.equal(openVideoLine(c), "");
  assert.equal(applyVideo(c, { action: "check", items: [word("apple")] }, day).text, "All new.");
});

test("each video must say how it beats the last one", () => {
  const c = emptyChannel();
  applyVideo(c, { action: "start", title: "one", items: [word("apple")] }, day);
  assert.throws(() => applyVideo(c, { action: "done" }, day), /improve/);
  applyVideo(c, { action: "done", improve: "bigger text" }, day);
  assert.throws(() => applyVideo(c, { action: "start", title: "two", items: [word("pear")] }, day), /bigger text/);
});

test("style lines are learned once and can be removed", () => {
  const c = emptyChannel();
  applyVideo(c, { action: "prefer", channel: "X", add: ["likes characters", "Likes characters"] }, day);
  assert.deepEqual(c.prefs, ["likes characters"]);
  applyVideo(c, { action: "prefer", remove: ["likes characters"] }, day);
  assert.deepEqual(c.prefs, []);
});

test("a random video is temporary and leaves the channel memory alone", () => {
  const c = emptyChannel();
  applyVideo(c, { action: "start", title: "ch", items: [word("apple")] }, day);
  applyVideo(c, { action: "start", title: "fun", random: true }, day);
  assert.match(openVideoLine(c), /RANDOM VIDEO: fun/);
  applyVideo(c, { action: "done", random: true }, day);
  assert.equal(c.temp, undefined);
  assert.equal(c.videos[0].status, "making");
  assert.deepEqual(c.used, []);
});

test("save and done without the flag reach the only open video", () => {
  const c = emptyChannel();
  applyVideo(c, { action: "start", title: "fun", random: true }, day);
  applyVideo(c, { action: "save", next: "render" }, day);
  assert.equal(c.temp?.next, "render");
  applyVideo(c, { action: "done" }, day);
  assert.equal(c.temp, undefined);
  assert.deepEqual(c.videos, []);
});
