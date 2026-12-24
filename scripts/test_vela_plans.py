"""The three VELA sound plans (task S6) compile cleanly and are really different arrangements."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_html as r
import sound_plan

names = []
for key in "abc":
    path = Path(__file__).resolve().parent.parent / f"examples/sound/vela-{key}.json"
    plan = json.loads(path.read_text())
    result = sound_plan.compile_plan(plan, r.effect)
    print(key, len(result["cues"]), result["errors"], result["warnings"])
    assert result["ok"] and not result["warnings"], (key, result["errors"], result["warnings"])
    assert all(0 <= c["at"] < 9.2 for c in result["cues"]), key
    names.append(tuple(c["name"] for c in result["cues"]))
assert len(set(names)) == 3
print("vela_plans: ok")
