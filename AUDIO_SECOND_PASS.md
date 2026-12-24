# Audio Engine second pass (Sajib, 12-25; external audit of dev 63d3fb4)

Why: Sajib dislikes all three VELA mixes (A/B/C). They are synthetic only. Goal: real, license-safe recorded assets in the existing engine. His ear is the judge; he should not have to say technical things.

## Findings to recheck before coding
1. sound_catalog.json: 16 metadata entries (14 UI, 2 transition), no audio files in repo.
2. sound_catalog.py only validates/searches.
3. sound_plan.py uses the synth fallback; 4. render_html.sfx_track() calls effect(name).
5. vela_previews.py uses r.effect/default_music/mood_music, passes no catalog; 6. no apply_preset there.
7. Music is oscillator-made; 8. synth SFX = fallback/UI only.
9. Ducking is voice-only (VELA has no voice). 10. QA cannot judge taste. Also: 9 kHz music / 7.5 kHz sfx low-pass; mono sources panned; mixes narrow (corr 1.00/0.99/0.98).

## Required
- Play real recordings: UI, foley/handling, impacts, whoosh/transition, atmosphere, riser/swell, music beds/elements.
- Licence: CC0/public domain first; others only if redistribution + client videos + hosted multi-user use are explicit. No Sonniss; do not assume Mixkit/Pixabay/Freesound. Read SOUND_LICENSES.md.
- Per asset: id, source URL (pinned), licence, attribution, sha256, category, tags, use, duration, rate, channels, peak, loudness, onset, loop points, fallback.
- Small files in repo or download-on-run with cache + hash check. Unclear rights never committed. Fallback to synth must be reported, never silent.
- Path: plan -> catalog -> hash check -> decode -> timing/processing -> bus -> mix -> QA. Keep cue fields (peak_at, pan, pan_to, pitch, fades, reverb, bus), old cues work.
- Music: recorded instruments/textures; premium minimal, cinematic tech, tactile, ambient, energetic, luxury; intro/build/ending; synth music only as fallback.
- Mixer: keep natural stereo, mono-safe, no blanket low-pass, little compression, event-driven music ducking for lead hits without voice (not for tiny clicks).
- SOUND_PRESET: explicit sound_preset must work in standard, sharded and preview renders without a hidden env var; none requested = unchanged. Integration test.
- VELA A/B/C: same frames once, ad-vela.html unchanged; materially different recorded material/arrangement/mix. Save 3 mp4, music stems, sfx stems, asset report, QA report.
- QA add: asset/fallback/missing report, per-bus levels, music/sfx balance, peak alignment on real assets, width, overlap/priority, duck check.
- Tests: loading, sha256, missing asset, lookup, playback, fallback report, stereo kept, mono pan, peak after pitch, preset, no-voice duck, VELA resolves different assets and music; one light ffmpeg test.
- Docs (update, no duplicates): ENGINE_SOUNDS_LOG, SOUND_LICENSES, CAPABILITIES, GAPS, HANDOFF, sound skills.

## Rules
dev only. No main, merge, PR, ship or deploy. CPU only, no paid service. Extend existing modules, no second engine. Test before commit. Never call a mix professional from numbers.
