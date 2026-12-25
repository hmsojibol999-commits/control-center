"""Tests for sound_qa (numpy only, no ffmpeg)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sound_qa as qa

RATE = qa.SR
tone = 0.2 * np.sin(2 * np.pi * 1000 * np.arange(RATE) / RATE)
same = qa.measure(np.stack([tone, tone], axis=1))
assert same["stereo"]["correlation"] == 1 and same["stereo"]["mono_loss_db"] == 0 and same["bands"]["mid"] > 0.99
flipped = qa.measure(np.stack([tone, -tone], axis=1))
assert flipped["stereo"]["correlation"] == -1 and flipped["stereo"]["mono_loss_db"] > 3
assert qa.measure(tone[:, None])["stereo"] is None
assert any("mono risk" in f for f in qa.findings(flipped, None, 0, []))

# a short burst whose loudest part is 0.1 s after its start (the effect is made at 44100, like the renderer's)
burst = np.zeros(int(0.2 * 44100))
burst[int(0.09 * 44100):int(0.11 * 44100)] = 0.5


def effect(name):
    return burst if name == "click" else None


def stem(*peaks):
    x = np.zeros((3 * RATE, 1))
    for peak in peaks:
        x[int((peak - 0.01) * RATE):int((peak + 0.01) * RATE)] = 0.5
    return x


rows = qa.sync([{"name": "click", "at": 0.9}], {"": stem(1.0)}, effect)
assert rows[0]["status"] == "ok" and abs(rows[0]["error_ms"]) <= 5, rows
rows = qa.sync([{"name": "click", "at": 0.9, "peak_at": 1.0}], {"": stem(1.1)}, effect)
assert rows[0]["status"] == "off" and 90 <= rows[0]["error_ms"] <= 110, rows
rows = qa.sync([{"name": "click", "at": 0.9, "bus": "ui"}, {"name": "nope", "at": 1}], {"": stem(1.0)}, effect)
assert [r["status"] for r in rows] == ["missing", "unknown sound"], rows
rows = qa.sync([{"name": "click", "at": 0.9}, {"name": "click", "at": 0.95}], {"": stem(1.0, 1.05)}, effect)
assert all(r["status"].startswith("unsure") for r in rows), rows
assert qa.findings(same, {"lufs": -16, "true_peak_dbtp": -2}, 0, [])[0].startswith("ends while still loud")
assert qa.summary("no-such.mp4", [], "sfx.wav", effect) == ""
assert qa.summary("no-such.mp4", [{"name": "click", "at": 0.9}], "sfx.wav", effect).startswith("sound sync: could not check")
tone = np.full((qa.SR, 2), 0.1)
half = tone.copy()
half[qa.SR // 2:] = 0
assert qa.active_db(tone) == -20.0 and qa.active_db(half) == -20.0  # silence does not pull the level down
assert qa.active_db(tone * 0) is None
bed = qa.sync([{"at": 0, "name": "b", "bus": "atmosphere"}], {}, lambda name: np.ones(100))
assert bed[0]["status"] == "bed, not timed", bed
got = qa.levels({"": tone, "impacts": tone}, tone / 10, -6.0)
assert got == {"sfx": -20.0, "impacts": -20.0, "music": -46.0, "effects_over_music": 32.0}, got
assert "music" not in qa.levels({"": tone})
print("sound_qa: ok")
