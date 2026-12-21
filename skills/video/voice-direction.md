# voice-direction
Use when: Setting voiceover fields: engine, style and intensity, speaker, rate, pause. Which line sounds how.

=== FULL ===
VOICE DIRECTION (render_html voiceover fields). Choose the feeling with skill:script-direction, then set it here.
ENGINE: chatterbox (default) is English only; other languages always use edge (set voice).
STYLE per line: happy excited sad tender angry scared whisper serious funny tired, or hook teach example calm cta. Intensity sad:0.5 to sad:1.5. Omit and the engine picks.
SPEAKER: man woman boy girl old_man old_woman. Chatterbox has one voice; a speaker is that voice pitch-shifted, so check two speakers sound different.
PACE: rate in percent (learners -5 to -15). pause = seconds before the line (default 0.35). Omit start.
KNOWN LIMITS (measured): the ear model heard 26 of 27 Chatterbox style lines as neutral, and all 18 edge lines as neutral. The mix narrows level gaps (whisper -4.8 dB raw, -2.5 mixed). So never rely on voice alone for a feeling: add face, colour, music, sfx.
Ask the user to listen; analyze_media cannot judge emotion.
