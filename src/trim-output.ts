// Pure default view of a command_result body: first 20 + last 80 lines (no network code here).
// claude-exec.yml may already have cut the middle and left "… [N lines cut] …":
// those N lines are hidden too, and the marker line itself is not an output line.
export function trimOutput(body: string): string {
  const lines = body.split("\n");
  if (lines.length <= 120) return body;
  const middle = lines.slice(20, -80);
  let hidden = middle.length;
  for (const line of middle) {
    const cutBefore = /^… \[(\d+) lines cut\] …$/.exec(line);
    if (cutBefore) { hidden += Number(cutBefore[1]) - 1; break; }
  }
  return [...lines.slice(0, 20), `...[${hidden} lines hidden: use grep, tail or head]`, ...lines.slice(-80)].join("\n");
}
