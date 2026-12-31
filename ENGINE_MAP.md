# Engine map (ek nojore)

Apni + Claude → `cloudflare/worker.ts` (dorja) → nicher tin-ta haat.

| Kaj | Prothome ei file dekhun |
|---|---|
| Shob tool jora, video job chalu | `cloudflare/worker.ts` |
| GitHub read, edit, commit, run | `cloudflare/repo-tools.ts` |
| Onno repo | `cloudflare/account-tools.ts` |
| Check, ship | `cloudflare/dev-tools.ts` |
| Memory (project, checkpoint) | `cloudflare/project-tools.ts` |
| Video render | `scripts/render_html.py`, `scripts/render_stages.py` |
| Animation | `scripts/toolbox.js`, `scripts/fx-*.js` |
| Voice | `scripts/voice_*.py` |
| Sound | `scripts/sound_*.py` |
| Video/audio porikkha | `cloudflare/analyze-tool.ts`, `scripts/analyze_media.py` |
| Clip edit | `cloudflare/edit-tool.ts`, `scripts/edit_run.py` |
| Claude-er shuru-r niyom | `AGENT_CARD.md`, `PROFILE.md`, `RULES.md` |
| Skill (kaj shekhar guide) | `skills/` folder |
| Auto log kothay jay | shudhu active project-e, ar repo milleo (`src/guard.ts`) |

Branch: `dev` = kaj, `main` = live, `claude-state` = memory.
