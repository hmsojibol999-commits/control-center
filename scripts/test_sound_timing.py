"""sound_timing.json (window.SOUNDS) agrees with the sounds, and struck sounds anchor on their onset."""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_sound_timing as b  # noqa: E402
import sound_plan as p  # noqa: E402

# a struck note: audible at once, loudest 0.4 s later
note = np.zeros(p.SR)
note[:p.SR // 10] = 0.3
note[int(0.4 * p.SR):int(0.42 * p.SR)] = 1.0
assert p.onset(note) == 0.0 and abs(p.lag(note) - 0.41) < 0.01
cue = p.resolve([{"name": "rec_vibes_c3", "peak_at": 2.0}, {"name": "rec_riser", "peak_at": 2.0}], lambda n: note)
assert cue[0]["at"] == 2.0 and abs(cue[1]["at"] - 1.59) < 0.01, cue

table = json.loads(b.OUT.read_text(encoding="utf-8"))
for name in b.sound_assets.items():
    assert table[name]["anchor"] == p.anchor(name), name
for name in [*b.BUILT_IN, *b.sfx_library.B]:  # synths need no download: recompute
    got = b.row(name, b.r.effect(name))
    assert got["anchor"] == table[name]["anchor"] and all(
        abs(got[k] - table[name][k]) <= 0.01 for k in ("onset", "peak", "length")), (name, got, table[name])
assert "window.SOUNDS={" in b.r.inject("<head></head>", [])
print("sound_timing: ok")
