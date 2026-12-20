import assert from "node:assert/strict";
import test from "node:test";
import { videoRepo } from "../video-repo.js";

const base = { GH_REPO: "control-center", GH_OWNER: "owner", GH_TOKEN: "tok" };

test("no VIDEO_REPO: the same env comes back (one-repo setup)", () => {
  assert.equal(videoRepo(base), base);
  assert.equal(videoRepo({ ...base, VIDEO_REPO: "" }).GH_REPO, "control-center");
  assert.equal(videoRepo({ ...base, VIDEO_REPO: "   " }).GH_REPO, "control-center");
});

test("VIDEO_REPO swaps only the repo; owner and token stay; the original is not changed", () => {
  const env = { ...base, VIDEO_REPO: "video-engine" };
  const video = videoRepo(env);
  assert.equal(video.GH_REPO, "video-engine");
  assert.equal(video.GH_OWNER, "owner");
  assert.equal(video.GH_TOKEN, "tok");
  assert.equal(env.GH_REPO, "control-center");
});

test("VIDEO_REPO equal to GH_REPO returns the env untouched", () => {
  const env = { ...base, VIDEO_REPO: "control-center" };
  assert.equal(videoRepo(env), env);
});

test("bad repo names are rejected", () => {
  for (const bad of ["../x", "a/b", "..", ".", "x y", "a".repeat(101), "a?b"]) {
    assert.throws(() => videoRepo({ ...base, VIDEO_REPO: bad }), /Bad VIDEO_REPO/, bad);
  }
});
