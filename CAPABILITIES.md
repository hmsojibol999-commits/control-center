# CAPABILITIES

What this MCP can and cannot do. A new agent: trust section A, do not re-test it. Re-check only if a call fails or something looks wrong.
Rule for editing: put a line in A only after a real test (say how and when). Untested or failed things go in C with the error. Never list a guess in A.

## A. Verified by a real test (2026-12-13)

- Read: `repo_tree`, `repo_read`, `repo_outline`, `gh_repos` (15 repos: 10 public, 5 private), `gh_tree`, `gh_read`, `project_resume`.
- Write: `repo_commit` to `dev` works, including files in `.github/workflows/` (test: probe workflow added 41e4754 and removed 66d79cf). `main` is locked for writes by the tools.
- `check` (typecheck+build+test on dev) returns PASS/FAIL in one call, done within 90 s.
- `run_command` + `command_result`: runs bash on a fresh GitHub runner and returns the output. The first poll can still say in_progress; poll again.
- Runner facts (ubuntu-24.04): 4 CPU, ~16 GB RAM, ~85 GB free disk. Node 22.23, npm 10.9, Python 3.12.3, git, curl and Docker 28 are installed. `ffmpeg` and `blender` are NOT installed (apt has blender 4.0.2).
- Runner network is open: api.github.com, api.iconify.design, api.polyhaven.com, api.openverse.org and context7.com answered HTTP 200. kaggle.com and ghcr.io are reachable (404/401 on unauthenticated probes, which is expected).
- Repo `video_generator` is public: Actions and Pages are free for it. The Worker token is account-wide (it also sees private repos).
- Project memory: `project_start`, `project_checkpoint`, `project_resume`.
- Kaggle (`kaggle.yml`, repo secrets set; test 2026-12-13): `quota` returned GPU 30 h and TPU 20 h weekly; a CPU script run completed and returned its output file (4 CPUs). A GPU run completed on a Tesla T4 (15 GB) after waiting in the queue for more than 6 min. The `kaggle` tool's quota and status were called and work. Output links are public for a day. AI (Benchmarks) quota is not shown.
- Background removal: in `run_command` (setup python) `pip install "rembg[cpu]"`, then `python scripts/remove_bg.py <file|https url> <out.png>` (about 1 min; `commit_message` saves it). Test 2026-12-13 on a dog photo: clean edges.
- Asset search (`find_asset` code): Iconify icons (license per icon set), Openverse cc0/pdm photos, Poly Haven CC0 models/textures/hdri (say they come from Poly Haven). Tested live from a runner and by the `find_asset` tool 2026-12-13 (icon, CC0 photo, Poly Haven model returned urls; urls not downloaded). Openverse anonymous rate limit unknown.
- Blender 4.0.2, CPU only: in `run_command` (setup none) run `sudo apt-get update && sudo apt-get install -y --no-install-recommends blender python3-numpy` (~30 s), then `blender -b --factory-startup --python-exit-code 1 -P scripts/blender_demo.py -- <outdir>` (glb + Cycles preview, 8 s for a small model). `commit_message` saves the files. Not in the render image on purpose.
- GitHub Pages is on: commit to `projects/<name>/` on dev, then `ship`; `pages.yml` publishes to https://hmsojibol999-commits.github.io/video_generator/<name>/ (public). Test 2026-12-13: run 49014075242, /hello/ loads.
- Screenshot workflow (`screenshot.yml`): headless Chromium with software WebGL renders a Three.js scene to jpg in about 1 min (test 2026-12-13, run 49012764122). The `screenshot` MCP tool works (live 2026-12-13): a Pages url (390 px, 200, no console errors) and a repo HTML file (`examples/three-test.html`).
- `command_result` shows trimmed output (first 60 + last 200 lines) by default; `grep`, `tail` and `head` search the full log, kept about an hour (test 2026-12-13: grep found a line in the middle of 1202 lines). The image tag :latest builds on main.
- Render image (ghcr.io/<owner>/docuvideo-render, ffmpeg + fonts + Chromium) builds in Actions and the sharded render runs inside it (test: build run 49008935740, render run 49009379902 from dev).
- A sharded render runs from a branch when the workflow is started on that branch (same test, `gh_run_workflow` with ref dev).

