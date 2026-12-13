# Engine explainer: script v1 (waiting for user's OK)

Landscape 1920x1080, 60 fps, English (Chatterbox, default voice engine). About 5 minutes (estimate from word count, not measured). No keys, tokens or worker URL on screen.

## Verified call map (read from the code on dev, 2026-12-13)

- Claude -> Worker `/mcp`, secret key checked in `cloudflare/worker.ts`; wrong key gets 404.
- Worker -> GitHub REST API: starts workflows (workflow_dispatch), reads releases, reads/writes the repo.
- render_html: spec gzip+base64 -> `render-html-sharded.yml`: check image, plan, voice (<=8), timeline, frames (<=8), join and mix, publish Release. Preview/draft uses `render-html.yml` (preview always).
- Voice: Chatterbox, checked by faster-whisper, cached; edge-tts for non-English and as fallback.
- Frames: Chromium (Playwright) calls seek(t), 2x supersampling, x264 CRF 18, 2.5 s chunks. Mix: voice, ducked music and effects, loudnorm.
- check_render / wait_render -> Worker finds run and Release -> video link.
- make_video -> `render-video.yml`: Pixabay footage, Kokoro voice, Remotion.
- make_image -> Workers AI (flux-1-schnell) -> Durable Object ImageStore, 7 days -> runner downloads it.
- analyze_media -> `analyze-media.yml`; Worker calls Cloudflare Whisper, faster-whisper on the runner if that fails; YAMNet sound tags.
- run_command/check -> `claude-exec.yml`; screenshot -> `screenshot.yml`; kaggle -> `kaggle.yml` -> Kaggle CLI (GPU not used for rendering).
- find_asset -> Iconify, Openverse, Wikimedia Commons, Poly Haven.
- Project memory -> `claude-state` branch. Work on `dev` -> CI -> ship -> `main` -> Cloudflare deploy. Pages -> `pages.yml`.

## Script and storyboard

### 1. Hook
VO: You type one sentence on your phone. A few minutes of invisible work later, a finished video comes back. No studio, no editing app, no powerful computer. So who is actually doing the work? Let's open the engine and follow one request, step by step.
Visual: 3D phone orbit (FX.d3), particles, rays, camera push, karaoke captions, riser and impact.

### 2. The map
VO: This is the whole map. Your phone. Claude, the brain. Cloudflare, the doorway. GitHub, the factory. And around them, helpers for voices, pictures, checking and heavy computing.
Visual: 3D node map, pins drop on each name, routes draw, FX.along travellers, parallax.

### 3. Claude
VO: It starts with Claude. You describe what you want, in your own words. Claude plans the scenes, writes the script, and builds the whole video as a web page. But Claude cannot render a video inside a chat. So it reaches for tools.
Visual: chat card, typewriter, 3D flip from sentence to web page, icons.

### 4. Cloudflare Worker
VO: Those tools live on a Cloudflare Worker, a tiny program that runs on Cloudflare's network. Claude talks to it using a standard called M C P. Every request must carry a secret key. A wrong key gets nothing back. The Worker never renders video. It checks the request, packs it, and passes it on.
Visual: gate, lock and unlock, wrong key shatters, package compresses (morph), shield glow.

### 5. GitHub factory
VO: It passes the job to GitHub. The Worker asks GitHub Actions to start a workflow, and gives it a job I D. GitHub lends fresh Linux machines, which do the job and then disappear. For this public project, those machines are free.
Visual: 3D factory of server blocks, conveyor, job ID clock, machines fade out.

### 6. Plan and voice
VO: First, a planner splits the narration among several machines. Each one speaks its lines with a voice model called Chatterbox. A second model, Whisper, listens back, and bad takes are recorded again. Finished lines are saved, so the same sentence is never spoken twice.
Visual: splitting routes, waveform bars, listening ear, cache drawer, progress ring.

### 7. Timeline
VO: Then comes the clock. All the voice lines are joined, and every word gets an exact time. Every animation, every sound and every caption is tied to those times. That is why things move exactly when they are spoken.
Visual: timeline with word ticks, line chart, marker highlight, countdown ring, ticks.

### 8. Frames
VO: Now the heavy part. A real browser opens the page and asks it one question, again and again. What do you look like at this exact moment? It takes sixty pictures for every second, drawn at double size for sharp edges. The video is cut into small chunks, and many machines draw them at the same time.
Visual: frame strip in 3D, counter 0 to 60, split screen of 1x and 2x, parallel lanes, bar race, motion blur.

### 9. Join and mix
VO: One last machine joins the chunks without encoding them again. It adds the voice, the sound effects and the music. The music quietly steps back whenever someone is speaking. Then the loudness is balanced, and the file is published as a GitHub Release.
Visual: puzzle chunks snap, three audio lanes with ducking line chart, package launches, confetti.

### 10. The way back
VO: Meanwhile, the Worker keeps asking GitHub one thing. Is it done? When the release appears, the link travels back through the Worker, to Claude, to your phone.
Visual: return route on the 3D map, pulse rings, ripple, notification.

### 11. Helpers
VO: The factory has helpers. Need a picture? Cloudflare's A I paints it and keeps it for seven days. Need icons, photos or three D models? Open libraries provide them. Stock footage comes from Pixabay, for a second kind of video with a voice called Kokoro. And Kaggle offers extra computing power for experiments, though our renders do not use its graphics cards.
Visual: five stations on the map, generated pictures and CC0 assets, Poly Haven 3D look, pie/donut.

### 12. Quality check
VO: Before you get the video, it can be inspected. The engine measures loudness, pauses and pitch, writes down what it hears, compares it with the script, and tags sounds like music or applause. It reports only what it measured. When it is unsure, it says so.
Visual: scan line, HUD frame, measured values as charts, glitch then clean, strike and mark.

### 13. Building the engine itself
VO: The engine can also improve itself. Claude writes code on a development branch. Automatic tests run. Only when they pass can it move to the main branch, and Cloudflare deploys it. Progress is saved in a separate branch, so a new chat can continue where the last one stopped.
Visual: git branch 3D route, test lights, locked main gate, save point, curtain.

### 14. Power reel and close
VO: And everything you just watched was made by this engine. Three D worlds, moving cameras, charts, particles, weather, fire and light. All from one web page, driven by time. You bring the idea. The engine does the rest.
Visual: fast reel, one effect per named word: d3, camera, charts, explosion, rain, snow, fire, smoke, lightning, flare, grade, CRT, shatter; final map zoom out.

## Risks found

- analyze_media has a 400 MB input limit. 35.8 s of 1080p60 was 81 MB, so a 5 min video may be 600 MB or more. Plan: check a smaller copy, or render in two parts.
- Render time for 5 min is not measured. MAX video length is 600 s.
