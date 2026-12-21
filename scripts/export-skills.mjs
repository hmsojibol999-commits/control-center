// Export the built-in skills (cloudflare/skills.ts + skill-digests.ts) to skills/<type>/<name>.md (task 15).
// Lossless and repeatable: it re-reads every file it wrote and compares it with the source.
// Existing files are kept (a phone edit wins); pass --force to overwrite them.
// The sources are parsed with the same layout that src/__tests__/skills.test.ts guards.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const root = process.cwd();
const force = process.argv.includes("--force");
const skillsSrc = readFileSync(join(root, "cloudflare", "skills.ts"), "utf8");
const digestSrc = readFileSync(join(root, "cloudflare", "skill-digests.ts"), "utf8");
const evalLit = (s) => new Function("return `" + s + "`")(); // a template literal as the Worker sees it
const evalStr = (s) => new Function("return " + s)();

const coreM = skillsSrc.match(/const CORE = new Set\(\[([^\]]*)\]\)/);
if (!coreM) throw new Error("CORE set not found in skills.ts");
const CORE = new Set([...coreM[1].matchAll(/"([a-z-]+)"/g)].map((m) => m[1]));

const footM = digestSrc.match(/const FOOT = \(n: string\) => `([\s\S]*?)`;/);
if (!footM) throw new Error("FOOT not found in skill-digests.ts");
const FOOT = new Function("n", "return `" + footM[1] + "`");

const entries = [...skillsSrc.matchAll(/^ {2}"([a-z-]+)": \{\n {4}when: "([^"\n]+)",\n {4}body: `([\s\S]*?)`,\n {2}\},/gm)]
  .map((m) => ({ name: m[1], when: evalStr(`"${m[2]}"`), body: evalLit(m[3]) }));
const keyCount = [...skillsSrc.matchAll(/^ {2}"([a-z-]+)": \{$/gm)].length;
if (!entries.length || keyCount !== entries.length) throw new Error(`skills layout: ${keyCount} keys, ${entries.length} entries`);

const digests = {};
for (const m of digestSrc.matchAll(/^ {2}"([a-z-]+)": \[\n([\s\S]*?)\n {2}\],$/gm)) {
  const lines = m[2].split("\n").map((l) => evalStr(l.trim().replace(/,$/, "")));
  digests[m[1]] = lines.join("\n") + FOOT(m[1]);
}
const digestKeys = [...digestSrc.matchAll(/^ {2}"([a-z-]+)": \[$/gm)].length;
if (Object.keys(digests).length !== digestKeys) throw new Error(`digests: parsed ${Object.keys(digests).length} of ${digestKeys}`);

const D = "\n=== DIGEST ===\n";
const F = "\n=== FULL ===\n";
const trim = (s) => s.replace(/\n$/, "");
const build = (e) => `# ${e.name}\nUse when: ${e.when}\n` + (digests[e.name] ? D + digests[e.name] : "") + F + e.body + "\n";
// Same reading rule as pickSkillText in cloudflare/file-skills.ts.
function pick(text, full) {
  const i = text.indexOf(F);
  if (i < 0) return text;
  const d = text.indexOf(D);
  if (!full && d >= 0 && d < i) return text.slice(d + D.length, i);
  return trim(text.slice(i + F.length));
}

let written = 0;
let kept = 0;
const counts = {};
for (const e of entries) {
  if (e.body.includes(F) || e.body.includes(D) || (digests[e.name] ?? "").includes(F)) throw new Error(`${e.name}: text contains a marker line`);
  const type = CORE.has(e.name) ? "core" : "video";
  counts[type] = (counts[type] ?? 0) + 1;
  const dir = join(root, "skills", type);
  const file = join(dir, `${e.name}.md`);
  if (existsSync(file) && !force) { kept++; continue; }
  mkdirSync(dir, { recursive: true });
  writeFileSync(file, build(e));
  const back = readFileSync(file, "utf8");
  if (pick(back, true) !== trim(e.body)) throw new Error(`${e.name}: full text differs after writing`);
  const want = digests[e.name] ?? trim(e.body);
  if (pick(back, false) !== want) throw new Error(`${e.name}: digest text differs after writing`);
  if (!back.startsWith(`# ${e.name}\nUse when: `)) throw new Error(`${e.name}: header wrong`);
  written++;
}
console.log(`skills: ${entries.length} built-in (${Object.entries(counts).map(([t, n]) => `${t} ${n}`).join(", ")}), digests ${Object.keys(digests).length}, written ${written}, kept ${kept}`);