- Render image used directly (test 2026-12-13, run_command with setup none): `docker pull ghcr.io/hmsojibol999-commits/docuvideo-render:latest` works anonymously; `docker run --rm <image> bash -c '...'` runs there as root. It has ffmpeg 6.1.1 and numpy 2.5.5 but not faster-whisper or librosa. Inside it `pip install faster-whisper librosa scipy soundfile` took 16 s (faster-whisper 1.2.1, librosa 1.0.1) and the `small.en` model 4 s (whole docker step 25 s). Not baked into the image on purpose (the voice stack shares it; version clash not tested).
- Plain runner, same packages (test 2026-12-13): apt ffmpeg 16 s, pip 22 s, `small.en` download 3.5 s, 4 CPUs, 15 GB RAM.

- `analyze_media` tool (live test 2026-12-13, render a47d2e90, 22.7 s): measurements, images, Cloudflare Whisper transcript with times, script match; an added script word was reported missing and confirmed by the second model. If it answers running, call again with `id`. Not tested live: long files.
- `analyze_media` voice and sound lines (live test 2026-12-13, render e1ec3a15, 7 s, edge voice, draft): report showed pitch (median 189 Hz), pauses, speech speed (179 words/min), a 'sounds' line, CF Whisper 19/19 words, 0 faults. The tool needs the full 32-hex job_id (a short id gives 'Bad job_id'). Static-text video is reported as 'picture does not change' (expected). Not verified: that the draft render had music, so music detection is NOT proven live; laughter and cheering not verified.

- `command_result` `wait_seconds` (live test 2026-12-13, job 4925f0ad, 75 s sleep): a 30 s wait returned in_progress with run_id, a later 50 s wait returned the finished result. Max 50 s per call.
- `actions` with a running run id shows job steps (done / RUNNING / waiting), live test 2026-12-13, run 49070826521. A finished run still shows error lines + log tail (unchanged).
- Images from `run_command`: files (jpg/png under 900 KB, max 4) written to `$CLAUDE_OUT` come back as images in `command_result` (live test 2026-12-13, job 09e09ecc, png 18 KB). Only for runs started after the workflow shipped to main; other file types are not returned.
- Sound tags (live tests 2026-12-13, freesound CC0 clips, job 007c829e and Worker urls): music, applause and noise caught; speech and silent gaps clean in a 48 s mix. Laughter: sure in only 1 of 5 clips. Only what these clips showed; not a general accuracy figure.
- Compare mode `before` (live 2026-12-13 via Worker): same file against itself gave 0 differences; two different files gave length -1.26 s, loudness +1.1 LUFS and 1 word difference marked UNSURE.
- Cloudflare fallback (live 2026-12-13, job e15f3393, url ending `#nocf`): transcript came from faster-whisper small.en on GitHub and the report names the source and the reason.
- 'UNSURE words' line (live 2026-12-13, job 82774d9b, applause clip with `#nocf`): the one word heard at 4.7 s, inside an applause span, was marked UNSURE. A word outside the sound spans (Cloudflare run, 'Thank you.' at 0.0 s) got no line, as intended.

- `render_html` draft (live 2026-12-13, job 498d3d17, edge voice, 1080x1920, 5.4 s): -15.7 LUFS, TP -1.6, script 13/13.
- `make_image` works (live 2026-12-13). `make_video` 1 scene (job 2fb122b4, 4.4 s): -15.4 LUFS, TP -2.4, script 10/10.
- `make_video` loudness filter (test job 4e045617, pink noise, filter only): -53.0 to -16.3 LUFS; +6.5 dBFS clipping to -16.0 LUFS, peak -3.3.
- `:dev` render image pulls and runs (run 0685daf5); `screenshot.yml` started on dev succeeded (run 49077598756). Sharded render, screenshot and analyze-media pick `:dev` on a non-main branch, `:latest` on main (analyze-media on dev not run). In `run_command`, pull `:dev` by name.

