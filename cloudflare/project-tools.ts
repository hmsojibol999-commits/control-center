// Resumable project progress, stored in the GitHub repo on the claude-state branch (so saving progress never triggers a deploy).
// Any Claude account connected to this MCP server can call project_resume and continue where the previous one stopped.
import type { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { ok, fail, ghJson, seg, defRef, headSha, repoEnv, type RepoEnv } from "./repo-tools.js";
import { SKILLS, skillType } from "./skills.js";
import { openVideoLine, type Channel } from "../src/video-memory-lib.js";
import { canAutoLog } from "../src/guard.js";
import { STATE_BRANCH, REPO_DIR, findState, createState, isStateOnly, type Io, type Place } from "../src/project-store.js";
import { codeHead } from "./dev-tools.js";

export const VIDEO_STATE = "video/channel.json";
// Work that belongs to no project: one temporary note for the next session, apart from the active-project pointer.
const HANDOFF = "handoff.json";

export const INSTRUCTIONS = [
  "DocuVideo MCP: video tools plus GitHub repo tools for the control-center repo. The rules live in files; this text only points to them.",
  "EVERY new session: call project_resume first (it shows the user's PROFILE, AGENT_CARD, plan, report, session notes, next step, commits, CI). Follow the card; read RULES.md, CAPABILITIES.md and other docs only by search or line range, as the task needs. Open your first reply with one short line: who the user is, which project, the next step.",
  "Project = any multi-step job (app, site, video, feature, update), in any repo (gh_create_repo and gh_* tools too). PLAN FIRST: call project_start as soon as planning begins (goal, plan = full what/why/how, tasks, session_notes); it saves stage 'planning'. Update plan by checkpoint. No editing until the user says yes: then checkpoint status active. A 'new repo project' works in a new repo (RULES.md 3a). If the user only says he will do a project later, add its name to WAITING.md and do NOT start it.",
  "Checkpoint with project_checkpoint after each meaningful chunk of work (about 70% of what fits in one go; not after tiny edits, not one huge block at the end), always before a long run or render and when a limit may hit. Send done ids, decision, next, report (REPLACES the old one: done, left, verified, not verified) and session_notes (REPLACES the old ones: user's wishes, decisions, warnings; short lines, never a transcript).",
  "Work on dev, never main. Use repo_outline and repo_search before repo_read, repo_commit edits for small changes, check (typecheck+build+test), ship when CI passes.",
  "Do all non-render work and every test you can run first, the real render last. A render of 2-3 minutes or more: start render_html once, do not poll, give the user the job_id and stop. After any audio/video render run analyze_media (full 32-hex job_id) before delivering; report only what it measured, 'unsure' stays unsure.",
  "VIDEO FROM A SCRIPT (or any video request): this is not a project to plan. Do not ask which skills. For a NEW video ask the user once what he wants (skill:best-video item 7), then build without more questions. First list_toolbox topic skill:best-video:full (it names the other skills to read), then follow skill:make-video. Mix HTML/FX graphics, charts, icons, pictures and clips per scene as each line needs; decide alone. The user never has to name a skill or say 'be serious'. Video memory: video_memory get first, start before building, save each step, done after; prefer when he shows a like or dislike.",
  "Recovery: if project_resume shows 'Changed since last checkpoint' or auto: log lines, the last agent stopped early. Verify (check or read the files), checkpoint, then go on; never redo committed work.",
  "Use the powers in CAPABILITIES.md before you say 'cannot'. Never guess: say 'not verified' or 'unsure'. A failure, a missing power or a tool that slowed you goes as ONE short line into GAPS.md in the same turn; do not build it unless asked. Your OWN weakness that you notice (guessed, forgot, misread, over-did) is not a gap: one line into WEAK_POINTS.md.",
  "Stay lean: name the exact files and any pending job_id in your checkpoint note.",
].join(" ");

type Task = { id: number; title: string; status: "todo" | "doing" | "done" | "blocked"; note?: string };
type State = {
  slug: string; name: string; goal: string; status: "planning" | "active" | "paused" | "done";
  created: string; updated: string; tasks: Task[]; decisions: string[]; next: string; last_sha?: string; log: string[];
  repo?: string; // repo the work happens in; missing = the engine repo
  notes?: string[]; // important points of the last chat with the user; replaced at every checkpoint
  plan?: string; // full what / why / how, written at project_start, replaceable at checkpoint
  report?: string; // latest progress report; replaced at every checkpoint that sends one
};

function b64enc(text: string): string {
  const bytes = new TextEncoder().encode(text);
  let bin = "";
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}
function b64dec(text: string): string {
  const bin = atob(text.replace(/\s/g, ""));
  return new TextDecoder().decode(Uint8Array.from(bin, (c) => c.charCodeAt(0)));
}
// Never cut silently: say that text is missing and where to read it.
function clip(text: string, max: number, file: string): string {
  return text.length > max ? `${text.slice(0, max)}\n[cut ${text.length - max} chars: read ${file}]` : text;
}

function slugify(name: string): string {
  return name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 60) || `p-${Date.now().toString(36)}`;
}
function pushLog(s: State, text: string): void {
  s.log.push(`${new Date().toISOString().slice(5, 16)} ${text.slice(0, 200)}`);
  if (s.log.length > 40) s.log.splice(0, s.log.length - 40);
}

