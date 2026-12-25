"""Recorded sounds named in sound_catalog.json: download once, check sha256, decode, trim.

load(name) gives (n,) or (n, 2) floats at 44100 Hz, or None with the reason in NOTES[name].
The caller then plays the synth fallback and must say so.
"""
import hashlib
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

CATALOG = Path(__file__).with_name("sound_catalog.json")
SR = 44100
MAX_SECONDS = 6.0
PEAK = 0.7  # every recording gets this peak, so cue volumes mean the same for all of them
MAX_BYTES = 25 * 1024 * 1024
# Effect cues: loudest 100 ms (RMS, dBFS) per category, so one cue volume means the same loudness.
# Short clicks cannot reach a high target under MAX_PEAK, so ui sits lowest. Not ear-checked.
LOUDNESS = {"ui": -24.0, "foley": -20.0, "transition": -18.0, "impact": -17.0, "music": -18.0, "atmosphere": -38.0}
MAX_PEAK = 0.9
# synth names have no catalog entry: their group decides the target. Every other synth counts as "music".
SYNTH_GROUPS = {
    "ui": "click tick pop blip beep double_beep toggle select back key typing ping lock unlock ticktock snap drip "
          "bubble data counter footstep",
    "foley": "knock page write stamp crumple footsteps clap glass splash bubbles net ball_bounce boing camera",
    "transition": "whoosh swish riser slide swipe whoosh_fast whoosh_long swoosh_up swoosh_down reverse riser_long "
                  "swell rewind fast_forward",
    "impact": "strike impact boom sub_drop stinger rise_hit transition_hit thud kick crash explosion door_close "
              "stomp bonk slap",
    "atmosphere": "room_tone crickets crowd_murmur wind rain waves traffic birds hum drone engine crackle static",
}


def synth_category(name):
    return next((group for group, names in SYNTH_GROUPS.items() if name in names.split()), "music")


_leveled = {}
NOTES = {}  # name -> "recorded" or "fallback: reason"
_items, _sounds = None, {}


def items():
    global _items
    if _items is None:
        _items = {a["name"]: a for a in json.loads(CATALOG.read_text(encoding="utf-8"))}
    return _items


def download(request, opener, sleep, tries=5):
    """Read the file; wait and try again when the host is busy (429 or 5xx)."""
    for attempt in range(tries):
        try:
            with opener(request, timeout=30) as response:
                return response.read(MAX_BYTES + 1)
        except urllib.error.HTTPError as error:
            if attempt == tries - 1 or error.code not in (429, 500, 502, 503, 504):
                raise
            after = str((error.headers or {}).get("Retry-After", ""))
            sleep(min(int(after) if after.isdigit() else 2 ** (attempt + 1), 30))


def fetch(entry, folder=None, opener=urllib.request.urlopen, sleep=time.sleep):
    folder = Path(folder or os.environ.get("SOUND_CACHE") or Path.home() / ".cache" / "docuvideo-sounds")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (entry["sha256"] + Path(entry["file"]).suffix)
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"]:
        return path
    if not entry["source"].startswith("https://"):
        raise ValueError("source is not https")
    request = urllib.request.Request(entry["source"], headers={"User-Agent": "docuvideo"})
    data = download(request, opener, sleep)
    if len(data) > MAX_BYTES or hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError("sha256 mismatch or file too large")
    part = path.with_suffix(".part")
    part.write_bytes(data)
    os.replace(part, path)
    return path


def decode(path, channels):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-protocol_whitelist", "file,pipe", "-i", str(path), "-vn",
                          "-f", "f32le", "-ac", str(channels), "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(float)
    return x.reshape(-1, 2) if channels == 2 else x


def loudness(x, window=0.1):
    """dBFS of the loudest window; a shorter sound counts the missing part as silence."""
    power = x ** 2 if x.ndim == 1 else (x ** 2).mean(axis=1)
    n = int(window * SR)
    total = np.concatenate([[0.0], np.cumsum(np.pad(power, (0, max(0, n - len(power)))))])
    return float(10 * np.log10(max((total[n:] - total[:-n]).max() / n, 1e-20)))


def level(x, category):
    """One gain to the category target, held back so the peak stays under MAX_PEAK."""
    if category not in LOUDNESS:
        return x
    gain = 10 ** ((LOUDNESS[category] - loudness(x)) / 20)
    return x * min(gain, MAX_PEAK / float(np.abs(x).max()))


def loop(x, length, fade=SR):
    """Repeat with an equal-power crossfade until there are at least `length` samples."""
    fade = min(fade, len(x) // 4)
    ramp = np.linspace(0, np.pi / 2, fade)
    up, down = np.sin(ramp), np.cos(ramp)
    if x.ndim == 2:
        up, down = up[:, None], down[:, None]
    out = x
    while fade and len(out) < length:
        out = np.concatenate([out[:-fade], out[-fade:] * down + x[:fade] * up, x[fade:]])
    return out


def prepare(x, seconds=MAX_SECONDS, repeat=False):
    """Cut leading silence, repeat a room tone, cap the length, set the peak, fade the end."""
    level = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1)
    peak = float(level.max()) if level.size else 0.0
    if not peak:
        raise ValueError("silent file")
    x = x[int(np.argmax(level > peak * 0.01)):]
    if repeat:
        x = loop(x, int(seconds * SR))
    cut = len(x) > int(seconds * SR)
    x = x[:int(seconds * SR)] * (PEAK / peak)
    k = max(1, min(len(x), int((0.6 if cut else 0.005) * SR)))
    ramp = np.linspace(1, 0, k)
    x[-k:] *= ramp if x.ndim == 1 else ramp[:, None]
    return x


def load(name):
    if name not in _sounds:
        entry = items()[name]
        try:
            _sounds[name] = prepare(decode(fetch(entry), entry["channels"]),
                                    entry.get("max_seconds", MAX_SECONDS), entry.get("category") == "atmosphere")
            NOTES[name] = "recorded"
        except Exception as error:
            _sounds[name] = None
            NOTES[name] = f"fallback: {str(error)[:120]}"
    return _sounds[name]


def leveled(name):
    """load() at its category loudness, for effect cues. Instruments in recorded_music keep load()."""
    if name not in _leveled:
        sound = load(name)
        if sound is None:
            return None
        _leveled[name] = level(sound, items()[name].get("category"))
    return _leveled[name]
