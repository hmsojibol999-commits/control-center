// Pure helpers for the repo_onboard tool. No Worker imports, so node --test can run them.
export type Stack = "python" | "node";

// Top-level files only: that is where requirements.txt / package.json live in our repos.
export function detectStack(paths: string[]): Stack | undefined {
  if (paths.includes("requirements.txt") || paths.includes("pyproject.toml")) return "python";
  if (paths.includes("package.json")) return "node";
  return undefined;
}

// Job names match what ship's ci_check expects: "Python tests" and "Typecheck and test".
export function ciTemplate(stack: Stack, defaultBranch: string): string {
  const head = [
    "name: CI",
    "run-name: CI ${{ github.ref_name }}",
    "",
    `# Checks every push to dev and every pull request into ${defaultBranch}. Written by repo_onboard.`,
    "on:",
    "  push:",
    "    branches: [dev]",
    "  pull_request:",
    `    branches: [${JSON.stringify(defaultBranch)}]`,
    "",
    "permissions:",
    "  contents: read",
    "",
    "jobs:",
  ];
  const python = [
    "  python:",
    "    name: Python tests",
    "    runs-on: ubuntu-24.04",
    "    timeout-minutes: 15",
    "    steps:",
    "      - uses: actions/checkout@v7",
    "      - uses: actions/setup-python@v6",
    "        with:",
    "          python-version: \"3.12\"",
    "      - name: Install",
    "        run: |",
    "          python -m pip install -q pytest",
    "          for f in requirements.txt requirements-dev.txt; do",
    "            if [ -f \"$f\" ]; then pip install -q -r \"$f\"; fi",
    "          done",
    "      - name: Test (exit 5 = no tests yet, allowed)",
    "        run: |",
    "          pytest -q || [ $? -eq 5 ]",
  ];
  const node = [
    "  check:",
    "    name: Typecheck and test",
    "    runs-on: ubuntu-24.04",
    "    timeout-minutes: 15",
    "    steps:",
    "      - uses: actions/checkout@v7",
    "      - uses: actions/setup-node@v7",
    "        with:",
    "          node-version: \"22\"",
    "      - name: Install",
    "        run: |",
    "          if [ -f package-lock.json ]; then npm ci --no-audit --no-fund; else npm install --no-audit --no-fund; fi",
    "      - run: npm run build --if-present",
    "      - run: npm test --if-present",
  ];
  return `${[...head, ...(stack === "python" ? python : node)].join("\n")}\n`;
}

export function checksFor(stack: Stack | undefined): string {
  if (stack === "python") return "run_command setup python: pip install -r requirements.txt, pytest (not verified)";
  if (stack === "node") return "run_command setup node: npm ci, build, test (not verified)";
  return "the repo's own build workflow; read with gh_runs (not verified)";
}

export type RegistryEntry = { types: string[]; role: string; checks: string };

// Adds one line to registry/repos.json without reformatting the rest. undefined = the repo is already there.
export function registryAdd(text: string, repo: string, entry: RegistryEntry): string | undefined {
  const data = JSON.parse(text) as { repos?: Record<string, unknown> };
  if (data.repos && Object.prototype.hasOwnProperty.call(data.repos, repo)) return undefined;
  const marker = "\n  },\n  \"unclassified\"";
  const at = text.indexOf(marker);
  if (at < 0) throw new Error("registry/repos.json layout changed; add the repo line by hand.");
  const types = `[${entry.types.map((t) => JSON.stringify(t)).join(", ")}]`;
  const line = `    ${JSON.stringify(repo)}: { "types": ${types}, "role": ${JSON.stringify(entry.role)}, "checks": ${JSON.stringify(entry.checks)} }`;
  const next = `${text.slice(0, at)},\n${line}${text.slice(at)}`;
  JSON.parse(next); // throws if the result is not valid JSON; nothing is written then
  return next;
}

export function contextSkeleton(repo: string, type: string, role: string, checks: string): string {
  return [
    `# ${repo}`,
    "",
    `- Type: ${type}. ${role}`,
    "- Work on dev, never main. Read HANDOFF.md and README.md first if they exist.",
    `- Check: ${checks}`,
    "- Set up by repo_onboard. Nothing here was run: say 'not verified' until a command proves it.",
    "",
  ].join("\n");
}
