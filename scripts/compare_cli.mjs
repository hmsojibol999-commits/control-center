// Usage: node scripts/compare_cli.mjs <answers.json> <transcript.json> <media name in answers>
// Runs the script match on a real transcript and prints the differences next to the known faults.
import { readFileSync } from "node:fs";
import { compareToScript } from "../dist/compare.js";

const [answersPath, transcriptPath, name] = process.argv.slice(2);
const answers = JSON.parse(readFileSync(answersPath, "utf8"));
const transcript = JSON.parse(readFileSync(transcriptPath, "utf8"));
const result = compareToScript(answers.script, transcript.words);
console.log(`--- ${name} (${transcript.source}): ${result.matched}/${result.scriptWords} script words matched`);
console.log("known faults:", JSON.stringify((answers.files[name]?.faults ?? []).map((f) => `${f.type}:${f.script_word ?? f.heard_word}@${f.at ?? f.start}`)));
for (const d of result.diffs) {
  console.log(`  ${d.unsure ? "UNSURE" : "FAULT "} ${d.type} script=${d.scriptWord ?? "-"} heard=${d.heardWord ?? "-"} at ${d.at}s${d.why ? " (" + d.why + ")" : ""}`);
}
if (!result.diffs.length) console.log("  no differences");
