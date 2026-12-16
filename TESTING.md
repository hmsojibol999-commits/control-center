# TESTING

## From chat (MCP)
- `check`: typecheck, build, unit tests (also what CI runs).
- Python tests are NOT in CI. Run them in the render image with `run_command` (setup none):
  `docker run --rm -v "$PWD":/w -w /w ghcr.io/hmsojibol999-commits/docuvideo-render:dev python3 scripts/test_<name>.py`
- Page check without a release: `render_html` with `preview:true`, `engine_ref:"dev"`, width 1080, height 1920.

## Results 2026-12-16
- PASS: asset_manifest, audio_qc, design_check, download_guard, fill, layout_scan, mood_music, script_check, sfx_comedy, sfx_emotion, storyboard, voice_helpers.
- capcut 18/19: `rmbg` needs `rembg`, which is not in the image.
- toolbox_libs 15/16: "lottie: shape is visible inside its box" fails on main too.
- Not run: shell tests (`test_*.sh`), `*_live.py`.
- Sizes: 1920x1080 and 1080x1080 at 30 and 60 fps gave exact size, fps and frame count (2 s clip).
- Old examples: `en-short-*` and `test-video-2` need voiceover lines (they read VOICE); with lines they render.

## Termux (phone)
Only `scripts/termux_get.sh` and `scripts/termux_upload.sh` run on the phone (`pkg install jq curl`). Tests on Termux: not verified.
