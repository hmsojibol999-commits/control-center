#!/usr/bin/env python3
"""ALT ENGINE storyboard validator (planning check only; see ALT_ENGINE.md section 9).

Usage: python3 scripts/alt_storyboard_validate.py storyboard.json
Exit 0 = no errors (warnings may exist), 1 = errors, 2 = usage.
It checks what the storyboard declares. It cannot judge facts, art or the rendered page.
"""
import json
import math
import re
import sys

ACTIONS = {"reveal", "flow", "move", "assemble", "separate", "build", "highlight", "label", "compare", "chart", "camera"}
STATUS = {"verified", "uncertain", "corrected"}
SHORT_RANGE = (45.0, 90.0)
MAX_SECONDS = 600.0  # render_html limit
GAP = 0.25           # largest hole between two scenes
STILL = 5.0          # seconds without new visible information


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _words(text):
    return " ".join(re.findall(r"[\w']+", str(text).lower()))


def _list(obj, key, errors, tag, kind=dict):
    v = obj.get(key, [])
    if isinstance(v, list) and all(isinstance(x, kind) for x in v):
        return v
    errors.append(f"{tag}: {key} must be a list of {'objects' if kind is dict else 'text'}")
    return []


def _by_id(items, errors, what):
    out = {}
    for item in items:
        i = item.get("id")
        if not isinstance(i, str) or not i:
            errors.append(f"{what}: id must be non-empty text")
        elif i in out:
            errors.append(f"{what}: duplicate id {i}")
        else:
            out[i] = item
    return out


INSIDE = {"section", "cutaway", "exploded"}
CLOSE = INSIDE | {"closeup"}
VIEWS = CLOSE | {"whole", "system", "schematic", "process", "graph"}


def gates(parts, good, page):
    """Hard detail rules of ALT_ENGINE.md section 0."""
    errors, located, close, inside = [], set(), set(), set()
    for a, b, s, tag in good:
        view = str(s.get("view"))
        if view not in VIEWS:
            errors.append(f"{tag}: view must be one of {', '.join(sorted(VIEWS))}")
        names = _list(s, "introduces", errors, tag, str) + _list(s, "labels", errors, tag, str)
        if view in ("whole", "system"):
            located.update(_list(s, "locates", errors, tag, str))
        if view in CLOSE:
            detail = set(_list(s, "detail", errors, tag, str)) - {""}
            if len(detail) < 5:
                errors.append(f"{tag}: {view} view needs at least 5 drawn pieces in detail")
            for d in sorted(detail):
                if page is not None and not re.search(rf"[\"'`]{re.escape(d)}[\"'`]", page):
                    errors.append(f"{tag}: detail '{d}' is not in the page")
            for pid in names:
                if pid not in located:
                    errors.append(f"{tag}: {pid} shown close before a locator scene")
                close.add(pid)
                if view in INSIDE:
                    inside.add(pid)
        steps = _list(s, "steps", errors, tag, str)
        if len(steps) > len([x for x in _list(s, "actions", errors, tag) if x.get("type") != "camera"]):
            errors.append(f"{tag}: every process step needs its own action")
    for pid, p in parts.items():
        if p.get("important") is True:
            if pid not in close:
                errors.append(f"component {pid}: no close view")
            if pid not in inside and not str(p.get("inside_na") or "").strip():
                errors.append(f"component {pid}: no inside view (or give inside_na reason)")
    if good:
        total = max(g[1] for g in good)
        comps = {str(g[2].get("composition")) for g in good}
        need = max(3, math.ceil(total / 8))
        if len(comps) < need:
            errors.append(f"need at least {need} different drawings, got {len(comps)}")
        if len({str(g[2].get("view")) for g in good}) < 3:
            errors.append("need at least 3 kinds of view")
        if good[-1][2].get("view") not in ("whole", "system"):
            errors.append("last scene must show the whole system")
    return errors


