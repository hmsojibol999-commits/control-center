# timing-pass
Use when: Checking that text, motion and sound sit on their spoken words: manifest, draft render, manifest_check, fix, retry 2.

=== FULL ===
TIMING PASS (build, look, fix). Needs video_manifest.json (format: VIDEO_MANIFEST.md).
1. Write the manifest with the storyboard: per voice line expect_start and expect_end, planned_total, and an anchor {voice, word} on every text, motion and sfx that belongs to a word (sfx may have lead in seconds).
2. Draft render (render_html draft:true or a preview). The voice is made before the frames, so word times are real.
3. Run: python scripts/manifest_check.py video_manifest.json timeline.json. If timeline.json cannot be fetched (see GAPS.md): python scripts/manifest_check.py video_manifest.json --lines report.txt. That checks voice and total only, not sound cues.
4. Fix only what the list names: move each sfx to its should_start, move text or motion to its word start. Take times from VOICE words, never guess seconds.
5. Look at the frames at the cue times (skill:video-qa), then render the final.
6. At most 2 loops. After that deliver and say what is still off.
Not verified: this loop on a real render; manifest_check on real render files.