let branchReady = false;
async function ensureBranch(env: RepoEnv): Promise<void> {
  if (branchReady) return;
  try {
    await headSha(env, STATE_BRANCH);
  } catch {
    const sha = await headSha(env, defRef(env));
    await ghJson(env, "/git/refs", { method: "POST", body: JSON.stringify({ ref: `refs/heads/${STATE_BRANCH}`, sha }) });
  }
  branchReady = true;
}

export async function readJson<T>(env: RepoEnv, path: string, branch: string = STATE_BRANCH): Promise<{ data: T; sha: string } | null> {
  try {
    const f = await ghJson<{ content: string; sha: string }>(env, `/contents/${seg(path)}?ref=${branch}`);
    return { data: JSON.parse(b64dec(f.content)) as T, sha: f.sha };
  } catch (e) {
    if (e instanceof Error && e.message.startsWith("GitHub 404")) return null;
    throw e;
  }
}

export async function writeJson(env: RepoEnv, path: string, data: unknown, sha: string | undefined, message: string, branch: string = STATE_BRANCH): Promise<void> {
  if (branch === STATE_BRANCH) await ensureBranch(env);
  await ghJson(env, `/contents/${seg(path)}`, {
    method: "PUT",
    body: JSON.stringify({ message, content: b64enc(JSON.stringify(data, null, 1)), branch, ...(sha ? { sha } : {}) }),
  });
}

// Commits in another repo carry [skip ci] so saving progress starts no build or deploy there.
const placeEnv = (env: RepoEnv, p: Place): RepoEnv => repoEnv(env, p.repo);
const store = (env: RepoEnv): Io => ({
  read: <T>(p: Place) => readJson<T>(placeEnv(env, p), p.path, p.branch),
  write: (p, data, sha, message) => writeJson(placeEnv(env, p), p.path, data, sha, p.repo ? `${message} [skip ci]` : message, p.branch),
});

async function mutate(env: RepoEnv, slug: string, fn: (s: State) => void): Promise<State> {
  for (let attempt = 0; ; attempt++) {
    const cur = await findState<State>(store(env), slug);
    if (!cur) throw new Error(`Project "${slug}" not found. Use project_start first.`);
    fn(cur.data);
    cur.data.updated = new Date().toISOString();
    try {
      await store(env).write(cur.place, cur.data, cur.sha, `state: ${slug}`);
      return cur.data;
    } catch (e) {
      const conflict = e instanceof Error && /GitHub (409|422)/.test(e.message);
      if (!conflict || attempt >= 2) throw e;
    }
  }
}

async function setActive(env: RepoEnv, slug: string): Promise<void> {
  const cur = await readJson<{ slug: string }>(env, "projects/_active.json");
  await writeJson(env, "projects/_active.json", { slug }, cur?.sha, `active: ${slug}`);
}

/** A finished project is removed so only unfinished work stays in the state branch. */
async function removeProject(env: RepoEnv, slug: string): Promise<void> {
  const active = await readJson<{ slug: string }>(env, "projects/_active.json");
  const found = await findState<State>(store(env), slug);
  if (found?.place.repo) {
    await ghJson(placeEnv(env, found.place), `/contents/${seg(found.place.path)}`, {
      method: "DELETE",
      body: JSON.stringify({ message: `finished: ${slug} [skip ci]`, sha: found.sha, branch: found.place.branch }),
    });
  }
  const paths = [`projects/${slug}.json`, ...(active?.data.slug === slug ? ["projects/_active.json"] : [])];
  for (const path of paths) {
    const cur = await readJson<unknown>(env, path);
    if (!cur) continue;
    await ghJson(env, `/contents/${seg(path)}`, {
      method: "DELETE",
      body: JSON.stringify({ message: `finished: ${slug}`, sha: cur.sha, branch: STATE_BRANCH }),
    });
  }
}

