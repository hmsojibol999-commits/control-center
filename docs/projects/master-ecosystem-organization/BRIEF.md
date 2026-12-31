# Master Ecosystem Organization System: brief

Condensed from the owner's prompt and addendum of 2026-12-30. This is NOT the verbatim text. If it conflicts with the original, the original wins. Owner: please add the original as ORIGINAL_BRIEF.md in this folder.

## Objective
Turn control-center into a multi-repository management and orchestration system for games, video engines, apps, bots, automation, infrastructure and research.

## Environment
Android phone, Termux, GitHub, Cloudflare Workers, GitHub Actions, AI agents. Near-zero budget. No paid service or PC requirement without approval.

## Non-negotiables
- No self-imposed character, size, token or count limits on plans, checkpoints, tasks, notes, decisions, projects or context. Handle real platform limits by chunking, manifests, hashes, resume and verified completion.
- No silent truncation; no success report before the complete save is verified. Test above 6,000 and 22,000 characters and larger, including a failed multipart write.
- Every operation names its repository (account/repository/project or job). No single global active pointer for routing.
- Each repository owns its rules and detail; Control Center loads only a compact registry. Selective context; originals stay retrievable.
- Server-side permission checks; credential profile IDs only, never secret values. Main shipping, deploy, deletion, permission and secret changes need owner approval.
- Audits are read-only first; archive over delete. Preserve working tools; verify migrations and define rollback.
- Label findings: Confirmed, Observed, Not verified, Proposed. Research official docs.

## Owner direction (2026-12-31)
- Goal: a finished, working, tested system, not a series of audits.
- The architect makes technical decisions after inspection and research, and explains them simply.
- Ask the owner only for destructive actions, paid services, permission changes, irreversible migration or a major scope change.
- A milestone is complete only with its evidence and verification, not because a report exists.
- No structural implementation before architecture review and owner approval.

## Areas to design
Repo registry and enter/switch; project lifecycle (proposed, planning, research, ready, active, paused, blocked, review, completed, archived, abandoned; to be finalised after audit), multiple projects and dependencies; checkpoint/resume/handoff; state storage (central vs per-repo vs hybrid); jobs (states, idempotency, retry, recovery); documentation hierarchy and index; context loading layers; multi-account security; tool design and batching; cleanup audit; capability packs.

## Final report must include
Executive summary, current architecture, repo inventory, project-state audit, weaknesses, large-payload analysis, isolation, security, documentation, token efficiency, target architecture, diagrams, storage comparison, tool changes, migration, milestones, acceptance tests, risks, first implementation milestone, owner approvals.

## Session cycle
Read PROGRESS.md, check source changes, do one work package, append evidence to AUDIT.md, update PROGRESS.md and checkpoint, verify, report briefly.
