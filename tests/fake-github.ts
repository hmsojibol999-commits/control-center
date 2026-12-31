// Small in-memory GitHub: only the endpoints the repository and project tools use.
export type Repo = { id: number; private: boolean; default_branch: string; branches: Map<string, string> };
type Files = Record<string, string>;
type Commit = { files: Files; parents: string[]; message: string };

export class FakeGitHub {
  repos = new Map<string, Repo>();
  commits = new Map<string, Commit>();
  trees = new Map<string, Files>();
  writes: string[] = [];
  jobs: string[] = [];
  metaDown = false;
  private n = 0;

  private id(): string { return (++this.n).toString(16).padStart(7, "0") + "0".repeat(33); }

  commit(files: Files, parents: string[], message: string): string {
    const sha = this.id();
    this.commits.set(sha, { files, parents, message });
    return sha;
  }

  addRepo(full: string, opts: { private?: boolean; files?: Files; branches?: string[] } = {}): Repo {
    const sha = this.commit(opts.files ?? { "a.txt": "one\n" }, [], "init");
    const repo: Repo = { id: 1000 + this.repos.size, private: !!opts.private, default_branch: "main", branches: new Map() };
    for (const b of ["main", ...(opts.branches ?? [])]) repo.branches.set(b, sha);
    this.repos.set(full.toLowerCase(), repo);
    return repo;
  }

  files(full: string, branch: string): Files {
    return this.commits.get(this.repos.get(full.toLowerCase())!.branches.get(branch)!)!.files;
  }

  private find(repo: Repo, ref: string): string | undefined {
    return repo.branches.get(ref) ?? [...this.commits.keys()].find((s) => s.startsWith(ref));
  }

  private ancestors(sha: string): Set<string> {
    const seen = new Set<string>();
    const todo = [sha];
    while (todo.length) {
      const s = todo.pop()!;
      if (seen.has(s)) continue;
      seen.add(s);
      todo.push(...this.commits.get(s)!.parents);
    }
    return seen;
  }

  private diff(a: string, b: string) {
    const x = this.commits.get(a)!.files, y = this.commits.get(b)!.files;
    return Object.keys({ ...x, ...y }).filter((p) => x[p] !== y[p])
      .map((p) => ({ filename: p, status: !(p in x) ? "added" : !(p in y) ? "removed" : "modified", additions: 1, deletions: 0 }));
  }

