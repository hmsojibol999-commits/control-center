// Rules of the video channel memory (no I/O). State lives in claude-state: video/channel.json.
export type Item = { type: string; value: string };
export type Video = { title: string; date: string; status: "making" | "done"; items: Item[]; next?: string; job_id?: string; better?: string; improve?: string };
// temp = a random (non-channel) video: progress only, no used-word list, removed when finished.
export type Temp = { title: string; date: string; next?: string; job_id?: string };
export type Channel = { channel: string; prefs: string[]; used: Item[]; videos: Video[]; temp?: Temp };
export type Args = { action: string; title?: string; items?: Item[]; next?: string; job_id?: string; better?: string; improve?: string; channel?: string; add?: string[]; remove?: string[]; random?: boolean };

export const emptyChannel = (): Channel => ({ channel: "", prefs: [], used: [], videos: [] });

// The same word counts as used whatever its type, case or punctuation.
const key = (v: string) => v.toLowerCase().replace(/[’']/g, "").replace(/[^a-z0-9\u0980-\u09ff]+/g, " ").trim();
const making = (c: Channel) => c.videos.find((v) => v.status === "making");
const lastDone = (c: Channel) => [...c.videos].reverse().find((v) => v.status === "done");

function taken(c: Channel, items: Item[]): string[] {
  const have = new Set([...c.used, ...(making(c)?.items ?? [])].map((i) => key(i.value)));
  const out: string[] = [];
  for (const i of items) {
    if (have.has(key(i.value))) out.push(i.value);
    have.add(key(i.value));
  }
  return out;
}

export function openVideoLine(c: Channel): string {
  const v = making(c);
  const line = (label: string, x: { title: string; next?: string }) => `## ${label}: ${x.title} | next: ${x.next ?? "(not saved)"} (details: video_memory get)\n\n`;
  return (v ? line("UNFINISHED VIDEO", v) : "") + (c.temp ? line("UNFINISHED RANDOM VIDEO", c.temp) : "");
}

function show(c: Channel): string {
  const v = making(c);
  const last = lastDone(c);
  const byType = new Map<string, string[]>();
  for (const i of c.used) byType.set(i.type, [...(byType.get(i.type) ?? []), i.value]);
  return [
    `Channel: ${c.channel || "(not set: ask the user once, then prefer)"}`,
    "Style the user likes / dislikes:",
    ...(c.prefs.length ? c.prefs.map((p) => `  - ${p}`) : ["  (nothing learned yet)"]),
    v ? `UNFINISHED: ${v.title} | items: ${v.items.map((i) => i.value).join(", ")} | next: ${v.next ?? "(not saved)"}${v.job_id ? ` | job ${v.job_id}` : ""}` : "No unfinished video.",
    c.temp ? `UNFINISHED RANDOM: ${c.temp.title} | next: ${c.temp.next ?? "(not saved)"}${c.temp.job_id ? ` | job ${c.temp.job_id}` : ""}` : "",
    last?.improve ? `The next video must improve: ${last.improve}` : "",
    `Recent videos: ${c.videos.slice(-5).map((x) => x.title).join("; ") || "none"}`,
    "Already used (never again):",
    ...[...byType].map(([type, values]) => `  ${type}: ${values.join(", ")}`),
  ].filter(Boolean).join("\n");
}

/** Applies one action. changed=false means nothing must be written. Throws with a clear reason. */
export function applyVideo(c: Channel, a: Args, today: string): { changed: boolean; text: string } {
  const v = making(c);
  if (a.action === "get") return { changed: false, text: show(c) };
  if (a.action === "check") {
    const t = taken(c, a.items ?? []);
    return { changed: false, text: t.length ? `Already used: ${t.join(", ")}` : "All new." };
  }
  if (a.action === "prefer") {
    if (a.channel) c.channel = a.channel;
    const drop = new Set((a.remove ?? []).map(key));
    c.prefs = c.prefs.filter((p) => !drop.has(key(p)));
    for (const p of a.add ?? []) if (!c.prefs.some((x) => key(x) === key(p))) c.prefs.push(p);
    return { changed: true, text: `Saved. ${c.prefs.length} style lines.` };
  }
  // Without the flag, save/done/drop still reach a random video when no channel video is open.
  const random = a.random || (!v && !!c.temp && a.action !== "start");
  if (random) {
    if (a.action === "start") {
      if (c.temp) throw new Error(`Random video "${c.temp.title}" is unfinished: continue it, or drop it if the user says so.`);
      if (!a.title) throw new Error("start needs title.");
      c.temp = { title: a.title, date: today, next: a.next, job_id: a.job_id };
      return { changed: true, text: "Started a random video (temporary memory)." };
    }
    const t = c.temp;
    if (!t) throw new Error("No unfinished random video. Use start with random:true.");
    if (a.action === "save") {
      if (a.next) t.next = a.next;
      if (a.job_id) t.job_id = a.job_id;
      return { changed: true, text: "Saved." };
    }
    if (a.action === "done" || a.action === "drop") {
      delete c.temp;
      return { changed: true, text: `Removed the memory of "${t.title}".` };
    }
    throw new Error(`Unknown action ${a.action}.`);
  }
  if (a.action === "start") {
    if (v) throw new Error(`"${v.title}" is unfinished: continue it, or drop it if the user says so.`);
    if (!a.title || !a.items?.length) throw new Error("start needs title and items.");
    const t = taken(c, a.items);
    if (t.length) throw new Error(`Already used: ${t.join(", ")}. Pick new ones.`);
    const need = lastDone(c)?.improve;
    if (need && !a.better) throw new Error(`Send better: how this video improves on the last one (${need}).`);
    c.videos.push({ title: a.title, date: today, status: "making", items: a.items, next: a.next, better: a.better });
    return { changed: true, text: "Started; items reserved. Use save after each step." };
  }
  if (!v) throw new Error("No unfinished video. Use start.");
  if (a.job_id) v.job_id = a.job_id;
  if (a.action === "save") {
    if (a.next) v.next = a.next;
    return { changed: true, text: "Saved." };
  }
  if (a.action === "drop") {
    c.videos.splice(c.videos.indexOf(v), 1);
    return { changed: true, text: `Dropped "${v.title}"; its items are free again.` };
  }
  if (a.action === "done") {
    if (!a.improve) throw new Error("done needs improve: what the next video should do better.");
    v.status = "done";
    v.improve = a.improve;
    delete v.next;
    c.used.push(...v.items);
    return { changed: true, text: `Done: ${v.title}. ${v.items.length} items added to the used list.` };
  }
  throw new Error(`Unknown action ${a.action}.`);
}
