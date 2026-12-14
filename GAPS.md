# GAPS (কমতির নোটবুক)

Things that were missing while working. Not tasks yet: the user reads this list later and turns the good ones into projects.
Rule for agents: when a missing tool or feature slows you down, add one short line here (date, what, why it hurts). Do not build it unless the user asks.
These lines are sure future projects. Claude's own weaknesses go to `WEAK_POINTS.md`, not here.

## Found during audio-video-analysis (2026-12-13)

- Cloudflare Workers AI has no tool to show the neurons left today. The 10,000/day free pool is shared by `make_image` and any Whisper use; running out would fail with an error and no warning. Not possible now: the Worker only holds `GH_TOKEN` and `MCP_API_KEY`; reading usage needs a Cloudflare API token with Account Analytics: Read plus the account id as new secrets (user's step; exact GraphQL dataset not verified).
- Cloudflare docs give no maximum request size for whisper-large-v3-turbo (tutorial only chunks audio). The real limit has to be found by a test.
- 2026-12-13: `screenshot` of a video HTML that needs VOICE (e.g. voice-sample.html) fails, because only the render engine injects VOICE; so such pages cannot be checked by screenshot.
- Hugging Face downloads run without a token (warning seen on the runner); heavy use may hit rate limits.
- 2026-12-13: `run_command` cannot push `.github/workflows/` changes (commit fails without the reason shown).
- 2026-12-13: no tool to cancel a queued Kaggle kernel.
- 2026-12-13: render job times need a hand-written curl to the GitHub API; `actions` on a finished run does not show step times.
- 2026-12-13: untested idea: `render_html.py` launches Chromium with default flags; in a small probe the egl/vulkan flags were about 2x faster than swiftshader flags. Compare with the default flags.
- A file on the user's phone cannot reach the MCP (already planned: project `later-upload-and-web-testing`).
- 2026-12-13: after `ship` there is no tool to see when the Cloudflare deploy is live. `project_resume` right after ship (2 tries, about 1 min) still lacked the new PROFILE block, so it could not be verified in the same chat. Hurts: an agent cannot prove a shipped change works.
- 2026-12-13: no seeded (seek-pure) scramble-text block. GSAP ScrambleText uses random letters, so the same t gives different text (test: 'doOX' vs 'doXO'); removed from the manifest. A seeded FX.scramble would fix it.
- 2026-12-13: `run_command` with `commit_message` pushes the commit even when the command exits 1 (a failing test edit was committed, fixed in the next commit).
- 2026-12-14: no helper maps transcript word times (SOURCE seconds) to OUTPUT seconds through the edit cuts for `FX.kinetic`; today the agent must compute it by hand (`edit_run.py` only does it for `subs`). DONE 2026-12-14 (task 22): `edit_run.py --words ... --words-only`.
- 2026-12-14: photo parallax leaves a soft ghost of the subject in the blurred background (no inpainting of the hole behind the cutout). A free inpaint step (for example OpenCV `inpaint` on the cutout mask) would fix it. DONE 2026-12-14 (task 23): smooth fill in `photo_parallax.py`; no texture is rebuilt. rembg is not in the render image: every parallax run installs it (about 40 s).
- 2026-12-14: `gl_join.py` prints `blocked: http://render.local/lib/gsap.js` on every join (transition still rendered, 24 frames); cause not checked. Hurts: noise, and unclear whether a lib is missing.
- 2026-12-14: `analyze_media` tool cannot check an edit result that stays in the private draft (needs a render job_id or public url); local `analyze_media.py` in the render image lacks `ai_edge_litert`, so no sound tags. Hurts: edit results get only measurements, no sound-event check.
- 2026-12-14: run_command fails at 'Publish output' (HTTP 400 Bad Content-Length) when the command prints nothing, although the commit is pushed. Looks like a failed run but is not.
- 2026-12-14: subtitle (subs) font has no Latin glyphs: a line with English words showed boxes, only the Bangla part drew (real clip test t3). Hurts: mixed Bangla+English captions. Texts (drawtext) Bangla drew fine.
- 2026-12-14: skill:video-editing lists fx power without per-type ranges (punch 0.01-0.5, shake 1-80, glitch 1-40); two plan errors came from it. Hurts: wasted jobs.
