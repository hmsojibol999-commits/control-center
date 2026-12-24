"""Tests for sound_plan (numpy + render_html.effect)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_html as r
import sound_plan as p

old = {"at": 1.0, "name": "pop", "volume": 0.3}
assert p.resolve([old], r.effect)[0] is old

for name in ("pop", "whoosh", "whoosh_long", "impact"):
    cue = p.resolve([{"peak_at": 5.0, "name": name}], r.effect)[0]
    assert abs(cue["at"] + p.lag(r.effect(name)) - 5.0) < 0.002, name

assert p.resolve([{"peak_at": 0.0, "name": "whoosh_long"}], r.effect)[0]["at"] == 0.0
assert p.resolve([{"peak_at": 2.0, "name": "nope"}], r.effect)[0]["at"] == 2.0

plan = {"silence": [[3.0, 3.5]], "events": [
    {"event": "logo lands", "sfx": "impact", "peak_at": 4.0, "layer": "lead"},
    {"event": "card slides", "sfx": "kenney_x", "at": 1.0}]}
res = p.compile_plan(plan, r.effect, [{"name": "kenney_x", "fallback": "click"}])
assert res["ok"] and not res["warnings"], res
assert [c["name"] for c in res["cues"]] == ["click", "impact"]

# a catalog name the renderer can play stays: the recording, not the synth fallback
known = lambda name: r.effect("click") if name == "rec_x" else r.effect(name)
res = p.compile_plan({"events": [{"event": "e", "sfx": "rec_x", "at": 1.0}]}, known,
                     [{"name": "rec_x", "fallback": "pop"}])
assert [c["name"] for c in res["cues"]] == ["rec_x"], res

bad = p.compile_plan({"events": [{"sfx": "pop", "at": 1}, {"event": "x", "sfx": "nope", "at": 1}]}, r.effect)
assert not bad["ok"] and len(bad["errors"]) == 2, bad

tail = {"silence": [[3.0, 3.5]], "events": [{"event": "e", "sfx": "whoosh_long", "at": 2.5}]}
assert "silence" in " ".join(p.compile_plan(tail, r.effect)["warnings"])

crowd = {"events": [{"event": "e", "sfx": "ding", "at": 1.0, "layer": "lead"} for _ in range(4)]}
notes = " ".join(p.compile_plan(crowd, r.effect)["warnings"])
assert "at once" in notes and "two lead" in notes
print("sound_plan: ok")
