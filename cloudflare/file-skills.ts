// File skills: skills/<type>/<name>.md in the engine repo, read from GitHub (default ref) when list_toolbox asks for them.
// For skill:<name> the file wins, so a skill can be edited from the phone without a redeploy. skills.ts stays as the fallback:
// a missing file or any error returns undefined, so list_toolbox still serves the built-in text. Files exported from skills.ts hold
// '=== DIGEST ===' (long skills only) and '=== FULL ===' sections; a file without them (hand-written app skills) is returned whole.
import { ghJson, defRef, type RepoEnv } from "./repo-tools.js";
import { SKILLS, skillType } from "./skills.js";

const NAME_RE = /^[a-z0-9][a-z0-9_-]{0,59}$/i; // checked before a name goes into a GitHub path
const MAX_TEXT = 12_000;

type Entry = { name: string; type: string };

function b64dec(text: string): string {
  const bin = atob(text.replace(/\s/g, ""));
  return new TextDecoder().decode(Uint8Array.from(bin, (c) => c.charCodeAt(0)));
}

async function readDir(env: RepoEnv, path: string): Promise<Entry[]> {
  const list = await ghJson<Entry[]>(env, `/contents/${path}?ref=${encodeURIComponent(defRef(env))}`);
  return Array.isArray(list) ? list : [];
}

async function readFile(env: RepoEnv, path: string): Promise<string | undefined> {
  try {
    const f = await ghJson<{ content?: string }>(env, `/contents/${path}?ref=${encodeURIComponent(defRef(env))}`);
    return typeof f?.content === "string" ? b64dec(f.content) : undefined;
  } catch { return undefined; }
}

async function fileTypes(env: RepoEnv): Promise<string[]> {
  return (await readDir(env, "skills")).filter((e) => e.type === "dir" && NAME_RE.test(e.name)).map((e) => e.name);
}

const DMARK = "\n=== DIGEST ===\n";
const FMARK = "\n=== FULL ===\n";

// skill:<name> = digest (else the whole text); skill:<name>:full = the full text. Same rule as scripts/export-skills.mjs.
export function pickSkillText(text: string, full: boolean): string {
  const i = text.indexOf(FMARK);
  if (i < 0) return text;
  const d = text.indexOf(DMARK);
  if (!full && d >= 0 && d < i) return text.slice(d + DMARK.length, i);
  return text.slice(i + FMARK.length).replace(/\n$/, "");
}

// One line for the index: the 'Use when:' line, else the first line that is not a heading.
export function whenLine(text: string): string {
  const lines = text.split("\n").map((l) => l.trim()).filter(Boolean);
  const use = lines.find((l) => l.startsWith("Use when:"));
  return (use ?? lines.find((l) => !l.startsWith("#")) ?? "").replace(/^Use when:\s*/, "").slice(0, 120);
}

export async function fileSkillsText(env: RepoEnv, topic: string | undefined, builtin: string | undefined): Promise<string | undefined> {
  if (typeof topic !== "string") return undefined;
  try {
    if (topic === "skills") {
      const types = (await fileTypes(env)).filter((t) => !Object.keys(SKILLS).some((n) => skillType(n) === t));
      return types.length && builtin ? `${builtin}\nFile skills (GitHub, skills/<type>/): ${types.join(", ")}. List one with list_toolbox topic "skills:<type>".` : undefined;
    }
    if (topic.startsWith("skills:")) {
      const t = topic.slice(7).trim();
      if (!NAME_RE.test(t) || Object.keys(SKILLS).some((n) => skillType(n) === t)) return undefined;
      const files = (await readDir(env, `skills/${t}`)).filter((e) => e.type === "file" && e.name.endsWith(".md") && NAME_RE.test(e.name.slice(0, -3))).slice(0, 20);
      if (!files.length) return undefined;
      const lines = await Promise.all(files.map(async (f) => {
        const text = await readFile(env, `skills/${t}/${f.name}`);
        return `- ${f.name.slice(0, -3)}: ${text ? whenLine(text) : "(unreadable)"}`;
      }));
      return `SKILLS of type "${t}" (files in GitHub; read one with list_toolbox topic "skill:<name>"):\n${lines.join("\n")}`;
    }
    if (topic.startsWith("skill:")) {
      let name = topic.slice(6).trim();
      const full = name.endsWith(":full");
      if (full) name = name.slice(0, -5).trim();
      if (!NAME_RE.test(name)) return undefined;
      const found = await Promise.all((await fileTypes(env)).map((t) => readFile(env, `skills/${t}/${name}.md`)));
      const text = found.find((x) => typeof x === "string");
      if (!text) return undefined;
      const body = pickSkillText(text, full);
      return body.length > MAX_TEXT ? `${body.slice(0, MAX_TEXT)}\n[cut ${body.length - MAX_TEXT} chars: read skills/*/${name}.md]` : body;
    }
  } catch { return undefined; }
  return undefined;
}
