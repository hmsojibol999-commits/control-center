"""Music beds arranged from the recorded CC0 instrument notes in sound_catalog.json (numpy only).

make(style, seconds) gives (n, 2) floats: intro, build, and an ending that rings out inside the length.
A note that cannot be loaded raises: the caller then plays synth music and must say so.
Not ear-checked: the arrangements are a starting point, a person's ear is the test.
"""
import numpy as np

import sound_assets

SR = sound_assets.SR
TARGET_RMS = 10 ** (-29 / 20)  # per channel; two channels read near -26 LUFS
PEAK = 0.7
END = 2.6  # seconds kept for the last chord

# instrument: {recorded note: midi number MEASURED on the recording (12-25)}. File names are an octave or more off,
# and the kalimba is not in equal temperament: only its one clear note is used and retuned from there.
NOTES = {
    "vibes": {"c3": 60, "e3": 64, "b3": 71, "d4": 74, "a4": 81, "c5": 84},
    "marimba": {"c2": 48, "c4": 72, "b4": 83},
    "kalimba": {"b3": 71.19},
    "piano": {"g2": 55},
}
PAN = {"vibes": -0.3, "marimba": 0.3, "kalimba": 0.45, "piano": -0.1, "bass_drum": 0.0, "shaker": -0.4, "cymbal_soft": 0.3}

C, D, E, F, G, A = 0, 2, 4, 5, 7, 9
MAJ, MIN = (0, 4, 7), (0, 3, 7)
# layer: (instrument, lowest midi of the chord, [(beat, chord tone, strength)], gain, seconds held, joins after this share)
STYLES = {
    "minimal": {"bpm": 72, "chords": [(C, MAJ), (A, MIN), (F, MAJ), (G, MAJ)], "swell": False, "layers": [
        ("vibes", 60, [(0, 0, 1), (1.5, 2, .6), (2.5, 1, .5)], .55, 3.0, 0),
        ("marimba", 48, [(0, 0, 1)], .45, 2.0, .25),
        ("kalimba", 72, [(3, 2, .7), (3.5, 1, .5)], .3, 1.5, .5)]},
    "cinematic": {"bpm": 80, "chords": [(A, MIN), (F, MAJ), (C, MAJ), (G, MAJ)], "swell": True, "layers": [
        ("vibes", 60, [(0, 0, 1), (0, 1, .8), (0, 2, .8)], .4, 3.2, 0),
        ("marimba", 48, [(b / 2, 0, 1 if b % 2 == 0 else .6) for b in range(8)], .35, .7, .25),
        ("bass_drum", None, [(0, 0, 1)], .6, 2.5, .5),
        ("kalimba", 72, [(1, 2, .8), (2.5, 1, .6), (3, 3, .7)], .3, 1.5, .55)]},
    "tactile": {"bpm": 100, "chords": [(C, MAJ), (C, MAJ), (F, MAJ), (G, MAJ)], "swell": False, "layers": [
        ("kalimba", 67, [(0, 0, 1), (.75, 2, .6), (1.5, 1, .8), (2.5, 3, .6), (3.25, 2, .5)], .5, 1.2, 0),
        ("marimba", 60, [(0, 0, 1), (2, 2, .7)], .4, .8, .2),
        ("shaker", None, [(b + .5, 0, .8) for b in range(4)], .2, .3, .45)]},
    "ambient": {"bpm": 56, "chords": [(C, MAJ), (E, MIN), (F, MAJ), (D, MIN)], "swell": False, "layers": [
        ("vibes", 55, [(0, 0, 1), (1, 2, .7), (2, 4, .6)], .5, 5.5, 0),
        ("piano", 48, [(0, 0, .8)], .3, 5.0, .2),
        ("cymbal_soft", None, [(2, 0, .6)], .12, 4.0, .6)]},
    "energetic": {"bpm": 116, "chords": [(A, MIN), (C, MAJ), (F, MAJ), (G, MAJ)], "swell": True, "layers": [
        ("marimba", 60, [(b / 2, (0, 2, 1, 2)[b % 4], 1 if b % 2 == 0 else .7) for b in range(8)], .45, .45, 0),
        ("shaker", None, [(b / 2 + .25, 0, .7) for b in range(8)], .2, .2, .15),
        ("bass_drum", None, [(0, 0, 1), (2, 0, .8)], .55, .9, .25),
        ("kalimba", 72, [(0, 2, .9), (1.5, 3, .7), (2, 4, .9), (3.5, 2, .6)], .4, .9, .5)]},
    "luxury": {"bpm": 66, "chords": [(F, MAJ), (E, MIN), (D, MIN), (G, MAJ)], "swell": True, "layers": [
        ("piano", 48, [(0, 0, 1), (2, 2, .6)], .45, 3.0, 0),
        ("vibes", 60, [(.0, 0, .8), (.12, 1, .7), (.24, 2, .7), (2.5, 4, .5)], .42, 3.5, 0),
        ("marimba", 60, [(3, 2, .5), (3.5, 1, .4)], .25, 1.0, .5)]},
}


