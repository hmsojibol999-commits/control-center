"""Voice measures (task 11): pitch, pauses and energy over time. numpy only, no model.

Pitch uses the YIN method on 40 ms frames. It measures the whole mix: with music under the voice the number
is less trustworthy, so it is marked unsure when few frames are clearly pitched.
"""
import numpy as np

SR = 16000
FRAME, HOP = 640, 160            # 40 ms, 10 ms
FMIN, FMAX = 60, 420
YIN_LIMIT = 0.15
PAUSE_DB, PAUSE_MIN = -40, 0.25  # same level as silence; shorter gaps are normal speech


def frame_pitch(frame):
    """Pitch of one frame in Hz, or None when it has no clear period."""
    lo, hi = SR // FMAX, SR // FMIN
    window = len(frame) - hi
    head = frame[:window]
    diff = np.array([np.sum((head - frame[lag:lag + window]) ** 2) for lag in range(1, hi + 1)])
    total = np.cumsum(diff)
    norm = diff * np.arange(1, hi + 1) / np.maximum(total, 1e-12)
    for i in range(lo - 1, hi - 1):
        if norm[i] < YIN_LIMIT:
            while i + 1 < hi - 1 and norm[i + 1] < norm[i]:
                i += 1
            a, b, c = norm[i - 1], norm[i], norm[i + 1]
            shift = 0.5 * (a - c) / (a - 2 * b + c) if a - 2 * b + c else 0.0
            return SR / (i + 1 + shift)
    return None


def rms_db(x):
    return float(20 * np.log10(max(float(np.sqrt(np.mean(x ** 2))) if x.size else 0.0, 1e-6)))


def measure(samples, offset=0.0):
    """samples: float32 mono 16 kHz in -1..1."""
    levels = np.array([rms_db(samples[i:i + HOP]) for i in range(0, max(len(samples) - HOP + 1, 0), HOP)])
    active = levels > PAUSE_DB
    out = {"pitch": None, "pauses": [], "energy": [], "voice_start": None, "voice_end": None}
    for second in range(int(np.ceil(len(samples) / SR))):
        out["energy"].append({"t": round(offset + second, 2), "db": round(rms_db(samples[second * SR:(second + 1) * SR]), 1)})
    if not active.any():
        return out
    first, last = int(np.argmax(active)), len(active) - 1 - int(np.argmax(active[::-1]))
    out["voice_start"], out["voice_end"] = round(offset + first * HOP / SR, 2), round(offset + (last + 1) * HOP / SR, 2)
    begin = None
    for i in range(first, last + 1):
        if not active[i] and begin is None:
            begin = i
        elif active[i] and begin is not None:
            length = (i - begin) * HOP / SR
            if length >= PAUSE_MIN:
                out["pauses"].append({"start": round(offset + begin * HOP / SR, 2), "length": round(length, 2)})
            begin = None
    values, looked = [], 0
    for i in range(first, last + 1, 3):
        frame = samples[i * HOP:i * HOP + FRAME].astype(np.float64)
        if len(frame) < FRAME or rms_db(frame) <= PAUSE_DB:
            continue
        looked += 1
        hz = frame_pitch(frame)
        if hz:
            values.append(hz)
    if len(values) >= 10:
        low, mid, high = np.percentile(values, [10, 50, 90])
        share = len(values) / looked
        out["pitch"] = {"median_hz": round(float(mid)), "low_hz": round(float(low)), "high_hz": round(float(high)),
                        "pitched_share": round(share, 2), "unsure": share < 0.35}
    return out


def text_of(voice):
    lines = []
    p = voice["pitch"]
    if p:
        lines.append(f"pitch: median {p['median_hz']} Hz, range {p['low_hz']}-{p['high_hz']} Hz"
                     + (" (UNSURE: little clear pitch, music or noise?)" if p["unsure"] else ""))
    else:
        lines.append("pitch: not measurable")
    pauses = voice["pauses"]
    if pauses:
        longest = max(pauses, key=lambda x: x["length"])
        lines.append(f"pauses: {len(pauses)} of {PAUSE_MIN} s or more, average {sum(x['length'] for x in pauses) / len(pauses):.2f} s, "
                     f"longest {longest['length']} s at {longest['start']} s")
    else:
        lines.append("pauses: none")
    return "\n".join(lines)
