"""Sound gate: build all the audio and the full mix BEFORE the first frame; a problem stops the render.

run() takes the render_html module so that a script run as __main__ is not imported twice.
"""
import subprocess

import numpy as np

import sound_assets
import sound_plan
import sound_stereo

MAX_CUES = 300  # sfx_track plays no more than this
RATE = sound_plan.SR


def audible(sound):
    """Seconds until the sound has faded 30 dB under its peak (a long tail is not crowding)."""
    level = np.abs(sound) if np.ndim(sound) == 1 else np.abs(sound).max(axis=1)
    loud = np.nonzero(level >= level.max() * 0.0316)[0]
    return float(loud[-1] + 1) / RATE if level.size and level.max() > 0 else 0.0


def spoken(clips):
    """[(start, end)] of every voice line; a line that cannot be measured is left out."""
    spans = []
    for path, start, tempo in clips or ():
        try:
            out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                 capture_output=True, text=True, check=True).stdout
            spans.append((start, start + float(out) / tempo))
        except (subprocess.CalledProcessError, OSError, ValueError):
            continue
    return spans


def quality(cues, effect, speech=()):
    """Each cue on its own, then together. -> (fails, warns). Only struck-sound timing can fail."""
    fails, warns, levels, spans = [], [], [], []
    for cue in cues[:MAX_CUES]:
        try:
            at, name, volume = float(cue["at"]), str(cue["name"]), float(cue.get("volume", 0.8))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue  # problems() names it
        sound = effect(name)
        if sound is None:
            continue
        shaped = sound_stereo.shape(sound, cue, RATE)
        if isinstance(cue.get("peak_at"), (int, float)):
            late = at + sound_plan.anchor_lag(name, shaped) - cue["peak_at"]
            text = f"{name} for {cue['peak_at']:.2f}s lands {late * 1000:+.0f} ms off"
            if sound_plan.anchor(name) == "onset" and abs(late) > 0.017:
                fails.append(text)
            elif abs(late) > 0.04:
                warns.append(text)
        if volume <= 0:
            continue
        lead = sound_plan.anchor_lag(name, shaped)
        room = sound_stereo.bus_of(cue) == "atmosphere" or name.startswith("rec_room")
        if not room:
            if lead > 1.5 and not ("riser" in name or "swell" in name):
                warns.append(f"{name} at {at:.2f}s is heard {lead:.1f}s before its moment: use a tighter sound")
            if audible(shaped) - lead > 2.5 and not cue.get("fade_out"):
                warns.append(f"{name} at {at:.2f}s rings {audible(shaped) - lead:.1f}s after its moment: add fade_out or pick a shorter one")
            hit = cue.get("duck") or "impact" in name or "boom" in name
            if hit and volume >= 0.4 and any(a < at + lead < b for a, b in speech):
                warns.append(f"{name} at {at + lead:.2f}s hits on top of speech: move it to a pause or lower it")
        level = sound_assets.loudness(shaped) + 20 * np.log10(volume)
        if sound_stereo.bus_of(cue) == "atmosphere" or name.startswith("rec_room"):
            if level > -30:
                warns.append(f"{name} at {at:.2f}s is loud for a background ({level:.0f} dB)")
            continue
        levels.append((level, name, at))
        spans.append((at, at + audible(shaped), bool(cue.get("duck"))))
    if levels:
        middle = float(np.median([row[0] for row in levels]))
        for level, name, at in levels:
            if not middle - 15 <= level <= middle + 8:
                warns.append(f"{name} at {at:.2f}s is {level - middle:+.0f} dB from the other effects")
    crowded = [start for start, _, _ in spans if sum(a <= start < b for a, b, _ in spans) > sound_plan.MAX_AT_ONCE]
    if crowded:
        warns.append(f"more than {sound_plan.MAX_AT_ONCE} sounds at once, {len(crowded)} times, first at {min(crowded):.2f}s")
    hits = sorted(start for start, _, lead in spans if lead)
    close = [b for a, b in zip(hits, hits[1:]) if b - a < 0.3]
    if close:
        warns.append(f"two lead hits together at {close[0]:.2f}s")
    return list(dict.fromkeys(fails)), list(dict.fromkeys(warns))


