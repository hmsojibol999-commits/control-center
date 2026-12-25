"""Recorded sound loading, stereo handling and ducking (numpy only: no network, no ffmpeg)."""
import hashlib
import io
import os
import sys
import tempfile
import urllib.error

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_html as r
import sound_assets as a
import sound_plan
import sound_stereo as s

data = b"sound"
entry = {"name": "x", "file": "x.wav", "source": "https://example.org/x.wav",
         "sha256": hashlib.sha256(data).hexdigest(), "channels": 1, "fallback": "click"}

with tempfile.TemporaryDirectory() as folder:
    assert a.fetch(entry, folder, lambda *_, **__: io.BytesIO(data)).read_bytes() == data
    assert a.fetch(entry, folder, None).read_bytes() == data  # cached: no second download
    try:
        a.fetch(dict(entry, sha256="0" * 64), folder, lambda *_, **__: io.BytesIO(data))
        raise AssertionError("a wrong hash was accepted")
    except ValueError:
        pass

# a busy host (429) is tried again; a missing file (404) is not
calls, waits = [], []


def busy(code, times):
    def open_(*_, **__):
        calls.append(code)
        if len(calls) <= times:
            raise urllib.error.HTTPError(entry["source"], code, "no", {}, None)
        return io.BytesIO(data)
    return open_


with tempfile.TemporaryDirectory() as folder:
    assert a.fetch(entry, folder, busy(429, 2), waits.append).read_bytes() == data
    assert len(calls) == 3 and waits == [2, 4]
with tempfile.TemporaryDirectory() as folder:
    calls.clear()
    try:
        a.fetch(entry, folder, busy(404, 9), waits.append)
        raise AssertionError("a 404 was accepted")
    except urllib.error.HTTPError:
        assert len(calls) == 1

stereo = np.zeros((1000, 2))
stereo[100:200, 0] = 0.2
ready = a.prepare(stereo)
assert ready.shape == (900, 2) and abs(np.abs(ready).max() - a.PEAK) < 1e-9
shaped = s.shape(ready, {"pitch": 2, "fade_in": 0.001}, a.SR)
assert shaped.ndim == 2 and len(shaped) == 450
assert s.shape(ready, {}, a.SR) is ready
assert s.place(ready, {"pan": 1})[:, 0].max() == 0
assert sound_plan.lag(ready) < 0.02

# a missing file plays the synth fallback and is recorded as a fallback
a._items = {"x": dict(entry, source="http://example.org/x.wav", sha256="1" * 64)}
assert np.array_equal(r.effect("x"), r.effect("click"))
assert a.NOTES["x"].startswith("fallback")

assert s.duck_filter([]) == ""
assert s.duck_filter([1.0]).count("volume=eval=frame") == 1
# same category -> same loudness, whatever the file level; peaks stay under the cap
tone = np.sin(2 * np.pi * 440 * np.arange(a.SR) / a.SR)
loud, quiet = a.level(tone * 0.7, "impact"), a.level(tone * 0.05, "impact")
assert abs(a.loudness(loud) - a.LOUDNESS["impact"]) < 0.1 and abs(a.loudness(quiet) - a.loudness(loud)) < 0.1
click = np.zeros(a.SR)
click[0] = 0.7
assert abs(np.abs(a.level(click, "impact")).max() - a.MAX_PEAK) < 1e-9
assert a.level(tone, None) is tone
# a short room tone is repeated to the full length with no silent hole
room = a.prepare(np.random.default_rng(1).standard_normal((3 * a.SR, 2)) * 0.1, 5.0, repeat=True)
assert len(room) == 5 * a.SR and min(np.abs(room[i:i + 4410]).max() for i in range(0, 4 * a.SR, 4410)) > 0.1
# synth effects sit at their group target too (or at the peak cap, for very short ones)
import sfx_library  # noqa: E402
import build_sound_timing as built  # noqa: E402

for name in [*built.BUILT_IN, *sfx_library.B]:
    x = r.effect(name)
    off = a.loudness(x) - a.LOUDNESS[a.synth_category(name)]
    assert np.abs(x).max() <= a.MAX_PEAK + 1e-9 and (abs(off) < 0.1 or abs(np.abs(x).max() - a.MAX_PEAK) < 1e-9), (name, off)
    if abs(off) > 3:
        print(f"short synth held by the peak cap: {name} {off:+.1f} dB")
assert r.effect("no_such_sound") is None
print("sound_assets: ok")
