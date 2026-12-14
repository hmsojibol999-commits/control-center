// Pure helpers for the edit_media tool (project video-editor-engine). No Cloudflare or GitHub code here.
export const MEDIA_ID_RE = /^media-[0-9a-z-]{4,40}$/;
export const JOB_ID_RE = /^[a-f0-9]{32}$/;
export const MODES = ["probe", "transcribe", "render"];
export const PAYLOAD_MAX = 60_000;

export type StartArgs = { mode?: string; media_id?: string; payload?: string };

// Checks a start request before anything is dispatched. Throws a short message the user or Claude can act on.
export function checkStart(args: StartArgs): { mode: string; mediaId: string; payload: string } {
  const mode = args.mode ?? "";
  if (!MODES.includes(mode)) throw new Error("mode must be probe, transcribe or render.");
  const mediaId = args.media_id ?? "";
  if (!MEDIA_ID_RE.test(mediaId)) throw new Error("media_id must look like media-261213-ab12cd34ef56 (printed by termux_upload.sh).");
  const payload = args.payload ?? "{}";
  if (payload.length > PAYLOAD_MAX) throw new Error(`payload is ${payload.length} chars, max ${PAYLOAD_MAX}.`);
  let parsed: unknown;
  try { parsed = JSON.parse(payload); } catch { throw new Error("payload must be a JSON object written as text."); }
  if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) throw new Error("payload must be a JSON object written as text.");
  if (mode === "render") {
    const plan = (parsed as { plan?: unknown }).plan;
    if (typeof plan !== "object" || plan === null || Array.isArray(plan)) throw new Error("render needs payload.plan (an object).");
  }
  return { mode, mediaId, payload };
}

export type ResultFiles = { status: boolean; texts: string[]; images: string[]; others: string[] };

// Sorts the files one job stored in the draft (named result-<job id>-<name>) into what Claude can read.
export function resultFiles(assetNames: string[], id: string): ResultFiles {
  const prefix = `result-${id}-`;
  const mine = assetNames.filter((n) => n.startsWith(prefix)).map((n) => n.slice(prefix.length));
  const skipped = ["status.json", "transcript.json", "probe.json"];
  return {
    status: mine.includes("status.json"),
    texts: mine.filter((n) => /\.(txt|json)$/.test(n) && !skipped.includes(n)),
    images: mine.filter((n) => /\.jpg$/.test(n)),
    others: mine.filter((n) => !/\.(txt|json|jpg)$/.test(n)),
  };
}
