"""Music beds from recorded notes, lead-hit ducking and, when ffmpeg is there, the real mux (numpy only otherwise)."""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recorded_music as m
import render_html as r
import sound_assets as a
import sound_plan
import sound_stereo as s

real_load = a.load


def fake(name):
    t = np.arange(int(1.5 * a.SR)) / a.SR
    f = 150 + sum(map(ord, name)) % 400
    x = 0.7 * np.sin(2 * np.pi * f * t) * np.exp(-3 * t)
    return np.stack([x, x * 0.8], axis=1)


a.load = fake
beds = {}
for style in m.STYLES:
    bed = beds[style] = m.make(style, 12.0)
    assert bed.shape == (12 * a.SR, 2), (style, bed.shape)
    assert np.abs(bed).max() <= m.PEAK + 1e-9 and np.isfinite(bed).all(), style
    assert np.abs(bed[-200:]).max() < 0.02, (style, "does not ring out")
    assert not np.allclose(bed[:, 0], bed[:, 1]), (style, "mono")
assert len({b[: a.SR * 6].tobytes() for b in beds.values()}) == len(m.STYLES)
assert m.tone((9, (0, 3, 7)), 36, 0) == 45 and m.tone((0, (0, 4, 7)), 60, 3) == 72
assert set(r.RECORDED_MUSIC) == {"rec_" + name for name in m.STYLES}

# a note that cannot load: synth music instead, and the report line says so
a.load = lambda name: None
with tempfile.TemporaryDirectory() as folder:
    r.OUT = pathlib.Path(folder)
    music, bed, note = r.music_track("rec_luxury", 3.0)
    assert music[1] == "wav" and not bed and "synth" in note, note
    a.load = fake
    music, bed, note = r.music_track("rec_luxury", 3.0)
    assert bed and note == "" and r.wav_channels(music[0]) == 2
    assert r.music_track("none", 3.0) == (None, False, "")
a.load = real_load
assert r.music_choice("default", "rec_tactile") == "rec_tactile"
assert r.music_choice("none", "rec_tactile") == "none" and r.music_choice("default", "nonsense") == "default"

# only lead hits dip the music, and close hits share one dip
plan = {"events": [{"event": "e", "sfx": "impact", "at": 1.0, "layer": "lead"},
                   {"event": "e", "sfx": "click", "at": 2.0},
                   {"event": "e", "sfx": "pop", "at": 3.0, "layer": "lead", "duck": False}]}
assert [bool(c.get("duck")) for c in sound_plan.compile_plan(plan, r.effect)["cues"]] == [True, False, False]
assert s.duck_filter([1.0, 1.3]).count("volume=eval=frame") == 1
assert s.duck_filter([3.0, 1.0]).count("volume=eval=frame") == 2

if not shutil.which("ffmpeg"):
    print("recorded_music: ok (mux check skipped: no ffmpeg)")
    sys.exit(0)

with tempfile.TemporaryDirectory() as folder:
    folder = pathlib.Path(folder)
    silent, final = folder / "silent.mp4", folder / "final.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=6", str(silent)], check=True)
    t = np.arange(6 * a.SR) / a.SR
    x = 0.05 * np.sin(2 * np.pi * 440 * t)
    r.write_wav(folder / "bed.wav", np.stack([x, x], axis=1))
    r.mux(silent, final, 6.0, [], (folder / "bed.wav", "wav"), 0.35, None, duck=[3.0], bed=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(final), "-f", "f32le", "-ac", "2", "-ar", "44100", "-"],
                         capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.float32).reshape(-1, 2)[:, 0]

    def level(start, end):
        return 20 * np.log10(np.sqrt(np.mean(np.square(y[int(start * 44100):int(end * 44100)]))) + 1e-9)

    dip = level(2.2, 2.7) - level(3.0, 3.3)
    print(f"duck dip in the real mix: {dip:.1f} dB")
    assert dip > 3, dip
print("recorded_music: ok")
