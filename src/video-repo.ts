// Which repository runs the video work (render, analyze, edit, kaggle, screenshot, releases).
// VIDEO_REPO unset, empty or equal to GH_REPO -> the same env comes back (one-repo setup, the old behaviour).
// Otherwise a copy of the env with GH_REPO swapped: same owner, same token.
// Repo tools, project state, accounts and skills stay on the control repo (GH_REPO) and do not use this.
const REPO_NAME_RE = /^[A-Za-z0-9._-]{1,100}$/;

export function videoRepo<E extends { GH_REPO: string; VIDEO_REPO?: string }>(env: E): E {
  const name = (env.VIDEO_REPO ?? "").trim();
  if (!name || name === env.GH_REPO) return env;
  if (!REPO_NAME_RE.test(name) || /^\.+$/.test(name)) throw new Error("Bad VIDEO_REPO name.");
  return { ...env, GH_REPO: name };
}
