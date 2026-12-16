# engine-sounds work log (read this to continue the project)

Rule (Sajib, 2026-12-16): after EVERY task add a section here (what was done, files, job ids, numbers, not verified,
next) and commit it. Add, do not overwrite old sections.
Wish: English voice first; Bangla later. Kaggle GPU only after his yes.

## Task 1: audit (code read only)
Mix is in scripts/render_html.py mux(): compressor + dynamic loudnorm over the whole voice track.

## Tasks 2-3
- scripts/ear_probe.py (job 7320ace0ed56469aa1e235218f5811a2, one voice, one sentence), level vs neutral raw -> mixed:
  whisper -4.8 -> -2.5 dB; sad -1.5 -> -0.9; angry +1.0 -> -0.5. The mix flattens styles (filter not isolated).
  Pitch sad/angry 149/157 Hz.
- scripts/ear_testset.py: 18 edge lines + labels.json. scripts/ear_levels.py + test (passed, job fea732a2).
- Not verified: jump limit 6 LU is a guess; not run on a real video; ear tests are not in CI (need ffmpeg).

## Task 4: sfx timing
- scripts/ear_onsets.py + test (job d6bd6e55bc3443878b43cdbd55dd7956).
- 'wrong' 0.18 s is its loudest point (second tone), onset 0.000; mix adds about 0.01 s.
- whoosh peaks at 0.18 s, code comment says 0.11 (fix in task 13). Music timing not checked.

## Task 5: emotion check
- scripts/ear_emotion.py, emotion2vec+ base (job ee38df7508a74abca90061c9af5a1d3a).
- RAVDESS 216 files: 93.1% all labels, 93.5% five; neutral 100, happy 94, sad 94, angry 98, fearful 83.
- All 18 edge lines heard as neutral.
- Not verified: accuracy on TTS voices; possible overlap of RAVDESS with model training; no whisper class.
- Run: host python on runner (setup python), pip torch (cpu) funasr huggingface_hub soundfile, apt-get update + ffmpeg;
  RAVDESS: https://zenodo.org/api/records/1188976/files/Audio_Speech_Actors_01-24.zip/content (send a user agent;
  CC BY-NC-SA, measuring only). About 7 minutes.

## Task 11 step 1: Chatterbox
- Job 480f8f882adb4e2cba5fe08adab9e912 FAILED: ModuleNotFoundError playwright (ear_testset imports render_html).
  Fix: pip install playwright too. Rerun started after this note; its job id is in the project note.

- Result (job 6e7961cf932f4a4ebe2c675a2d8ce436, 12-16): 27 lines (3 sentences x 9 styles), CPU. Generate 527 s, listen 56 s, 30 takes;
  total 625 s. emotion2vec heard 26/27 neutral, 1 sad (s2 sad:1.5). Not judged by ear; emotion2vec accuracy on TTS not verified.

## Plan from here (Sajib agreed 2026-12-16)
1. Measure Chatterbox English lines. 2. Orpheus and Qwen3-TTS (licences to verify on model cards; Kaggle: ask).
3. Sajib picks by ear. 4. Put the winner in, fix the mix. No more time on edge emotion settings.
Task 6 (naturalness score) is still open. Task 12 (Bangla) is postponed.

## engine-final task 10: naturalness ear (2026-12-16)
- scripts/ear_naturalness.py + test_ear_naturalness.py (in CI python list). Model UTMOS22 strong via torch.hub tarepan/SpeechMOS:v1.2.0; licence MIT (SpeechMOS + UTMOS22 weights, per model cards).
- Run (job 2f49606823cf4082ac04039bb760d5e4, python runner, CPU): 18 edge lines + 72 damaged copies, whole run 40 s incl. model download. Cheap: no heavy batch needed.
- Clean lines: mean MOS 4.43 (4.36-4.49); styles all 4.41-4.46 (neutral 4.46, whisper 4.45, happy 4.43).
- Clean > damaged (18 pairs each, rate): clip 1.00 (MOS 2.77), noise 1.00 (1.56), muffled 1.00 (4.29, gap only 0.13), pitch+speed 1.00 (3.73).
- It CAN: catch clipping, noise, wrong pitch/speed. Muffled is a weak signal (gap 0.13).
- It CANNOT: tell styles/emotion apart (all about 4.4), judge words or accent. Only 18 lines, one voice (edge), numpy damage: sample small. Not checked on Chatterbox lines or by human ear. Rate 1.00 on 18 pairs is NOT a proven 90 percent.
- Next: task 11 joins this into ear_report.py; run it on Chatterbox lines in the heavy batch.
