"""The gate names every cue that the video would drop or replace (numpy only)."""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import sound_assets  # noqa: E402
import sound_gate as g  # noqa: E402


def effect(name):
    return None if name == "nope" else np.ones(10)


assert g.problems([{"at": 1, "name": "click", "volume": 0.5}], 5, effect) == []
bad = g.problems([{"at": 1, "name": "nope"}, {"at": 9, "name": "click"}, {"name": "click"}, "x"], 5, effect)
assert len(bad) == 4 and "unknown sound 'nope'" in bad[0] and "outside" in bad[1], bad
sound_assets.NOTES["rec_impact_small"] = "fallback: HTTP Error 503"
assert "recording missing" in g.problems([{"at": 1, "name": "rec_impact_small"}], 5, effect)[0]
assert g.line([]) == "sound gate: PASS" and g.line(bad).startswith("sound gate: FAIL")
# isolated timing: a struck sound that cannot reach its moment fails; a fade that moves the onset too
hit = np.zeros(4410)
hit[0:441] = 1.0


def one(name):
    return hit


assert g.quality([{"at": 1.0, "peak_at": 1.0, "name": "rec_tick_soft"}], one)[0] == []
lost = g.quality([{"at": 0.0, "peak_at": -0.5, "name": "rec_tick_soft"}], one)[0]
assert lost and "+500 ms" in lost[0], lost
# together: too many at once, two lead hits, one far louder than the rest
many = [{"at": 1.0, "name": "click", "volume": 0.1, "duck": True} for _ in range(5)] + [{"at": 3.0, "name": "click", "volume": 1.0}]
warns = " ".join(g.quality(many, one)[1])
assert "at once" in warns and "two lead" in warns and "+20 dB" in warns, warns
# long build before the moment, long ring after it, a loud hit on speech
slow = np.zeros(44100 * 7)
slow[44100 * 3:44100 * 3 + 2000] = 1.0
slow[-44100:] = 0.2
cue = [{"at": 0.0, "name": "rec_impact_cinema", "volume": 0.6}]
noted = " ".join(g.quality(cue, lambda n: slow, [(2.0, 4.0)])[1])
assert "before its moment" in noted and "rings" in noted and "on top of speech" in noted, noted
assert "on top of speech" not in " ".join(g.quality(cue, lambda n: slow, [(5.0, 6.0)])[1])
sheet = [{"t": 1.0, "what": "box lands", "sfx": "click"}, {"t": 2.0, "what": "caption", "sfx": None, "why": "text only"}]
ok = [{"at": 1.0, "peak_at": 1.0, "name": "click"}]
assert g.sheet_check(sheet, ok, 5, one) == []
bad = " ".join(g.sheet_check(sheet + [{"t": 3.0, "what": "logo"}], [{"at": 4.0, "peak_at": 4.0, "name": "click"}], 5, one))
assert "no click cue" in bad and "say why" in bad and "in no sheet row" in bad, bad
assert g.sheet_check([], ok, 5, one)
print("sound_gate: ok")
