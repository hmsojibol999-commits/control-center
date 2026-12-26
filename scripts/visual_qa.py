"""Visual QA: automatic frame checks that need no window.CHECKS (project visual-engine-v2, task A1).

Pure numpy on an HxWx3 uint8 frame. Thresholds are first guesses, NOT yet measured on real videos:
report only, never block a render on them until the baseline (task A3) is done. It does not judge beauty.
"""
import io

import numpy as np

DARK_MEAN = 30       # mean brightness (0-255) below this, with no bright detail = dark
DARK_P99 = 90
BLOWN_SHARE = 0.6    # share of pixels at 250 or more
FLAT_RANGE = 40      # p99.5 - p0.5 brightness
EMPTY_SHARE = 0.003  # share of pixels that differ from the median by more than 12


def measure(rgb):
    a = np.asarray(rgb, dtype=np.float64)
    y = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    low, high, p99 = np.percentile(y, [0.5, 99.5, 99])
    return {"mean": float(y.mean()), "p99": float(p99), "range": float(high - low), "low": float(low),
            "blown": float((y >= 250).mean()), "detail": float((np.abs(y - np.median(y)) > 12).mean())}


def findings(rgb):
    """-> list of kinds for one frame. near_empty wins over flat."""
    m = measure(rgb)
    out = []
    if m["mean"] < DARK_MEAN and m["p99"] < DARK_P99:
        out.append("dark")
    if m["blown"] > BLOWN_SHARE and m["low"] > 150 and m["detail"] > EMPTY_SHARE:  # washed out, not a white design
        out.append("blown")
    if m["detail"] <= EMPTY_SHARE:
        out.append("near_empty")
    elif m["range"] < FLAT_RANGE:
        out.append("flat")
    return out


MIN_CONTRAST = 3.0    # WCAG ratio for large text; first guess, warning only
OVERLAP_SHARE = 0.25  # of the smaller text box


def contrast(rgb):
    """Best-case contrast inside a text box: darkest vs brightest pixels (2nd and 98th percentile)."""
    c = np.asarray(rgb, dtype=np.float64) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    lum = 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]
    low, high = np.percentile(lum, [2, 98])
    return float((high + 0.05) / (low + 0.05))


def overlaps(boxes):
    """boxes: [{id,up,text,x,y,w,h}] -> text pairs that cover each other. Parent/child and same-text layers are skipped."""
    out = []
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a["text"] == b["text"] or a["id"] in b.get("up", []) or b["id"] in a.get("up", []):
                continue
            w = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            h = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
            if w > 0 and h > 0 and w * h > OVERLAP_SHARE * min(a["w"] * a["h"], b["w"] * b["h"]):
                out.append((a["text"], b["text"]))
    return out


def text_lines(moments):
    """moments: [(seconds, rgb, boxes)] -> report lines. A finding counts only if seen twice (fades are not faults)."""
    hits = {}
    for t, rgb, boxes in moments:
        for b in boxes:
            crop = rgb[max(0, int(b["y"])):max(0, int(b["y"] + b["h"])), max(0, int(b["x"])):max(0, int(b["x"] + b["w"]))]
            if crop.size and contrast(crop) < MIN_CONTRAST:
                hits.setdefault(f"low text contrast '{b['text'][:30]}'", []).append(t)
        for one, two in overlaps(boxes):
            hits.setdefault(f"text overlap '{one[:20]}' / '{two[:20]}'", []).append(t)
    seen = [(k, ts) for k, ts in sorted(hits.items()) if len(set(ts)) > 1]  # two moments, not two layers in one frame
    if not seen:
        return ["visual qa text: no repeated low contrast or overlap (canvas text is not checked)"]
    return [f"visual qa (warning): {k} at {ts[0]:.1f}-{ts[-1]:.1f}s" for k, ts in seen[:6]]


def blocking(frames):
    """-> message when at least half of the frames are near empty (a broken or blank picture), else None.
    Only this blocks: dark/flat/blown/text findings are often intended and stay warnings."""
    empty = [t for t, rgb in frames if "near_empty" in findings(rgb)]
    if not frames or len(empty) * 2 < len(frames):
        return None
    return (f"VISUAL QA FAIL: {len(empty)} of {len(frames)} frames are near empty (at "
            + ", ".join(f"{t:.1f}s" for t in empty[:6]) + "); if intended, set window.QA_OVERRIDE='reason'")


def gate(page, seek, shot, times):
    """Full render step -> (stop, line). A written window.QA_OVERRIDE lets it pass. A scan error never stops a render."""
    try:
        from PIL import Image
        frames = []
        for t in times:
            seek(t)
            frames.append((t, np.asarray(Image.open(io.BytesIO(shot(t))).convert("RGB"))))
        message = blocking(frames)
        if not message:
            return False, "visual qa gate: passed (only near-empty video is blocked; looks are not judged)"
        reason = str(page.evaluate("() => typeof window.QA_OVERRIDE === 'string' ? window.QA_OVERRIDE : ''")).strip()
        if reason:
            return False, f"visual qa gate: overridden ({reason[:200]}) | {message}"
        return True, message
    except Exception as error:
        return False, f"visual qa gate: skipped ({str(error)[:120]})"


def scan(page, seek, shot, times, dom_js):
    """Preview step: seek, take a css-scale screenshot (bytes) and the DOM text boxes. Never raises."""
    try:
        from PIL import Image
        frames, moments = [], []
        for t in times:
            seek(t)
            boxes = page.evaluate(dom_js)["boxes"]
            rgb = np.asarray(Image.open(io.BytesIO(shot(t))).convert("RGB"))
            frames.append((t, rgb))
            moments.append((t, rgb, boxes))
        stop = blocking(frames)
        return ([stop] if stop else []) + report(frames) + [plainest(frames)] + text_lines(moments)
    except Exception as error:
        return [f"visual qa: skipped ({str(error)[:120]})"]


def edge_share(rgb):
    """Share of pixels with a clear brightness step to a neighbour: a rough sign of visible detail."""
    y = np.asarray(rgb, dtype=np.float64)[..., :3].mean(axis=2)
    step = np.maximum(np.abs(np.diff(y, axis=0))[:, :-1], np.abs(np.diff(y, axis=1))[:-1, :])
    return float((step > 8).mean())


def plainest(frames, count=3):
    """A ranking, not a verdict (no measured threshold): the frames to open and enrich first."""
    ranked = sorted((edge_share(rgb), t) for t, rgb in frames)[:count]
    return "plainest moments (look at these first): " + ", ".join(f"{t:.1f}s ({share * 100:.1f}% edges)" for share, t in ranked)


def report(frames):
    """frames: [(seconds, rgb)] -> report lines."""
    hits = {}
    for t, rgb in frames:
        for kind in findings(rgb):
            hits.setdefault(kind, []).append(t)
    if not hits:
        return [f"visual qa: {len(frames)} frames, no dark, blown, flat or empty frame (looks are not judged)"]
    return [f"visual qa (warning): {kind} at " + ", ".join(f"{t:.1f}s" for t in ts[:6]) for kind, ts in sorted(hits.items())]
