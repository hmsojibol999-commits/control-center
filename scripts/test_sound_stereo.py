"""Tests for sound_stereo and the stereo path of render_html.sfx_track."""
import os
import shutil
import subprocess
import sys
import tempfile
import wave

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
print("sound_stereo: ok")