async function resolveSlug(env: RepoEnv, name?: string): Promise<string> {
  if (name) return slugify(name);
  const a = await readJson<{ slug: string }>(env, "projects/_active.json");
  if (a) return a.data.slug;
  let names = "none yet";
  try {
    const list = await ghJson<Array<{ name: string }>>(env, `/contents/projects?ref=${STATE_BRANCH}`);
    names = list.map((f) => f.name.replace(/\.json$/, "")).filter((n) => !n.startsWith("_")).join(", ") || names;
  } catch { /* no projects folder yet */ }
  throw new Error(`No active project. Pass name. Existing projects: ${names}. Or call project_start.`);
}

async function devSha(env: RepoEnv): Promise<string | undefined> {
  try { return await headSha(env, "dev"); } catch { return undefined; }
}

// Called by repo_commit and run_command so progress is recorded even if Claude forgets to checkpoint.
export async function autoLog(env: RepoEnv, text: string, repo: string = env.GH_REPO): Promise<void> {
  try {
    const a = await readJson<{ slug: string }>(env, "projects/_active.json");
    if (!a) return;
    const p = await findState<State>(store(env), a.data.slug);
    if (!p || !canAutoLog(p.data.status, p.data.repo ?? env.GH_REPO, repo)) return;
    await mutate(env, a.data.slug, (s) => pushLog(s, `auto: ${text}`));
  } catch { /* never block the real work */ }
}

async function summary(env: RepoEnv, slug: string, commits: number): Promise<string> {
  const cur = await findState<State>(store(env), slug);
  if (!cur) throw new Error(`Project "${slug}" not found.`);
  const s = cur.data;
  const where = cur.place.repo ? `repo ${cur.place.repo}: ${cur.place.path}, ref ${cur.place.branch}` : `${cur.place.path}, ref ${STATE_BRANCH}`;
  const code = repoEnv(env, s.repo); // commits and CI below come from the project's repo
  const done = s.tasks.filter((t) => t.status === "done").length;
  const mark = (t: Task) => (t.status === "done" ? "[done]" : `[${t.status}]`);
  // Done tasks are cut to 60 chars to save tokens; the full text stays in the state file.
  let cut = false;
  const all = s.tasks.map((t) => {
    const text = `${t.title}${t.note ? ` - ${t.note}` : ""}`;
    const long = t.status === "done" && text.length > 60;
    cut ||= long;
    return `  ${mark(t)} ${t.id}. ${long ? `${text.slice(0, 60)}...` : text}`;
  });
  if (cut) all.push(`  (full done-task text: repo_read ${where})`);
  const stage = s.status === "planning" ? ["", "PLANNING STAGE: work has NOT started. Finish the plan with the user; after his yes: project_checkpoint status active."] : [];
  const out = [`# ${s.name} [${s.status}] updated ${s.updated.slice(0, 16)}`, ...stage, "", "## PLAN", `Goal: ${s.goal}`, ...(s.plan ? ["", "What / why / how:", s.plan] : []), "", `## PROGRESS (${done}/${s.tasks.length} done, ${s.tasks.length - done} left)`, ...all];
  out.push("", "## SESSION NOTES (from the last chat with the user; follow them)", ...(s.notes?.length ? s.notes.map((n) => `  - ${n}`) : ["  (none saved)"]));
  if (s.report) out.push("", "## REPORT (latest progress report)", s.report);
  out.push("", "## NEXT", `  ${s.next || "(not set)"}`);
  if (s.decisions.length) out.push("", "## DECISIONS", ...(s.decisions.length > 30 ? [`  (${s.decisions.length - 30} older: repo_read ${where})`] : []), ...s.decisions.slice(-30).map((d) => `  - ${d}`));
  // Last 3 only to save tokens; the full log stays in the state file.
  if (s.log.length) out.push("", "## RECENT LOG", ...s.log.slice(-3).map((l) => `  ${l}`));
  out.push("", "## REPO" + (s.repo ? ` (${s.repo})` : ""));
  const branch = await headSha(code, "dev").then(() => "dev").catch(() => defRef(code));
  try {
    const list = await ghJson<Array<{ sha: string; commit: { message: string } }>>(code, `/commits?sha=${encodeURIComponent(branch)}&per_page=${commits}`);
    out.push(`Latest commits on ${branch}:`, ...list.map((c) => `  ${c.sha.slice(0, 7)} ${c.commit.message.split("\n")[0].slice(0, 90)}`));
    if (s.last_sha && list[0] && !list[0].sha.startsWith(s.last_sha.slice(0, 7))) {
      const cmp = await ghJson<{ ahead_by: number; files?: Array<{ filename: string; status: string }> }>(code, `/compare/${s.last_sha}...${branch}`);
      const all = (cmp.files ?? []).map((f) => f.filename);
      const changed = (cmp.files ?? []).filter((f) => !f.filename.startsWith(`${REPO_DIR}/`));
      if (isStateOnly(all)) out.push("No code changes since last checkpoint.");
      else out.push(`Changed since last checkpoint: ${cmp.ahead_by} commits, ${changed.length} files`,
        ...changed.slice(0, 15).map((f) => `  ${f.status[0].toUpperCase()} ${f.filename}`));
    } else if (s.last_sha) out.push("No code changes since last checkpoint.");
    if (list[0]) {
      const cr = await ghJson<{ check_runs: Array<{ name: string; status: string; conclusion: string | null }> }>(code, `/commits/${await codeHead(code, list[0].sha)}/check-runs?per_page=20`);
      out.push(`CI on ${branch} head: ${cr.check_runs.map((r) => `${r.name}=${r.conclusion ?? r.status}`).join(", ") || "no runs"}`);
    }
  } catch (e) { out.push(`(live repo check unavailable: ${e instanceof Error ? e.message.slice(0, 120) : e})`); }
  return out.join("\n");
}