def sheet_check(sheet, cues, total, effect):
    """Scene sheet [{t, what, sfx: name or None, why}] against the cues. -> fails."""
    if not isinstance(sheet, list) or not sheet:
        return ["SHEET must be a non-empty list"]
    fails, free = [], []
    for cue in cues[:MAX_CUES]:
        try:
            name, at = str(cue["name"]), float(cue["at"])
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        sound = effect(name)
        if sound is None or name.startswith("rec_room") or sound_stereo.bus_of(cue) == "atmosphere":
            continue
        peak = cue.get("peak_at")
        if not isinstance(peak, (int, float)):
            peak = at + sound_plan.anchor_lag(name, sound_stereo.shape(sound, cue, RATE))
        free.append((peak, name))
    for i, row in enumerate(sheet):
        t = row.get("t") if isinstance(row, dict) else None
        if not isinstance(t, (int, float)) or not 0 <= t <= total or not str(row.get("what") or "").strip():
            fails.append(f"sheet row {i}: needs t inside the video and what is seen")
            continue
        if not row.get("sfx"):
            if not str(row.get("why") or "").strip():
                fails.append(f"sheet row {i} ({row['what']}): silent, so say why")
            continue
        near = [c for c in free if c[1] == row["sfx"] and abs(c[0] - t) <= 0.1]
        if near:
            free.remove(min(near, key=lambda c: abs(c[0] - t)))
        else:
            fails.append(f"sheet row {i} ({row['what']}): no {row['sfx']} cue at {t:.2f}s")
    fails += [f"{name} at {peak:.2f}s is in no sheet row" for peak, name in free]
    return fails


def problems(cues, total, effect):
    """Cues that would be silently dropped or replaced in the video."""
    found = []
    if len(cues) > MAX_CUES:
        found.append(f"{len(cues)} cues, only {MAX_CUES} would play")
    for i, cue in enumerate(cues[:MAX_CUES]):
        try:
            at, name = float(cue["at"]), str(cue["name"])
            float(cue.get("volume", 0.8))
        except (KeyError, TypeError, ValueError, AttributeError):
            found.append(f"cue {i}: needs at (or peak_at), name and a numeric volume")
            continue
        if not 0 <= at < total:
            found.append(f"{name} at {at:.2f}s is outside the {total:.2f}s video")
        elif effect(name) is None:
            found.append(f"unknown sound '{name}'")
        elif name in sound_assets.items() and sound_assets.NOTES.get(name) != "recorded":
            found.append(f"{name}: recording missing, a synth would play ({sound_assets.NOTES.get(name)})")
    return list(dict.fromkeys(found))


def run(rh, cues, total, clips, choice, spec, folder):
    """-> {fails, warns, music, bed, music_note, effects}. Makes music, effect stems and a trial mix."""
    folder.mkdir(parents=True, exist_ok=True)
    fails = problems(cues, total, rh.effect)
    timing, warns = quality(cues, rh.effect, spoken(clips))
    fails += timing
    if spec.get("sheet") is not None:
        fails += sheet_check(spec["sheet"], cues, total, rh.effect)
    elif cues:
        warns.insert(0, "no window.SHEET: sound choices were not checked")
    music, bed, note = rh.music_track(choice, total, folder)
    if note.startswith("WARNING"):
        fails.append(note)
    effects = folder / "sfx.wav" if not fails and rh.sfx_track(cues, total, folder / "sfx.wav") else None
    if not fails and (clips or music or effects):
        blank, trial = folder / "gate_blank.mp4", folder / "gate_mix.mp4"
        try:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=s=64x64:r=1:d={total}",
                            "-c:v", "mpeg4", str(blank)], check=True)
            rh.mux(blank, trial, total, clips, music, spec["music_volume"], effects,
                   bed=bed, **rh.sfx_mix_options(cues, clips))
        except (subprocess.CalledProcessError, OSError) as error:
            fails.append(f"the audio mix failed: {str(error)[:200]}")
        finally:
            blank.unlink(missing_ok=True)
            trial.unlink(missing_ok=True)
    return {"fails": fails, "warns": warns, "music": music, "bed": bed, "music_note": note, "effects": effects}


def line(fails, warns=()):
    text = "sound gate: PASS" if not fails else "sound gate: FAIL: " + "; ".join(fails[:40])
    if warns:
        text += " | warnings: " + "; ".join(warns[:20]) + (f"; +{len(warns) - 20} more" if len(warns) > 20 else "")
    return text