- Sharded render speed and size (2026-12-13, one run each, old -> new): 17 s 1080p 741 -> 538 s, 80.6 -> 51.5 MB; 35.8 s vertical 974 -> 591 s, 138.5 -> 81.3 MB (CRF 18, 2.5 s chunks, all 4 cores). SSIM new vs old mean 0.975, min 0.959, no dip at chunk joins. A 6 s voice video: 115 s when the line is cached, 252-287 s with a new line. A prebuilt voice image gave no gain (252 -> 268 s).
- Chromium frame probe (`scripts/kaggle_gpu_probe.py`, one run, small test page), s/frame with swiftshader / egl / vulkan flags: GitHub runner 1.13 / 0.55 / 0.56, Kaggle CPU 1.78 / 1.16 / 0.83. No GPU was used in these (all software renderers).

- Toolbox batch 1 real render (2026-12-13, `render_html` preview, `engine_ref` dev, job 9dd2c5d3, `examples/libs-test.html`, 1280x720): lib/*.js were served in the real render path; SplitText chars, DrawSVG curve, Lottie square and the gl-transitions crosswarp A to B all showed in the frames. Not verified: MorphSVG, MotionPath, Flip, CustomEase; full video render (preview only).

- Skills library live (2026-12-13, after ship 78893a9 and connector refresh): `list_toolbox` with topic `skills` returned the 5-skill index and topic `skill:bangla-video` returned that skill's text. Not verified: that the skills improve videos or save tokens (A/B measurement still open).

- Music ducking in the edit engine (test 2026-12-14, job d4ef15bc, render image, sine music + edge voice, filter only): `sidechaincompress` (threshold 0.02, ratio 10, makeup 1) put the music at -24.3 LUFS during speech and -19.8 LUFS after it (about 4.5 dB lower; raw music level not measured). Whole-file loudness (`loudnorm` last) hides this: do not judge ducking from the final mix. Real edit video with real music not verified.

- Alpha overlay (test 2026-12-14, job 9ca339c9, render image): `python scripts/overlay_render.py page.html out.webm --size 540x960` renders a seek(t) page with transparent background to VP9 yuva420p (90 frames, 540x960, small page: 6.5 s). Alpha plane measured YMIN 0 / YMAX 255. `edit_run.py` plan `overlays:[{src,at}]` composites it over the edit (decoder libvpx-vp9 is forced for .webm; native one drops alpha). Frame sheet showed bar and dot over the video from 0.5 s. Not verified: 1080x1920 speed, long overlays, .mov, overlay over a real phone video.

- Video effects in the edit plan (test 2026-12-14, `scripts/test_fx.sh`, render image :dev, testsrc2 540x960, 4 s): plan `fx:[{type:punch|shake|glitch,at,dur,power}]` runs as ffmpeg filters in `edit_run.py` (punch/shake = `scale eval=frame` + `crop`, glitch = `rgbashift` + `noise`). Same plan with and without fx: mean PSNR inside the three 0.5 s windows 16.3 / 15.4 / 19.8 dB, outside about 40.3 dB (re-encode alone). Frame sheet showed RGB split and noise in the glitch window; punch and shake were measured only, not judged by eye. Overlay FX (shake, push) cannot move the user's video: only these `fx` can. Not verified: real phone clip, 1080x1920 speed, several fx overlapping.
- `FX.kinetic(el,t,words,{per,color,idle,pop,hold})` (test 2026-12-14, `scripts/test_kinetic.sh`): words pop in 3 at a time, the spoken word turns yellow; alpha YAVG 0 at 0.2 s (nothing) and 2.4-6.0 later; composited over testsrc2 with `edit_run.py` overlays. Word times must be OUTPUT seconds: no helper yet maps transcript SOURCE seconds through the cuts for it. Not verified: Bangla text, long captions that wrap.
- Photo parallax (test 2026-12-14, `scripts/test_parallax.sh`, render image :dev + `pip install rembg[cpu]`, OpenCV sample photo messi5.jpg 548x342, 540x960, 4 s): `python scripts/photo_parallax.py PHOTO OUT.mp4 --dur 4 --size 540x960 --focus 0.5,0.4` cuts the subject out with rembg, blurs the whole photo as background and zooms the cutout faster (1.22 vs 1.04). Whole run 51 s including the rembg install and model download; output 120 frames; the clip then ran through `edit_run.py` with a text overlay (4.00 s planned = 4.00 s). Frame sheet: the player grows more than the stands. Known flaw seen in the sheet: a soft ghost of the subject stays in the blurred background (no inpainting). Not verified: portrait phone photos, 1080x1920 speed, photos with no clear subject, rembg on a runner without the pip step (rembg is NOT in the render image).
- GL transition join (test 2026-12-14, `scripts/test_gl_join.sh`, render image :dev, two 3 s 540x960 clips with sound): `python scripts/gl_join.py A.mp4 B.mp4 OUT.mp4 --name crosswarp --dur 0.8 --ease inOut` joins two already edited clips (same size and fps, else it stops with a message): 24 transition frames rendered with FX.transition, result 5.24 s (planned 5.20 s), 156 video frames, audio acrossfade present. Frame sheet showed clip A, crosswarp mid-blend, clip B. Not verified: an unknown transition name gives a clear message (output was cut), 1080x1920 speed, real phone clips, transitions that need extra textures (FX.transition refuses them), joining more than two clips (do it pairwise: join, then join the result), HEVC input.
- 30 s motion test edit (test 2026-12-14, `scripts/test_motion30.sh`, run_command job f9f4fcc0, render image :dev, TEST media only, 540x960): parallax photo clip 6 s -> `gl_join` crosswarp -> clip with plan fx punch/shake/glitch + zoom + text 12 s -> `gl_join` crosswarp -> graded clip 14 s -> final `edit_run.py` with music (duck) + `FX.kinetic` alpha overlay (900 frames, 46.5 s to render). Result: 30.40 s (planned 30.40), 912 video frames, audio present, 6.1 MB, -15.8 LUFS, LRA 0.9 LU, true peak -11.4 dBTP. Whole run 187 s (setup 14, parallax 72 incl. rembg model, three edits 15, two joins 21, overlay 47, final 9). Frame sheet (8 frames) showed: parallax photo + text, crosswarp mid-blend twice, glitch stripes/RGB split at 12.3 s, kinetic words with the spoken word yellow over the joins (overlay is applied last, so joins do not touch it), no caption at 24 s as planned. Local `analyze_media.py` reported 'picture does not change' 20.5-30.4 s: that is the static rgbtestsrc test source, not a defect. Not verified: punch and shake as MOTION (still frames only), music ducking in this mix (not measured), sound tags (module `ai_edge_litert` missing in the image), real phone clips, 1080x1920 speed, Bangla kinetic text. The `analyze_media` TOOL was not used: it needs a job_id or public url and this file stays on the runner.
- Edit job `pre` steps (test 2026-12-14, run 49216909526 `edit-media-test.yml`, commit 81e764f, TEST media only, 540x960): `edit_job.py` render payload `pre:[...]` runs parallax / edit / join / overlay steps before the plan, each writing a new file into the draft's media folder (an existing name is refused). Job `render2` ran all four in one draft job: parallax 3.0 s -> edit with fx punch 5.00 s (planned 5.00) -> crosswarp join 7.21 s (planned 7.20) -> alpha overlay 120 frames (4.4 s to render) -> final plan with the overlay 7.00 s (planned 7.00), 540x960, 30 fps, -15.5 LUFS, peak -13.4 dBFS; the status file listed chain-final.mp4/log/summary/frames. `edit-media.yml` installs `rembg[cpu]` only when the payload contains `"parallax"`. Probe, render (old payload) and transcribe jobs of the same run still passed; the draft was deleted at the end. Not verified: the frame sheet of this run was not looked at, `preview:true` with pre steps (halved sizes), real phone clips, 1080x1920 speed, bad-input messages (wrong file name, duplicate out name), a file over 100 MB.
- Words mapped through cuts (test 2026-12-14, `scripts/test_words.sh`, run_command job f8b51095, render image :dev, commit 3533291; hand-made transcript, 10 s test clip): `python scripts/edit_run.py PLAN MEDIADIR OUT --words transcript.json --words-src a --words-out words.json --words-only` writes `[{text,start,end}]` in OUTPUT seconds for `FX.kinetic`. Plan with clips 1-3, 5-8 and 8-10 at speed 2, no transitions: one 0.2-0.5, two 2.5-2.8, fast 5.5-5.7 (all as worked out by hand); same plan with a 0.4 s fade: two 2.1-2.4, fast 4.7-4.9. A word spanning the end of a clip (middle outside in..out), a word in a cut gap and a word before the clip were dropped; no video was written with `--words-only`. In `edit_job.py` the pre step `{type:words,...}` ran and an overlay step with `__WORDS__` + `words` rendered (180 frames, 11.1 s); alpha at 2.6 s (word on) YAVG 1.16 (not compared with a frame without a word in this run). Not verified: the words step inside a real draft job (the e2e workflow has no transcript fixture), Bangla words, words in a transition overlap, several source files.

- Parallax background fill (test 2026-12-14, `scripts/test_fill.py`, job a004a44e, render image :dev): `photo_parallax.py` paints the cutout out of the background (pull-push fill, numpy + PIL). Synthetic square: hole error 127.7 before, 4.6 after; 12 MP in 1.1 s. messi5.jpg frames: no colour ghost; a smooth soft patch remains where detail is missing (it is not true inpainting).

## B. Documented by earlier work, not re-tested on 2026-12-13

- `check_render`, `list_toolbox`, `list_presets`, sharded render workflow with fallback to the single-runner workflow.
- `ship` (merge dev into main when CI passed; main then deploys to Cloudflare; the user must refresh the connector if tools changed), `repo_git`, `repo_search`, `actions`.

- Cloudflare Workers AI `@cf/openai/whisper-large-v3-turbo` (read in the official docs 2026-12-13, no call made yet): input `audio` as base64 string; output `segments[]` with `start`, `end`, `avg_logprob`, `no_speech_prob` and `words[]` with `start`/`end`. Free pool 10,000 neurons per day (shared with `make_image`), this model 46.63 neurons per audio minute, so about 214 minutes a day. The docs name no maximum request size: audio has to be chunked and the real limit tested.

## C. Cannot, or not verified

Weak or unreliable (measured 2026-12-13):
- `make_video` job 2fb122b4 asked for music but `analyze_media` found none (cause not verified); that it ran the new loudness build is not proven.
- Laughter: YAMNet scored 'Laughter' 0.11-0.33 on 4 laughter clips from Wikimedia Commons (below the 0.5 sure level); the sub-classes Giggle, Snicker, Belly laugh and Chuckle were not higher. Do not rely on laughter detection; no threshold was changed (too few clips).
- Whisper writes words such as 'Thank you.' over applause or music. Words inside applause, music, cheering or laughter now get an 'UNSURE words' line (code e5bbad2; live test 2026-12-13 passed, see A).
- From a runner: api.openverse.org answers a Cloudflare challenge (403) now; commons.wikimedia.org upload files answer 429 unless you wait between downloads.

Kaggle GPU for frames: speed NOT measured (2026-12-13 the probe stayed QUEUED over 20 min; paused by the user).

Cannot (by design or by the tools):
- `run_command` with `commit_message` could not push a change to `.github/workflows/` (run fe1d1728); use `repo_commit`.
- Show Cloudflare neurons left today: the Worker has no Cloudflare API token (only `GH_TOKEN`, `MCP_API_KEY`).
- Write to `main` directly (lock in the tools; only `ship` merges).
- Turn on GitHub Pages or change repo settings (no tool for it; the user does it once in the repo settings).
- Use a GPU (GitHub runners have none).
- `run_command`, `check` and `repo_*` only work on this repo, `video_generator`.
- `render_html` uses the engine from `main` unless `engine_ref` is given; `ref` only chooses where `html_path` is read from (tested: preview run 49050291318 with `engine_ref: dev`).
- Do not put secrets in commands: on a public repo the output sits in a release note for a short time.

Not verified yet (no test done):
- `gh_create_repo`, `gh_commit` and `gh_run_workflow` on other repos.
- Context7 free terms; Workers AI free quota.


## D. Update log

- 2026-12-13: first version (workbench-upgrade tasks 1-2).
- 2026-12-13: render image and plain runner tested for audio tools; Cloudflare Whisper facts from docs (audio-video-analysis tasks 1 and 10).
- 2026-12-13: tools-gaps-and-live-tests: wait_seconds, actions progress, image return, sound/compare/fallback live tests, UNSURE words over applause/music (tasks 2-11). Neurons-left not possible; laughter detection weak.
- 2026-12-13: rule added to server INSTRUCTIONS: after any audio/video render run `analyze_media` before delivering (task 9). Detection, Worker quota fallback and `before` param were live-tested later the same day (see A).