// The user's profile (PROFILE.md) is shown first by project_resume, so every new session knows who he is.
async function profileText(env: RepoEnv): Promise<string> {
  for (const ref of ["dev", defRef(env)]) {
    try {
      const f = await ghJson<{ content: string }>(env, `/contents/PROFILE.md?ref=${encodeURIComponent(ref)}`);
      return `## PROFILE (who the user is; follow it)\n${clip(b64dec(f.content).trim(), 6000, "PROFILE.md")}\n\n`;
    } catch { /* try the next ref */ }
  }
  return "";
}

// POWERS.md (tool load queries + pitfalls) is shown under the profile, so a new chat does not rediscover the tools.
async function powersText(env: RepoEnv): Promise<string> {
  for (const ref of ["dev", defRef(env)]) {
    try {
      const f = await ghJson<{ content: string }>(env, `/contents/POWERS.md?ref=${encodeURIComponent(ref)}`);
      // Pitfalls (section 3) are read on demand; without that heading the whole file is shown.
      const text = b64dec(f.content).trim();
      const at = text.indexOf("\n## 3. Pitfalls");
      const shown = at > 0 ? `${text.slice(0, at).trimEnd()}\nBefore edit_media, media ids, fx, captions or run_command: read POWERS.md section 3 (pitfalls).` : text;
      return `## POWERS (tools: load with tool_search; full file POWERS.md)\n${clip(shown, 5000, "POWERS.md")}\n\n`;
    } catch { /* try the next ref */ }
  }
  return "";
}

// registry/repos.json 'active' = which repo we work in now; shown at the very top of project_resume.
async function activeRepoText(env: RepoEnv): Promise<string> {
  for (const ref of ["dev", defRef(env)]) {
    try {
      const f = await ghJson<{ content: string }>(env, `/contents/registry/repos.json?ref=${encodeURIComponent(ref)}`);
      const a = (JSON.parse(b64dec(f.content)) as { active?: { repo?: string; phase?: string } }).active;
      if (a?.repo) return `## ACTIVE REPO: ${a.repo}${a.phase ? ` | phase: ${a.phase}` : ""}\n(First reply line shows repo + branch.)\n\n`;
    } catch { /* try the next ref */ }
  }
  return "";
}

async function saveHandoff(env: RepoEnv, text: string): Promise<string> {
  const cur = await readJson<unknown>(env, HANDOFF);
  if (text.trim()) {
    await writeJson(env, HANDOFF, { text, updated: new Date().toISOString() }, cur?.sha, "handoff");
    return "Handoff saved. When that work is finished, ask the user to delete it.";
  }
  if (!cur) return "No handoff to delete.";
  await ghJson(env, `/contents/${seg(HANDOFF)}`, { method: "DELETE", body: JSON.stringify({ message: "handoff done", sha: cur.sha, branch: STATE_BRANCH }) });
  return "Handoff deleted.";
}