  fetch = async (input: string | URL | Request, init: RequestInit = {}): Promise<Response> => {
    const url = new URL(String(input));
    const method = (init.method ?? "GET").toUpperCase();
    const json = (data: unknown, status = 200) => new Response(JSON.stringify(data), { status });
    const missing = () => json({ message: "Not Found" }, 404);
    const empty = () => new Response(null, { status: 204 });
    const body = typeof init.body === "string" ? JSON.parse(init.body) : {};
    const headers = (init.headers ?? {}) as Record<string, string>;
    if (method !== "GET") this.writes.push(`${method} ${url.pathname}`);
    if (url.host !== "api.github.com") return new Response("full log");
    if (url.pathname === "/user") return json({ login: headers.Authorization === "Bearer t2" ? "other" : "owner" });
    const m = url.pathname.match(/^\/repos\/([^/]+)\/([^/]+)(.*)$/);
    if (!m) return missing();
    const repo = this.repos.get(`${m[1]}/${m[2]}`.toLowerCase());
    if (!repo) return missing();
    const rest = decodeURIComponent(m[3]);
    let hit: RegExpMatchArray | null;

    if (rest === "") {
      if (this.metaDown) return json({ message: "down" }, 500);
      return json({ id: repo.id, name: m[2], private: repo.private, default_branch: repo.default_branch, archived: false });
    }
    if ((hit = rest.match(/^\/git\/ref\/heads\/(.+)$/))) {
      const sha = repo.branches.get(hit[1]);
      return sha ? json({ object: { sha } }) : missing();
    }
    if (rest === "/git/refs" && method === "POST") { repo.branches.set(body.ref.replace("refs/heads/", ""), body.sha); return json({}, 201); }
    if ((hit = rest.match(/^\/git\/refs\/heads\/(.+)$/))) {
      if (method === "DELETE") repo.branches.delete(hit[1]); else repo.branches.set(hit[1], body.sha);
      return json({});
    }
    if (rest.startsWith("/git/refs/tags/")) return empty();
    if (rest === "/git/commits" && method === "POST") {
      const sha = this.commit(this.trees.get(body.tree)!, body.parents, body.message);
      return json({ sha, html_url: "" }, 201);
    }
    if ((hit = rest.match(/^\/git\/commits\/(.+)$/))) {
      const c = this.commits.get(hit[1])!;
      this.trees.set(`t${hit[1]}`, c.files);
      return json({ sha: hit[1], tree: { sha: `t${hit[1]}` } });
    }
    if (rest === "/git/trees" && method === "POST") {
      const files: Files = { ...this.trees.get(body.base_tree)! };
      for (const e of body.tree) if (e.sha === null) delete files[e.path]; else files[e.path] = e.content;
      const sha = `t${this.id()}`;
      this.trees.set(sha, files);
      return json({ sha }, 201);
    }
    if ((hit = rest.match(/^\/git\/trees\/(.+)$/))) {
      const files = this.trees.get(hit[1]) ?? this.commits.get(this.find(repo, hit[1]) ?? "")?.files;
      return files ? json({ tree: Object.keys(files).map((path) => ({ path, type: "blob", sha: path, size: files[path].length })) }) : missing();
    }
    if (rest.startsWith("/contents/")) {
      const path = rest.slice("/contents/".length);
      const branch = body.branch ?? url.searchParams.get("ref") ?? repo.default_branch;
      const head = this.find(repo, branch);
      if (!head) return missing();
      const files = this.commits.get(head)!.files;
      if (method === "PUT" || method === "DELETE") {
        const next = { ...files };
        if (method === "DELETE") delete next[path]; else next[path] = Buffer.from(body.content, "base64").toString("utf8");
        repo.branches.set(branch, this.commit(next, [head], body.message));
        return json({});
      }
      if (path in files) {
        if (headers.Accept === "application/vnd.github.raw") return new Response(files[path]);
        return json({ content: Buffer.from(files[path]).toString("base64"), sha: path });
      }
      const list = Object.keys(files).filter((p) => p.startsWith(`${path}/`)).map((p) => ({ name: p.slice(path.length + 1) }));
      return list.length ? json(list) : missing();
    }
    if (rest === "/merges") {
      const base = repo.branches.get(body.base)!, head = this.find(repo, body.head)!;
      if (this.ancestors(base).has(head)) return empty();
      const files = { ...this.commits.get(base)!.files, ...this.commits.get(head)!.files };
      const sha = this.commit(files, [base, head], body.commit_message);
      repo.branches.set(body.base, sha);
      return json({ sha }, 201);
    }
    if ((hit = rest.match(/^\/compare\/(.+)\.\.\.(.+)$/))) {
      const a = this.find(repo, hit[1])!, b = this.find(repo, hit[2])!;
      const have = this.ancestors(a);
      const ahead = [...this.ancestors(b)].filter((s) => !have.has(s)).length;
      return json({ status: ahead ? "ahead" : "identical", ahead_by: ahead, behind_by: 0, files: ahead ? this.diff(a, b) : [] });
    }
    if (rest.endsWith("/check-runs")) return json({ check_runs: [] });
    if (rest === "/commits") {
      const sha = this.find(repo, url.searchParams.get("sha") ?? repo.default_branch)!;
      return json([{ sha, commit: { message: this.commits.get(sha)!.message, author: { name: "x", date: "2027-01-01T00:00:00Z" } } }]);
    }
    if ((hit = rest.match(/^\/commits\/(.+)$/))) {
      const sha = this.find(repo, hit[1]);
      return sha ? json({ sha, commit: { message: this.commits.get(sha)!.message }, files: [] }) : missing();
    }
    if ((hit = rest.match(/^\/actions\/workflows\/[^/]+\/dispatches$/))) {
      if (body.inputs?.job_id) this.jobs.push(body.inputs.job_id);
      return empty();
    }
    if (rest.startsWith("/actions/workflows/")) {
      return json({ workflow_runs: this.jobs.map((j, i) => ({ id: 100000 + i, display_title: `Claude exec ${j}`, status: "completed", conclusion: "success", html_url: "", created_at: "2027-01-01T00:00:00Z" })) });
    }
    if (rest === "/actions/runs") return json({ workflow_runs: [{ id: 1, display_title: "CI dev", status: "completed", conclusion: "success", head_branch: "dev", created_at: "2027-01-01T00:00:00Z", html_url: "" }] });
    if (rest.startsWith("/releases/tags/")) return json({ id: 1, body: "exit: 0\n---\nPASS test", assets: [{ name: "full.txt", url: "", browser_download_url: "https://example.invalid/full.txt" }] });
    return missing();
  };
}
