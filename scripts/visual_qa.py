"""Visual QA: automatic frame checks that need no window.CHECKS (project visual-engine-v2, task A1).

Pure numpy on an HxWx3 uint8 frame. Thresholds are first guesses, NOT yet measured on real videos:
report only, never block a render on them until the baseline (task A3) is done. It does not judge beauty.
"""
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


def report(frames):
    """frames: [(seconds, rgb)] -> report lines."""
    hits = {}
    for t, rgb in frames:
        for kind in findings(rgb):
            hits.setdefault(kind, []).append(t)
    if not hits:
        return [f"visual qa: {len(frames)} frames, no dark, blown, flat or empty frame (looks are not judged)"]
    return [f"visual qa (warning): {kind} at " + ", ".join(f"{t:.1f}s" for t in ts[:6]) for kind, ts in sorted(hits.items())]
