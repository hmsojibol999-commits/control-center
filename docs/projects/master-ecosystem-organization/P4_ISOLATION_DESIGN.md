# P4 design: multi-repository isolation

Status: DESIGN, awaiting owner review (2026-12-31). Nothing here is implemented. Code read at dev f9efcae. Evidence: AUDIT.md, section P4.

## 1. Problem in one paragraph
The Worker is stateless (worker.ts: sessionIdGenerator undefined), yet routing of logs and checkpoints depends on one global file, projects/_active.json, shared by every chat. Project records name no repository. Repository access is decided separately in each tool, so protections differ between tools.

## 2. Current routing
| Area | How the target is chosen today |
|---|---|
| repo_* tools, check, ship | optional repo name, MAIN account only; default control-center |
| gh_* tools | account (GitHub login) + repo; no account = MAIN |
| render, analyze, edit, kaggle, screenshot, release tools | fixed VIDEO_REPO |
| project tools | name, else the global pointer |
| automatic log | the global pointer, whatever repo was touched |
| project REPO section and last_sha | always control-center |

## 3. Decisions
Each can be revisited at review.

| ID | Decision | Why | Rejected alternative and trade-off |
|---|---|---|---|
| D1 | A repo is addressed as profile/name (MAIN/Syrvexa-Core, GH_TOKEN_2/SYRVEXA) and identified by GitHub's numeric repository id | Names repeat across accounts (mcp-access-test exists in 4) | Name only: ambiguous. Username: not wanted in public files. Cost: ids must be collected once |
| D2 | Every write names its target in the call. No server session, no pointer routing | Server is stateless and the owner switches chats and accounts often | MCP sessions: need server state and do not survive a chat switch. Cost: one more argument |
| D3 | One guard decides every mutation, for all tools | Today gh_commit and repo_commit disagree | Fix each tool separately: drifts again |
| D4 | Policy is read from the live branch (main) | An edit on dev cannot relax it without ship | Read from dev: any commit changes the rules |
| D5 | Project records bind to repositories | Resume and logs must know the repo | Infer from text: that is today's state |
| D6 | One journal file per event | No shared-file conflicts, no 40-entry cap | Bigger retry loop on one file: still capped and still conflicts. Cost: more files |
| D7 | State stays on GitHub for now; private-repo data moves to a private state repo | Free, versioned, readable from a phone, little new code | D1 database (free plan: 500 MB per database, 50 queries per call) and Durable Objects: stronger consistency, but new export and backup work. Storage is re-examined in P5 and P8 |

## 4. Guard
Pure rules in src/target-policy.ts (tested like src/guard.ts); GitHub lookups in cloudflare/target.ts. Input: profile, repo, operation, branch. Output: allow with the resolved env, or refuse with a reason.

| Operation | Tools | read-only repo | normal repo |
|---|---|---|---|
| read | repo_read/tree/search/outline, repo_git log/show/diff/branches, gh_tree, gh_read, gh_runs, actions (view) | allow | allow |
| write work branch | repo_commit, gh_commit, repo_git create_branch/restore/merge | refuse | allow |
| write live branch | gh_commit, repo_commit, repo_git | refuse | refuse (ship only; repo_onboard keeps its explicit exec_on_main step) |
| delete branch | repo_git delete_branch | refuse | allow, never live branch or claude-state |
| run code | run_command, check, gh_run_workflow, actions rerun/cancel | refuse | allow |
| ship | ship | refuse | allow with CI as today |
| state branch | project tools, video_memory | - | only these may write claude-state |

Read-only at start, from owner decisions OD1, OD2, OD4: GH_TOKEN_2/SYRVEXA, GH_TOKEN_2/Movie-series-bot, MAIN/video-engine. File: registry/policy.json. If it cannot be read, refuse writes, except repo_commit to control-center dev so it can be repaired.

Limits, stated plainly: the guard stops mistakes by an agent. It is not a hard wall: an agent can ship a policy change, and the runner's command step holds a write token (P4-IS11). The hard guarantee for the duplicates is a GH_TOKEN_2 token with read-only contents access, which only the owner can create.

## 5. Project binding and routing
State schema 2 adds, keeping every existing field: repos: [{profile, name, repo_id, role: primary or import, branch, last_sha}].

