// Where a project's state lives. Engine projects: claude-state branch of the engine repo.
// Other repos: .project/<slug>.json on that repo's dev; the engine keeps only a pointer {slug, stateRepo}.
export const STATE_BRANCH = "claude-state";
export const REPO_BRANCH = "dev";
export const REPO_DIR = ".project";

export type Place = { repo?: string; path: string; branch: string }; // repo missing = engine repo
export type Io = {
  read<T>(place: Place): Promise<{ data: T; sha: string } | null>;
  write(place: Place, data: unknown, sha: string | undefined, message: string): Promise<void>;
};

const enginePlace = (slug: string): Place => ({ path: `projects/${slug}.json`, branch: STATE_BRANCH });
const repoPlace = (slug: string, repo: string): Place => ({ repo, path: `${REPO_DIR}/${slug}.json`, branch: REPO_BRANCH });

export async function findState<T>(io: Io, slug: string): Promise<{ data: T; sha: string; place: Place } | null> {
  const local = await io.read<T & { stateRepo?: string }>(enginePlace(slug));
  if (!local) return null;
  const repo = local.data.stateRepo;
  if (!repo) return { ...local, place: enginePlace(slug) }; // old and engine projects: full state is here
  const place = repoPlace(slug, repo);
  const remote = await io.read<T>(place);
  if (!remote) throw new Error(`State of "${slug}" not found: ${repo} ${place.branch}:${place.path}`);
  return { ...remote, place };
}

/** Saves a new project. Returns a warning when the repo could not take it and the engine keeps it instead. */
export async function createState(io: Io, slug: string, data: unknown, repo: string | undefined, engineRepo: string): Promise<string | undefined> {
  const message = `start: ${slug}`;
  if (repo && repo.toLowerCase() !== engineRepo.toLowerCase()) {
    try {
      await io.write(repoPlace(slug, repo), data, undefined, message);
    } catch (e) {
      await io.write(enginePlace(slug), data, undefined, message);
      return `Could not save in ${repo} ${REPO_BRANCH} (${e instanceof Error ? e.message.slice(0, 100) : e}); saved in ${engineRepo} instead.`;
    }
    await io.write(enginePlace(slug), { slug, stateRepo: repo }, undefined, message);
    return undefined;
  }
  await io.write(enginePlace(slug), data, undefined, message);
  return undefined;
}

export const isStateOnly = (files: string[]): boolean => files.length > 0 && files.every((f) => f.startsWith(`${REPO_DIR}/`));
