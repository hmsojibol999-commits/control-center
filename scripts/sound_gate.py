"""Sound gate: build all the audio and the full mix BEFORE the first frame; a problem stops the render.

run() takes the render_html module so that a script run as __main__ is not imported twice.
"""
import subprocess

import sound_assets

MAX_CUES = 300  # sfx_track plays no more than this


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
    """-> {fails, music, bed, music_note, effects}. Makes music, effect stems and a trial mix."""
    folder.mkdir(parents=True, exist_ok=True)
    fails = problems(cues, total, rh.effect)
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
    return {"fails": fails, "music": music, "bed": bed, "music_note": note, "effects": effects}


def line(fails):
    return "sound gate: PASS" if not fails else "sound gate: FAIL: " + "; ".join(fails[:8])
