"""Sound Design Plan and peak alignment (pure; the caller gives effect(name) -> samples or None).

A cue keeps the old form {at, name, volume}. A cue may say peak_at instead of at: the moment of the seen
event. A struck sound puts its onset there; a swell or motion sound (and every synth) its loudest part.
resolve() turns that into at = peak_at - anchor_lag, so old cues are not touched.

Plan: {identity, music, silence: [[from, to]],
       events: [{event: what is seen, sfx: name, peak_at or at, layer: lead|support|bed, volume, pan, fx}]}
sfx may be a sound_catalog name: the recording plays (see sound_assets); only a name the renderer
does not know is replaced by its fallback.
pan, pan_to (-1..1), fade_in, fade_out (seconds), pitch, reverb and bus go into the cues (see sound_stereo). fx is a note only.
"""
import numpy as np

import sound_stereo

SR = 44100
LAYERS = ("lead", "support", "bed")
MAX_AT_ONCE = 3


def lag(sound, rate=SR):
    """Seconds from the start of a sound to its loudest 20 ms."""
    if np.ndim(sound) == 2:
        sound = np.abs(sound).max(axis=1)
    win = max(1, int(0.02 * rate))
    env = np.convolve(np.abs(sound), np.ones(win) / win, mode="same")
    return float(np.argmax(env)) / rate


# recorded sounds that build up or move: their loudest part is the moment. All other recordings are struck.
PEAK_ANCHORED = {"rec_riser", "rec_whoosh_air", "rec_whoosh_mid", "rec_whoosh_long", "rec_swoosh_small", "rec_swipe",
                 "rec_impact_cinema", "rec_cymbal_swell", "rec_bass_drum_swell"}


def anchor(name):
    """'onset' or 'peak': which moment of the sound belongs on the event."""
    return "onset" if name.startswith(("rec_", "kenney_")) and name not in PEAK_ANCHORED else "peak"


def onset(sound, rate=SR):
    """Seconds to the first 5 ms frame within 20 dB of the sound's peak."""
    level = np.abs(sound) if np.ndim(sound) == 1 else np.abs(sound).max(axis=1)
    step = max(1, int(0.005 * rate))
    frames = np.maximum.reduceat(level, np.arange(0, len(level), step))
    return int(np.argmax(frames >= frames.max() * 0.1)) * step / rate


def anchor_lag(name, sound, rate=SR):
    return onset(sound, rate) if anchor(name) == "onset" else lag(sound, rate)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def resolve(cues, effect, rate=SR):
    """Give every peak_at cue its start time. Other cues are returned as they are."""
    out, lags = [], {}
    for cue in cues:
        if not isinstance(cue, dict) or not _num(cue.get("peak_at")):
            out.append(cue)
            continue
        name = str(cue.get("name"))
        if name not in lags:
            sound = effect(name)
            lags[name] = 0.0 if sound is None else anchor_lag(name, sound, rate)
        late = lags[name] / sound_stereo.speed(cue)
        out.append(dict(cue, at=round(max(0.0, cue["peak_at"] - late), 3)))
    return out


def compile_plan(plan, effect, catalog=(), rate=SR):
    """-> {ok, errors, warnings, cues}. cues are ready for render_html (at already set)."""
    errors, warnings, rows = [], [], []
    fallback = {a.get("name"): a.get("fallback") for a in catalog}
    events = plan.get("events") if isinstance(plan, dict) else None
    if not isinstance(events, list) or not events:
        return {"ok": False, "errors": ["plan needs a non-empty events list"], "warnings": [], "cues": []}
    silence = plan.get("silence") or []
    for i, e in enumerate(events):
        tag = f"event {i}"
        if not isinstance(e, dict) or not str(e.get("event") or "").strip():
            errors.append(f"{tag}: say which visible event it belongs to")
            continue
        name = e.get("sfx")
        sound = effect(name) if isinstance(name, str) and name else None
        if sound is None and fallback.get(name):  # a catalog the renderer does not know: its synth fallback
            name = fallback[name]
            sound = effect(name)
        peak = e.get("peak_at", e.get("at"))
        volume, pan, layer = e.get("volume", 0.3), e.get("pan", 0.0), e.get("layer", "support")
        if sound is None:
            errors.append(f"{tag}: unknown sound {e.get('sfx')!r}")
        elif not _num(peak) or peak < 0:
            errors.append(f"{tag}: peak_at or at must be 0 or more")
        elif not _num(volume) or not 0 <= volume <= 1 or not _num(pan) or not -1 <= pan <= 1 or layer not in LAYERS:
            errors.append(f"{tag}: volume 0..1, pan -1..1, layer {'/'.join(LAYERS)}")
        elif any(k in e and not (_num(e[k]) and low <= e[k] <= high)
                 for k, low, high in (("pan_to", -1, 1), ("fade_in", 0, 10), ("fade_out", 0, 10),
                                      ("pitch", 0.5, 2), ("reverb", 0, 1))):
            errors.append(f"{tag}: pan_to -1..1, fades 0..10 s, pitch 0.5..2, reverb 0..1")
        elif "bus" in e and sound_stereo.bus_of(e) != e["bus"]:
            errors.append(f"{tag}: bus {'/'.join(sound_stereo.BUSES)}")
        else:
            late = anchor_lag(name, sound, rate) / sound_stereo.speed(e) if "peak_at" in e else 0.0
            start = max(0.0, peak - late)
            if peak < late:
                warnings.append(f"{tag}: too close to 0 s, the peak lands {late - peak:.2f}s late")
            end = start + len(sound) / rate / sound_stereo.speed(e) + sound_stereo.tail(e)
            if any(start < b and end > a for a, b in silence):
                warnings.append(f"{tag}: plays during a planned silence")
            cue = {"at": round(start, 3), "name": name, "volume": volume,
                   **{k: e[k] for k in ("pan", "pan_to", "fade_in", "fade_out", "pitch", "reverb", "bus") if k in e}}
            if e.get("duck", layer == "lead"):  # the music makes room for lead hits, not for every click
                cue["duck"] = True
            rows.append((start, end, layer, tag, cue))
    rows.sort(key=lambda r: r[0])
    for start, _, layer, tag, _cue in rows:
        live = [r for r in rows if r[0] <= start < r[1]]
        if len(live) > MAX_AT_ONCE:
            warnings.append(f"{tag}: {len(live)} sounds at once (limit {MAX_AT_ONCE})")
        if layer == "lead" and sum(r[2] == "lead" for r in live) > 1:
            warnings.append(f"{tag}: two lead sounds at once")
    return {"ok": not errors, "errors": errors, "warnings": warnings, "cues": [r[4] for r in rows]}