def validate(data, page=None):
    errors, warnings = [], []
    if not isinstance(data, dict):
        return ["top level must be an object"], warnings
    mode, dur, target = data.get("mode"), data.get("duration"), data.get("target_seconds")
    if mode not in ("short", "long"):
        errors.append("mode must be 'short' or 'long'")
    if not _num(dur) or dur <= 0:
        errors.append("duration must be a number above 0")
        dur = None
    elif dur > MAX_SECONDS:
        errors.append(f"duration {dur} s is above the renderer limit of {MAX_SECONDS:.0f} s")
    if target is not None and (not _num(target) or target <= 0):
        errors.append("target_seconds must be a number above 0")
    elif dur and target and abs(dur - target) > target * 0.1:
        errors.append(f"duration {dur} s is more than 10% from the target {target} s")
    elif dur and target is None and mode == "short" and not SHORT_RANGE[0] <= dur <= SHORT_RANGE[1]:
        warnings.append(f"short video is {dur} s (usual {SHORT_RANGE[0]:.0f}-{SHORT_RANGE[1]:.0f} s)")
    if data.get("voice_measured") is not True:
        warnings.append("voice not measured: timings are estimates")

    claims = _by_id(_list(data, "claims", errors, "top"), errors, "claim")
    parts = _by_id(_list(data, "components", errors, "top"), errors, "component")
    processes = _by_id(_list(data, "processes", errors, "top"), errors, "process")
    script = _list(data, "script", errors, "top", str)
    scenes = _list(data, "scenes", errors, "top")
    if not claims:
        errors.append("claims is empty: map every important claim to visual evidence")
    if not script:
        errors.append("script is empty: list the narration sentences")
    if not scenes:
        errors.append("scenes is empty")
        return errors, warnings

    for cid, c in claims.items():
        if not str(c.get("evidence") or "").strip():
            errors.append(f"claim {cid}: no visual evidence")
        status = c.get("status")
        if not isinstance(status, str) or status not in STATUS:
            errors.append(f"claim {cid}: status must be verified, uncertain or corrected")
        elif status != "verified" and not c.get("note"):
            errors.append(f"claim {cid}: {status} claim needs a note")
        if status in ("verified", "corrected") and not c.get("source"):
            errors.append(f"claim {cid}: no source")

    ids = set()
    good = []
    for n, s in enumerate(scenes, 1):
        sid = s.get("id", n)
        tag = f"scene {sid}"
        if str(sid) in ids:
            errors.append(f"{tag}: duplicate id")
        ids.add(str(sid))
        a, b = s.get("start"), s.get("end")
        if not _num(a) or not _num(b) or a < 0 or b <= a:
            errors.append(f"{tag}: need numbers 0 <= start < end")
            continue
        good.append((a, b, s, tag))
    good.sort(key=lambda g: g[0])

    if good:
        if good[0][0] > GAP:
            errors.append(f"nothing before {good[0][3]} for {good[0][0]:.1f} s")
        for p, c in zip(good, good[1:]):
            if c[0] < p[1] - 0.001:
                errors.append(f"{c[3]} overlaps {p[3]}")
            elif c[0] - p[1] > GAP:
                errors.append(f"gap of {c[0] - p[1]:.1f} s before {c[3]}")
        end = max(g[1] for g in good)
        if dur and abs(end - dur) > 0.5:
            errors.append(f"scenes end at {end} s but duration is {dur} s")

    covered, introduced, shown_steps, views, changes = set(), set(), [], {}, []
    narration = []
    previous = None
    for a, b, s, tag in good:
        said = str(s.get("narration") or "")
        narration.append(said)
        comp, view = s.get("composition"), s.get("view")
        if not isinstance(comp, str) or not comp or not isinstance(view, str) or not view:
            errors.append(f"{tag}: composition and view must be non-empty text")
            comp = view = None
        elif views.setdefault(comp, view) != view:
            errors.append(f"{tag}: drawing '{comp}' is used as '{views[comp]}' and '{view}': a new view needs its own drawing")
        real = []
        for act in _list(s, "actions", errors, tag):
            kind, what, at = act.get("type"), str(act.get("what") or "").strip(), act.get("at")
            if not isinstance(kind, str) or kind not in ACTIONS or not what:
                errors.append(f"{tag}: action needs a known type and what")
                continue
            if not _num(at) or not a <= at < b:
                errors.append(f"{tag}: action '{what}' needs at inside the scene")
                continue
            if kind != "camera":
                real.append((kind, _words(what)))
                changes.append(at)
        if not real:
            errors.append(f"{tag}: no visible action (a camera move or zoom alone explains nothing)")
        current = (comp, tuple(sorted(real)))
        if comp and real and current == previous:
            errors.append(f"{tag}: same drawing and same actions as the scene before")
        previous = current

        refs = _list(s, "claims", errors, tag, str)
        for cid in refs:
            if cid not in claims:
                errors.append(f"{tag}: unknown claim {cid}")
        covered.update(refs)
        if said and not refs:
            warnings.append(f"{tag}: narration without a claim (fine only for a hook or ending)")
        labels = set(_list(s, "labels", errors, tag, str))
        new = _list(s, "introduces", errors, tag, str)
        for pid in list(new) + sorted(labels - set(new)):
            if pid not in parts:
                errors.append(f"{tag}: unknown component {pid}")
        for pid in new:
            if pid not in introduced and pid not in labels:
                errors.append(f"{tag}: component {pid} introduced without a label")
            introduced.add(pid)
        shown_steps += _list(s, "steps", errors, tag, str)

    errors += gates(parts, good, page)
    for cid in claims:
        if cid not in covered:
            errors.append(f"claim {cid}: no scene explains it")
    for pid, p in parts.items():
        if p.get("important") is True and pid not in introduced:
            errors.append(f"component {pid}: important but never introduced")
    told = f" {_words(' '.join(narration))} "
    for line in script:
        if f" {_words(line)} " not in told:
            errors.append(f"script line not in any scene: {line[:60]}")

    first = list(dict.fromkeys(shown_steps))
    known = set()
    for pid, p in processes.items():
        steps = _list(p, "steps", errors, f"process {pid}", str)
        if not steps:
            errors.append(f"process {pid}: no steps")
        keys = [f"{pid}:{x}" for x in steps]
        known.update(keys)
        for k in keys:
            if k not in first:
                errors.append(f"process step {k} is never shown")
        order = [first.index(k) for k in keys if k in first]
        if order != sorted(order):
            errors.append(f"process {pid}: steps first appear in the wrong order")
    for k in first:
        if k not in known:
            errors.append(f"unknown process step {k}")

    if good:
        marks = sorted(changes) + [good[-1][1]]
        last = good[0][0]
        for t in marks:
            if t - last > STILL:
                warnings.append(f"no new visible information from {last:.1f} to {t:.1f} s")
            last = t
        total = sum(b - a for a, b, _, _ in good)
        use = {}
        for a, b, s, _ in good:
            key = str(s.get("composition"))
            use[key] = use.get(key, 0) + b - a
        for key, sec in use.items():
            if len(good) >= 4 and sec > total * 0.4:
                warnings.append(f"drawing '{key}' fills {sec / total:.0%} of the video: draw more compositions")
    return errors, warnings


def main(argv):
    if len(argv) not in (2, 3):
        print("usage: alt_storyboard_validate.py storyboard.json [page.html]")
        return 2
    try:
        with open(argv[1], encoding="utf-8") as f:
            data = json.load(f)
        page = None
        if len(argv) == 3:
            with open(argv[2], encoding="utf-8") as f:
                page = f.read()
    except (OSError, ValueError) as e:
        print(f"ERROR cannot read JSON: {e}")
        return 1
    errors, warnings = validate(data, page)
    for e in errors:
        print("ERROR", e)
    for w in warnings:
        print("WARN ", w)
    print(f"{len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
