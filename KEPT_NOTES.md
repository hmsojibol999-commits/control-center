# KEPT NOTES (from plan/report docs deleted 2026-12-31)

Full old text: git history, commit 08272de. Items below were not re-checked against today's code.

## Sajib's decisions
- English voice first; Bangla voice postponed (do not bring it up). Free and open only, CPU only, no Kaggle/GPU, no credit card.
- Light work first; heavy renders last in one batch. Render-touching flags stay OFF until proven live.
- Task card (<=300 chars): T<id>: goal. READ: file:lines. DO: step. TRAP: risk. TEST: command. COMMIT: file.
- He has about 10 Gmail accounts; sessions can end after 1-2 minutes. Checkpoint early.
- 9:16 safe area: top >=192, bottom y<=1594, captions at 1360.

## Video delivery (12-25, wanted inside the engine)
- Full audio mix + check and a few key frames before the frame render; FAIL = no heavy render, no video.
- Audio-only fault: replace audio without re-rendering frames. Use sounds Sajib approved by ear. 10-15 s sample before a long video.

## Licences
- Chatterbox MIT, Kokoro Apache-2.0, UTMOS22 strong MIT. Fish S2 and Breeze TTS 2 are non-commercial: do not use. Step-Audio-EditX needs a GPU: rejected.
- Sound assets: only clearly redistributable (CC0 / public domain first); see SOUND_LICENSES.md.

## Audio findings
- MIX_V2 per-line level match can remove an intended whisper: keep OFF until whisper lines are exempt.
- STABLE_SEED=1 (same take across shards) was not wired into workflows.
- VCSL file names are not the real pitch: use the midi table in recorded_music.py.
- Sound catalog and real voice + music + SFX were not judged by ear.