class MissingSample(Exception):
    pass


def sample(name):
    sound = sound_assets.load("rec_" + name)
    if sound is None:
        raise MissingSample(f"rec_{name}: {sound_assets.NOTES.get('rec_' + name, 'not loaded')}")
    return sound if np.ndim(sound) == 2 else np.stack([sound, sound], axis=1)


def note(instrument, midi, cache):
    """A recorded note at any pitch: the nearest recording, resampled."""
    if instrument not in NOTES:
        return sample(instrument)
    key = (instrument, midi)
    if key not in cache:
        name, base = min(NOTES[instrument].items(), key=lambda item: abs(item[1] - midi))
        sound = sample(f"{instrument}_{name}")
        rate = 2 ** ((midi - base) / 12)
        at = np.arange(0, len(sound) - 1, rate)
        index = np.arange(len(sound))
        cache[key] = np.stack([np.interp(at, index, sound[:, c]) for c in (0, 1)], axis=1)
    return cache[key]


def tone(chord, low, k):
    """Midi number of chord tone k (0 root, 1 third, 2 fifth, 3 root above ...) from `low` up."""
    root, shape = chord
    return low + (root - low) % 12 + shape[k % 3] + 12 * (k // 3)


def add(mix, sound, at, gain, held, pan):
    i = int(at * SR)
    if i >= len(mix):
        return
    n = min(len(sound), int(held * SR), len(mix) - i)
    part = sound[:n] * gain
    k = min(n, int(min(0.3, held / 3) * SR))
    part[n - k:] *= np.linspace(1, 0, k)[:, None]
    part[:, 0] *= min(1.0, 1.0 - pan)
    part[:, 1] *= min(1.0, 1.0 + pan)
    mix[i:i + n] += part


def make(style, seconds):
    plan = STYLES[style]
    mix, cache = np.zeros((int(seconds * SR), 2)), {}
    beat = 60.0 / plan["bpm"]
    last = max(0.0, seconds - END)
    bar = 0
    while bar * 4 * beat < last:
        chord = plan["chords"][bar % len(plan["chords"])]
        for instrument, low, pattern, gain, held, joins in plan["layers"]:
            if bar * 4 * beat < joins * last:
                continue
            for when, k, strength in pattern:
                at = (bar * 4 + when) * beat
                if at >= last - 0.15:
                    continue
                sound = note(instrument, None if low is None else tone(chord, low, k), cache)
                add(mix, sound, at, gain * strength, held, PAN[instrument])
        bar += 1
    # ending: the home chord once, ringing inside the length
    home = plan["chords"][0]
    for instrument, low, _, gain, _, _ in plan["layers"]:
        if low is not None:
            for k in (0, 2):
                add(mix, note(instrument, tone(home, low, k), cache), last, gain, END, PAN[instrument])
    if plan["swell"] and seconds > 8:  # one swell, its loudest point on the build
        build = 0.6 * last
        add(mix, sample("cymbal_swell"), max(0.0, build - 1.25), 0.25, 3.0, 0.2)
    k = min(len(mix), int(0.4 * SR))
    mix[len(mix) - k:] *= np.linspace(1, 0, k)[:, None]
    loud = np.abs(mix).max(axis=1) > 1e-4
    if not loud.any():
        return mix
    mix *= TARGET_RMS / float(np.sqrt(np.mean(np.square(mix[loud]))))
    peak = float(np.abs(mix).max())
    return mix * (PEAK / peak) if peak > PEAK else mix
