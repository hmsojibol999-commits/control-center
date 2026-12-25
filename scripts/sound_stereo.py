"""Stereo placement and fades for sfx cues (pure, numpy).

A cue opts in with pan (-1 left .. 1 right) or pan_to (moves from pan to pan_to while it plays).
Without them the sfx stem and the final mix stay as before. fade_in and fade_out are in seconds.
pitch (0.5..2) plays the sound faster or slower; reverb (0..1) is the wet share of a short tail.
bus (atmosphere, foley, ui, impacts) writes the cue to its own stem, ducked under speech in its own way.
Music is its own stem already. A cue without a bus stays in the plain effects stem, as before.
Balance law: the centre is unity on both sides, so a centred cue sounds as it did in mono.
"""
from pathlib import Path

import numpy as np

# Ducking under speech: (threshold, ratio, attack ms, release ms).
PLAIN_DUCK = (0.03, 3, 10, 250)
BUSES = {"atmosphere": (0.02, 6, 20, 400), "foley": (0.03, 3, 10, 250),
         "ui": (0.03, 2, 10, 200), "impacts": (0.03, 4, 5, 300)}

# ffmpeg filter for voice and music when the effects are stereo: mono goes to both sides at unity
# (the default upmix drops it 3 dB), stereo stays as it is.
UPMIX = "pan=stereo|FL=FL+FC|FR=FR+FC"


def _val(cue, key, low, high, default):
    v = cue.get(key) if isinstance(cue, dict) else None
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not np.isfinite(v):
        return default
    return float(min(high, max(low, v)))


def bus_of(cue):
    bus = cue.get("bus") if isinstance(cue, dict) else None
    return bus if isinstance(bus, str) and bus in BUSES else ""


def bus_path(path, bus):
    """Where the stem of a bus sits, next to the plain effects stem."""
    path = Path(path)
    return path.with_name(f"{path.stem}_{bus}{path.suffix}")


def wants_stereo(cues):
    return any(_val(c, "pan", -1, 1, 0.0) != 0 or _val(c, "pan_to", -1, 1, 0.0) != 0 for c in cues)


def fade(sound, cue, rate):
    fade_in, fade_out = _val(cue, "fade_in", 0, 10, 0.0), _val(cue, "fade_out", 0, 10, 0.0)
    if not fade_in and not fade_out:
        return sound
    out = np.array(sound, float)
    if fade_in:
        k = min(len(out), max(1, int(fade_in * rate)))
        out[:k] *= np.linspace(0, 1, k)
    if fade_out:
        k = min(len(out), max(1, int(fade_out * rate)))
        out[-k:] *= np.linspace(1, 0, k)
    return out


REVERB_SECONDS = 0.6


def speed(cue):
    return _val(cue, "pitch", 0.5, 2, 1.0)


def tail(cue):
    """Extra seconds the reverb adds after the sound."""
    return REVERB_SECONDS if _val(cue, "reverb", 0, 1, 0.0) else 0.0


def shape(sound, cue, rate):
    """Pitch, then reverb, then fades. A cue with none of them gets the same array back."""
    if np.ndim(sound) == 2:  # a stereo recording: each side on its own
        columns = [sound[:, c] for c in (0, 1)]  # kept: each slice makes a new object
        sides = [shape(column, cue, rate) for column in columns]
        return sound if sides[0] is columns[0] else np.stack(sides, axis=1)
    k, wet = speed(cue), _val(cue, "reverb", 0, 1, 0.0)
    if k != 1:
        sound = np.interp(np.arange(0, len(sound), k), np.arange(len(sound)), sound)
    if wet:
        import sound_presets
        sound = sound_presets.reverb(sound, wet, REVERB_SECONDS)
    return fade(sound, cue, rate)


def place(sound, cue):
    """Mono or stereo sound -> (n, 2) array, left and right. Pan balances a stereo recording."""
    start = _val(cue, "pan", -1, 1, 0.0)
    pan = np.linspace(start, _val(cue, "pan_to", -1, 1, start), len(sound))
    left, right = (sound, sound) if np.ndim(sound) == 1 else (sound[:, 0], sound[:, 1])
    return np.stack([left * np.minimum(1.0, 1.0 - pan), right * np.minimum(1.0, 1.0 + pan)], axis=1)


def duck_filter(times, depth=0.55):
    """ffmpeg filters (each ends with a comma) that dip the music around important hits when nobody speaks."""
    spans = []  # hits close together share one dip, so the music is not pushed down twice
    for t in sorted(t for t in times if isinstance(t, (int, float))):
        if spans and t - 0.12 <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], t + 0.6)
        else:
            spans.append([t - 0.12, t + 0.6])
    return "".join(f"volume=eval=frame:volume='1-{depth}*clip(min((t-{a:.3f})/0.1,({b:.3f}-t)/0.35),0,1)',"
                   for a, b in spans)
