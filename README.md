# DocuVideo MCP — Pixabay Edition

DocuVideo converts a video specification into an MP4 using **Pixabay stock video**, Kokoro narration, captions, Remotion overlays, and FFmpeg assembly.

**Phone-only workflow:** Claude Mobile → Cloudflare Worker (`video-generator`) → GitHub Actions → GitHub Release (`video.mp4` and `credits.txt`). Cloudflare only handles MCP requests and GitHub API calls; GitHub's temporary Ubuntu runner performs the render.

## Pixabay-only footage

- Pixabay is the only stock-video provider. Pexels code and the Pexels API-key requirement have been removed.
- Add the GitHub repository secret `PIXABAY_API_KEY`.
- Local configuration uses the same name in `.env`.
- Search responses are cached for 24 hours. This follows Pixabay's API documentation.
- Videos are chosen from Pixabay's available renditions, preferring `medium` to avoid unnecessarily large downloads.
- `credits.txt` records the contributor and Pixabay source page for each selected clip.

## Remote MCP tools

| Tool | Purpose |
|---|---|
| `list_presets` | Return supported presets, aspect ratios and voices. |
| `make_video(spec)` | Validate the JSON spec and dispatch the GitHub Actions workflow. Returns a job ID. |
| `check_render(job_id)` | Check the matching GitHub Actions run and return Release download links when ready. |

Poll `check_render` approximately every 30–60 seconds. See [SETUP.md](SETUP.md) for deployment and testing.

## Main files

- `.github/workflows/render-video.yml` — remote render job.
- `cloudflare/worker.ts` — Streamable HTTP MCP gateway.
- `wrangler.jsonc` — Cloudflare Worker and GitHub repository settings.
- `src/footage.ts` — Pixabay search, response mapping, caching and downloads.
- `src/pipeline.ts` — narration, captions, footage, render, assembly and credits.
- `scripts/run-workflow-job.mjs` — GitHub Actions render entry point.

## Voice and caption sync (Chatterbox engine)

`scripts/voice_chatterbox.py` makes each voice line in up to 5 takes and keeps the best one:

- Long inner silences are squeezed out (`squeeze_silence`).
- Takes that drag or babble are rejected (`too_long`), and takes where the speech check hears too little of the text are ranked lower (the render report lists these as `heard only N%`).
- Per-word times for `FX.captions` (the karaoke highlight) come from forced CTC alignment of the final audio (`ctc_align`), not from a separate transcription.
- The voice cache key is v3, so older cached lines are not reused.

Render workflows check out `main`, so a change to the voice or render scripts can only be render-tested after it is merged. Very short videos use a single voice shard: `scripts/render_stages.py` accepts it whether it is unpacked into `out/parts/voice-0/` or straight into `out/parts/`.

## Privacy and costs

For a public repository, workflow logs, Releases, and generated videos are public. Use a private repository for private content, while accounting for the GitHub Actions quota. Do not place API keys or personal data in a video specification. Standard GitHub runner availability and free usage are subject to GitHub's current limits.
