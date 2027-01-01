#!/usr/bin/env python3
"""Unit test for scripts/alt_storyboard_validate.py (python only, no packages)."""
import copy
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from alt_storyboard_validate import validate  # noqa: E402

# The example in ALT_ENGINE.md must itself pass, so the rulebook and the validator cannot drift apart.
with open(os.path.join(HERE, "..", "ALT_ENGINE.md"), encoding="utf-8") as f:
    GOOD = json.loads(re.search(r"```json\n(.*?)```", f.read(), re.S).group(1))

fails = []


def case(name, mutate, want_err=None, want_warn=None):
    d = copy.deepcopy(GOOD)
    mutate(d)
    errs, warns = validate(d)
    ok = any(want_err in e for e in errs) if want_err else not errs
    if want_warn:
        ok = ok and any(want_warn in w for w in warns)
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  errs={errs} warns={warns}"))
    if not ok:
        fails.append(name)


def scene(**kw):
    return lambda d: d["scenes"][1].update(kw)


def two(**kw):
    def f(d):
        s = copy.deepcopy(d["scenes"][1])
        s.update(id=3, start=16, end=24, introduces=[], labels=[], steps=[])
        for a in s["actions"]:
            a["at"] += 8
        s.update(kw)
        d["scenes"][2] = s
    return f


case("rulebook example passes", lambda d: None)
case("mode missing", lambda d: d.pop("mode"), "mode must be")
case("zoom only scene", scene(actions=[{"type": "camera", "what": "zoom", "at": 9}]), "no visible action")
case("claim not explained", scene(claims=[]), "no scene explains it")
case("claim without source", lambda d: d["claims"][0].pop("source"), "no source")
case("uncertain without note", lambda d: d["claims"][0].update(status="uncertain"), "needs a note")
case("part without label", scene(labels=[]), "without a label")
case("important part missing", lambda d: d["components"].append({"id": "valve", "important": True}), "never introduced")
case("missing process step", scene(steps=["pump:fill"]), "never shown")
case("wrong step order", scene(steps=["pump:push", "pump:fill"]), "wrong order")
case("script line missing", lambda d: d["script"].append("Valves stop backflow."), "not in any scene")
case("repeated scene", two(), "same drawing and same actions")
case("one drawing as two views", two(view="top"), "needs its own drawing")
case("action outside scene", scene(actions=[{"type": "flow", "what": "x", "at": 30}]), "inside the scene")
case("timing gap", lambda d: d["scenes"][0].update(start=0.4), "nothing before")
case("target missed", lambda d: d.update(target_seconds=60), "from the target")
case("too long to render", lambda d: d.update(duration=700), "renderer limit")
case("still picture warns", scene(actions=[{"type": "flow", "what": "x", "at": 8}, {"type": "flow", "what": "y", "at": 8}]), None, "no new visible information")
case("unmeasured voice warns", lambda d: d.update(voice_measured=False), None, "not measured")
case("bad types do not crash", scene(claims=[[1]], view=[1], actions="x"), "must be")
case("bad status type does not crash", lambda d: d["claims"][0].update(status=[1]), "status must be")

case("no locator", lambda d: d["scenes"][0].update(locates=[]), "before a locator")
case("thin detail", scene(detail=["atria"]), "at least 5")
case("no inside view", scene(view="closeup"), "no inside view")
case("no system ending", lambda d: d["scenes"][2].update(view="graph"), "whole system")
case("step without action", scene(actions=[{"type": "flow", "what": "x", "at": 9}]), "own action")
if not any("not in the page" in e for e in validate(GOOD, "<html></html>")[0]):
    fails.append("page detail check")
if fails:
    print(f"{len(fails)} FAILED: {fails}")
    sys.exit(1)
print("ALL PASS")