async function handoffText(env: RepoEnv): Promise<string> {
  try {
    const h = await readJson<{ text: string; updated: string }>(env, HANDOFF);
    return h ? `## HANDOFF (temporary, no project; saved ${h.data.updated.slice(0, 16)})\n${h.data.text}\nIf this work is finished, ask the user to delete it; after his yes: project_checkpoint handoff "".\n\n` : "";
  } catch { return ""; }
}

// A half-made video is shown to the next agent too.
async function videoText(env: RepoEnv): Promise<string> {
  try {
    const v = await readJson<Channel>(env, VIDEO_STATE);
    return v ? openVideoLine(v.data) : "";
  } catch { return ""; }
}

// AGENT_CARD.md (short start rules) plus the skill names; skill bodies load on demand.
async function cardText(env: RepoEnv): Promise<string> {
  const skills = `Skills (list_toolbox topic 'skill:<name>', several: 'skill:a,b'): ${Object.keys(SKILLS).filter((n) => skillType(n) === "core").join(", ")}. Other types: topic 'skills:video' (${Object.keys(SKILLS).filter((n) => skillType(n) !== "core").length} skills). App and game skills are files in GitHub: list_toolbox topic 'skills' names their types.\n\n`;
  for (const ref of ["dev", defRef(env)]) {
    try {
      const f = await ghJson<{ content: string }>(env, `/contents/AGENT_CARD.md?ref=${encodeURIComponent(ref)}`);
      return `${clip(b64dec(f.content).trim(), 5000, "AGENT_CARD.md")}\n${skills}`;
    } catch { /* try the next ref */ }
  }
  return skills;
}

