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
print("sound_gate: ok")
