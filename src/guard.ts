// Lock for the live branch: tools work on dev, and only ship (with passing CI) may change main.
export const WORK_BRANCH = "dev";
export const CI_CHECK = "Typecheck and test";

export const shortBranch = (name: string): string => name.trim().replace(/^(refs\/)?heads\//, "");

export function assertWritable(branch: string, main: string): void {
  if (shortBranch(branch) === shortBranch(main)) {
    throw new Error(`${main} is locked. Work on ${WORK_BRANCH}, then use ship.`);
  }
}

type CheckRun = { name: string; status: string; conclusion: string | null };

// Automatic log lines go only into a project that is being worked on, and only for work in that
// project's repo. The active pointer alone is not enough: work elsewhere must not be written into it.
export const canAutoLog = (status: string, projectRepo: string, eventRepo: string): boolean =>
  status === "active" && projectRepo.toLowerCase() === eventRepo.toLowerCase();

// Only the real CI job counts; other successful workflow runs on the same commit do not.
export const ciPassed = (runs: CheckRun[], name: string = CI_CHECK): boolean =>
  runs.some((r) => r.name === name && r.status === "completed" && r.conclusion === "success");