export function registerProjectTools(server: McpServer, env: RepoEnv): void {
  server.registerTool("project_start", {
    description: "New project in stage 'planning': name, goal, plan (what/why/how), tasks.",
    inputSchema: {
      name: z.string().min(1).max(100),
      goal: z.string().min(1).max(2000),
      tasks: z.array(z.string().min(1).max(200)).max(150).default([]),
      session_notes: z.array(z.string().min(1).max(300)).max(25).optional().describe("Chat points the tasks do not hold"),
      plan: z.string().min(1).max(20000),
      repo: z.string().max(100).optional(),
    },
  }, async ({ name, goal, tasks, session_notes, plan, repo }) => {
    try {
      const slug = slugify(name);
      if (await readJson<unknown>(env, `projects/${slug}.json`)) throw new Error(`Project "${slug}" already exists. Use project_resume.`);
      const now = new Date().toISOString();
      const state: State = {
        slug, name, goal, repo: repo || env.GH_REPO, status: "planning", created: now, updated: now,
        tasks: tasks.map((title, i) => ({ id: i + 1, title, status: "todo" as const })),
        decisions: [], next: "Agree the plan with the user, then checkpoint status active", last_sha: await devSha(repoEnv(env, repo)), log: [], notes: session_notes ?? [], plan,
      };
      const warning = await createState(store(env), slug, state, state.repo, env.GH_REPO);
      await setActive(env, slug);
      return ok(`Saved plan of "${slug}" (${tasks.length} tasks), stage planning. Do not edit yet: after the user's yes, project_checkpoint status active.${warning ? ` ${warning}` : ""}`);
    } catch (e) { return fail(e); }
  });

  server.registerTool("project_checkpoint", {
    description: "Save progress. report and session_notes replace the old ones. Call after each meaningful chunk, not tiny edits.",
    inputSchema: {
      name: z.string().max(100).optional().describe("Default: the active project"),
      done: z.array(z.number().int()).optional(),
      doing: z.array(z.number().int()).optional(),
      blocked: z.array(z.number().int()).optional(),
      add_tasks: z.array(z.string().min(1).max(200)).max(60).optional(),
      decision: z.string().max(300).optional(),
      next: z.string().max(300).optional(),
      note: z.string().max(200).optional(),
      session_notes: z.array(z.string().min(1).max(300)).max(25).optional().describe("Full list; REPLACES old notes"),
      report: z.string().max(6000).optional().describe("Progress report; replaces the old one"),
      add_session_note: z.string().min(1).max(300).optional(),
      status: z.enum(["planning", "active", "paused", "done"]).optional(),
      plan: z.string().min(1).max(20000).optional().describe("Replaces the plan"),
      repo: z.string().max(100).optional(),
      handoff: z.string().max(3000).optional().describe("Work with no project: temporary note, all else ignored; \"\" deletes (after user's yes)"),
    },
  }, async (a) => {
    try {
      if (a.handoff !== undefined) return ok(await saveHandoff(env, a.handoff));
      const slug = await resolveSlug(env, a.name);
      const found = await findState<State>(store(env), slug);
      const sha = await devSha(repoEnv(env, a.repo || found?.data.repo));
      const missing: number[] = [];
      let notesFull = false;
      const s = await mutate(env, slug, (st) => {
        if ((a.status ?? st.status) === "planning" && (a.done?.length || a.doing?.length)) throw new Error("Still planning: get the user's yes and pass status active first.");
        if (a.plan) st.plan = a.plan;
        if (a.repo) st.repo = a.repo;
        const set = (ids: number[] | undefined, status: Task["status"]) => {
          for (const id of ids ?? []) {
            const t = st.tasks.find((x) => x.id === id);
            if (t) t.status = status; else missing.push(id);
          }
        };
        set(a.done, "done"); set(a.doing, "doing"); set(a.blocked, "blocked");
        for (const title of a.add_tasks ?? []) st.tasks.push({ id: Math.max(0, ...st.tasks.map((x) => x.id)) + 1, title, status: "todo" });
        if (a.decision) { st.decisions.push(a.decision); }
        if (a.next !== undefined) st.next = a.next;
        if (st.status === "planning" && a.status === "active" && a.next === undefined) st.next = st.tasks.find((t) => t.status !== "done")?.title ?? "";
        if (a.status) st.status = a.status;
        if (a.note) pushLog(st, a.note);
        if (a.session_notes) st.notes = a.session_notes;
        if (a.add_session_note) {
          // Never drop an old note silently: when full, say so and let the caller rewrite the list.
          if ((st.notes?.length ?? 0) >= 25) notesFull = true;
          else st.notes = [...(st.notes ?? []), a.add_session_note];
        }
        if (a.report) st.report = a.report;
        if (sha) st.last_sha = sha;
      });
      if (s.status === "done") {
        await removeProject(env, slug);
        return ok(`Finished ${slug}: state file deleted, only unfinished projects are kept.`);
      }
      if (a.name) await setActive(env, slug).catch(() => undefined);
      const done = s.tasks.filter((t) => t.status === "done").length;
      return ok(`Saved ${slug}: ${done}/${s.tasks.length} done. Next: ${s.next || "(not set)"}${missing.length ? `. Unknown task ids ignored: ${missing.join(",")}` : ""}${notesFull ? ". Note NOT added (25 max): send session_notes with the full new list" : ""}`);
    } catch (e) { return fail(e); }
  });

  server.registerTool("project_resume", {
    description: "Resume a project: shows PROFILE, plan, report, session notes, decisions, next step, log, commits, changes since the last checkpoint, CI. Call it first in every session.",
    inputSchema: {
      name: z.string().max(100).optional().describe("Default: the active project"),
      commits: z.number().int().min(1).max(15).default(5),
    },
  }, async ({ name, commits }) => {
    const head = (await activeRepoText(env)) + (await profileText(env)) + (await handoffText(env));
    let profile = "";
    try {
      const slug = await resolveSlug(env, name);
      // A paused project that was not asked for by name gets a short notice, not the whole report.
      const cur = name ? null : await findState<State>(store(env), slug);
      if (cur?.data.status === "paused") {
        return ok(`${head}${await videoText(env)}# ${cur.data.name} [paused]\nThe user paused this project: do not work on it, tell him it is paused. Only if he asks for it: project_resume name "${slug}".`);
      }
      profile = head + (await cardText(env)) + (await powersText(env)) + (await videoText(env));
      const text = await summary(env, slug, commits);
      if (name) await setActive(env, slug).catch(() => undefined);
      return ok(`${profile}${text}`);
    } catch (e) {
      if (e instanceof Error && e.message.startsWith("No active project")) return ok(`${head}${await cardText(env)}${await powersText(env)}${await videoText(env)}${e.message}\nPlanned projects wait in WAITING.md (do not start one unless the user says so).`);
      return fail(e);
    }
  });
}
