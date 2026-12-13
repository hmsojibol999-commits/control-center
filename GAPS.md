# GAPS (কমতির নোটবুক)

Things that were missing while working. Not tasks yet: the user reads this list later and turns the good ones into projects.
Rule for agents: when a missing tool or feature slows you down, add one short line here (date, what, why it hurts). Do not build it unless the user asks.

## Found during audio-video-analysis (2026-12-13)

- `command_result` has no wait option: a 1-2 minute job needs many polls. `check` and `wait_render` can wait on the server; a `wait_seconds` on `command_result` would save calls.
- `actions` shows no logs while a job is still running (GitHub returns 404 for the live log), so progress cannot be seen.
- `run_command` can only return text. It cannot return an image or an audio-analysis picture (spectrogram, frame sheet). Only `screenshot`, `check_render` and `make_image` return images. A generic way to get a file or image from a run back to Claude is missing.
- Cloudflare Workers AI has no tool to show the neurons left today. The 10,000/day free pool is shared by `make_image` and any Whisper use; running out would fail with an error and no warning.
- Cloudflare docs give no maximum request size for whisper-large-v3-turbo (tutorial only chunks audio). The real limit has to be found by a test.
- The workflows pull the render image `:latest` (main). A change to `docker/render` on dev only builds `:dev`, and no tool lets a run pick the `:dev` image.
- Hugging Face downloads run without a token (warning seen on the runner); heavy use may hit rate limits.
- A file on the user's phone cannot reach the MCP (already planned: project `later-upload-and-web-testing`).
