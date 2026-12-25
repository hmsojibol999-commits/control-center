"""Tests for sound_stereo and the stereo path of render_html.sfx_track."""
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_html as r
import sound_plan as sp
import sound_stereo as st


def read(cues):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "sfx.wav")
        assert r.sfx_track(cues, 3.0, path) == len(cues)
        with wave.open(path, "rb") as f:
            ch = f.getnchannels()
            data = np.frombuffer(f.readframes(f.getnframes()), np.int16).reshape(-1, ch).astype(float)
    return ch, data


base = {"at": 0.5, "name": "ding", "volume": 0.5}
ch, mono = read([base])
assert ch == 1
ch, centre = read([dict(base, pan=0)])
assert ch == 1 and np.array_equal(mono, centre)

ch, left = read([dict(base, pan=-1)])
assert ch == 2 and np.array_equal(left[:, 0], mono[:, 0]) and not left[:, 1].any()

ch, both = read([dict(base, pan=1), dict(base, at=2.0)])
first, second = both[: int(1.9 * r.SR)], both[int(2.0 * r.SR):]
assert not first[:, 0].any() and first[:, 1].any()
assert np.array_equal(second[:, 0], second[:, 1]) and second.any()

moved = st.place(np.ones(100), {"pan": -1, "pan_to": 1})
assert moved[0, 0] == 1 and moved[0, 1] == 0 and moved[-1, 0] == 0 and moved[-1, 1] == 1
faded = st.fade(np.ones(100), {"fade_in": 0.1, "fade_out": 0.1}, 100)
assert faded[0] == 0 and faded[-1] == 0 and faded[50] == 1
assert not st.wants_stereo([None, {"pan": "left"}, {"pan": float("nan")}])
plan = {"events": [{"event": "card slides in", "sfx": "ding", "at": 1.0, "pan": -0.5, "pan_to": 0.5, "fade_out": 0.1}]}
cue = sp.compile_plan(plan, r.effect)["cues"][0]
assert cue["pan"] == -0.5 and cue["pan_to"] == 0.5 and cue["fade_out"] == 0.1
assert not sp.compile_plan({"events": [dict(plan["events"][0], pan_to=2)]}, r.effect)["ok"]

x = np.sin(np.arange(1000) * 0.05)
assert st.shape(x, {}, r.SR) is x
assert len(st.shape(x, {"pitch": 2}, r.SR)) == 500 and len(st.shape(x, {"pitch": 0.5}, r.SR)) == 2000
assert len(st.shape(x, {"reverb": 0.3}, r.SR)) == 1000 + int(st.REVERB_SECONDS * r.SR)
low = sp.resolve([{"peak_at": 10.0, "name": "swell", "pitch": 0.5}], r.effect)[0]["at"]
plain = sp.resolve([{"peak_at": 10.0, "name": "swell"}], r.effect)[0]["at"]
assert abs((10.0 - low) - 2 * (10.0 - plain)) < 0.01

if shutil.which("ffmpeg"):  # a mono stem keeps its level on both sides
    with tempfile.TemporaryDirectory() as tmp:
        src, out = os.path.join(tmp, "m.wav"), os.path.join(tmp, "s.wav")
        r.write_wav(src, 0.5 * np.sin(np.arange(r.SR) * 0.05))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-af", st.UPMIX, out], check=True)
        with wave.open(src, "rb") as a, wave.open(out, "rb") as b:
            one = np.frombuffer(a.readframes(r.SR), np.int16).astype(int)
            two = np.frombuffer(b.readframes(r.SR), np.int16).reshape(-1, 2).astype(int)
        assert np.abs(two - one[:, None]).max() <= 1
# mono downmix of a panned cue: no phase cancel, never louder than the centred cue
down = st.place(x, {"pan": -0.6, "pan_to": 0.8}).mean(axis=1)
assert np.all(down * x >= 0) and np.all(np.abs(down) <= np.abs(x) + 1e-12)
assert np.all(np.abs(down) >= 0.5 * np.abs(x) - 1e-12)

# buses: own stem per bus, plain stem as before, stale stems removed
with tempfile.TemporaryDirectory() as tmp:
    sfx, ui = os.path.join(tmp, "sfx.wav"), os.path.join(tmp, "sfx_ui.wav")
    assert r.sfx_track([base, dict(base, at=2.0, bus="ui")], 3.0, sfx) == 2 and os.path.exists(ui)
    with wave.open(sfx, "rb") as f:
        plain = np.frombuffer(f.readframes(f.getnframes()), np.int16)
    assert np.array_equal(plain.astype(float), mono[:, 0])
    assert r.sfx_track([base], 3.0, sfx) == 1 and not os.path.exists(ui)
assert not sp.compile_plan({"events": [dict(plan["events"][0], bus="music")]}, r.effect)["ok"]
assert sp.compile_plan({"events": [dict(plan["events"][0], bus="ui")]}, r.effect)["cues"][0]["bus"] == "ui"

if shutil.which("ffmpeg"):  # the real mux runs with voice, music and two buses, mono and stereo
    with tempfile.TemporaryDirectory() as tmp:
        video, voice, sfx = (Path(tmp) / n for n in ("v.mp4", "voice.wav", "sfx.wav"))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=s=64x64:d=3",
                        "-c:v", "mpeg4", str(video)], check=True)
        r.write_wav(voice, 0.3 * np.sin(np.arange(r.SR) * 0.05))
        for pan in (0, 0.5):
            cues = [dict(base, pan=pan), dict(base, bus="ui"), dict(base, at=2.0, bus="atmosphere")]
            assert r.sfx_track(cues, 3.0, sfx) == 3
            final = Path(tmp) / f"out{int(pan * 10)}.mp4"
            r.mux(video, final, 3.0, [(voice, 0.2, 1.0)], (voice, "wav"), 0.35, sfx)
            assert final.stat().st_size > 0
print("sound_stereo: ok")