- project_start requires at least one repo.
- project_checkpoint requires name. A refusal lists the unfinished projects.
- project_resume with a name does not move the pointer. A checkpoint moves it. The pointer is used only by project_resume without a name.
- project_resume shows commits and changes for the bound repos.

Attribution of a write event:
1. explicit project argument, which must be bound to the target repo, else the call is refused before writing;
2. else the only unfinished, not paused project bound to that repo;
3. else the repo's own journal, marked unattributed.
The reply always says where it was logged, or that logging failed. Six projects share control-center, so rule 1 is the normal case there.

Privacy: for a private repo, the public journal stores only operation, short sha or job id, never message or command text.

Journal path: journal/<project or repo_id>/<yyyy-mm>/<timestamp>-<random>.json. Retry branch conflicts with backoff. Stay within 50 subrequests per call (Workers Free).

## 6. Backfill of the 8 existing projects
| Project | Primary repo | Note |
|---|---|---|
| builder-library | MAIN/control-center | branch sample-village |
| client-dev-telegram-bot | MAIN/devbridge-bot | |
| cover-stock-update | MAIN/cover-stock | stays paused |
| creative-engine-upgrade | MAIN/control-center | old Fusiondrop log lines stay as history |
| master-ecosystem-organization | MAIN/control-center | |
| polishing | MAIN/control-center | |
| serious-update-note | MAIN/cartoon-assets, plus control-center | stays paused |
| video-channel-memory | MAIN/control-center, import english_short_video_maker | |

## 7. Build slices (in order)
| Slice | Change | Files | Proof | Rollback |
|---|---|---|---|---|
| S1 Guard | guard, policy file, profile ids accepted as account | new target files; account-tools, repo-tools, dev-tools, onboard-tool; package.json test list | A1-A3 | revert merge |
| S2 Routing | name required, project argument, attribution, redaction | project-tools, account-tools, repo-tools, worker.ts instructions | A4-A6 | revert merge |
| S3 Binding | schema 2 and backfill | project-tools, state files | A7 | old code keeps unknown fields |
| S4 Registry identity | repo_id and profile for all 26 repos (other accounts under a new key); then unregistered repos become read-only | registry/repos.json, policy | A2, A8 | revert data commit |
| S5 Journal | per-event files, failures reported | project-tools | A9 | read old log field again |
| S6 Runner token | command step gets no write token; first check which commands rely on it | claude-exec.yml and copies | A10 | revert workflow |
| S7 Private state | private state repo, copy, switch | config, project-tools | read back and compare | switch back; old data kept |

## 8. Acceptance criteria (tests against a fake GitHub, plus existing tests)
- A1: every mutating tool on each read-only repo is refused with zero mutating requests.
- A2: the same repo name under two profiles resolves to different targets.
- A3: no generic tool can write or delete claude-state; no tool but ship (and onboard exec_on_main) writes a live branch.
- A4: no logging or checkpoint path reads the pointer.
- A5: two interleaved projects produce zero entries in each other.
- A6: no private-repo message or command text reaches the public store.
- A7: all 8 records load with no field lost.
- A8: every listed repo has a repo_id matching GitHub.
- A9: 10 parallel events give 10 stored entries, or each loss is reported.
- A10: a command step cannot push to any branch.
Every slice: typecheck, build and all tests pass (baseline 188/188); ship only after the owner's yes; one read-only live check after deploy.

## 9. Owner approvals needed
1. Start building S1 and S2 now, instead of waiting for phase 11. This includes shipping to main (auto-deploys) and these behaviour changes: three repos become read-only in Control Center, direct commits to live branches stop, checkpoints need a project name.
2. Later, before S7: create a private state repository and copy state into it.
3. Optional owner action: replace GH_TOKEN_2 with a read-only token.

## 10. Not verified
What each token is allowed to do; branch rules set on control-center; Cloudflare account plan; deployed Worker version; claude-exec.yml copies in other repos; whether repo_id behaves as expected through rename (test in S4).

## 11. Later phases
Job to repo ownership (P8), storage and size limits (P5), per-client keys and token scopes (P6).

## Sources
- https://developers.cloudflare.com/workers/platform/limits/
- https://developers.cloudflare.com/d1/platform/limits/
- https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets (rulesets on private repos need a paid plan)
- https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens (tokens can be limited to chosen repos and permissions)
