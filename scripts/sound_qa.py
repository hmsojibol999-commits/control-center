"""Sound QA (task S5): measure a mix, and how far each effect's loudest part lands from its plan.

Usage: python3 scripts/sound_qa.py MIX [--cues cues.json --stem out/sfx.wav] [--json]
MIX gets loudness, peak, RMS, spectrum, clipping, stereo, silence and tail checks. With --cues each effect is
looked for in the effect stems (sfx.wav and sfx_<bus>.wav), not in the final mix where voice and music mask it,
so the sync numbers check the mixer's placement only. A person's ear is still the final test.
"""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

import analyze_media as am
import sound_plan
import sound_stereo

SR = am.SR
SEARCH = 0.15      # s on each side of the planned peak
QUIET_DB = -60     # nothing louder than this in the window: the cue is missing
OFF_MS = 40        # a peak further than this from its plan is reported
BED_SECONDS = 6.5  # longer sounds (and the atmosphere bus) are beds: they have no hit to time


def db(value):
    return round(float(20 * np.log10(max(float(value), 1e-6))), 1)


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if x.size else 0.0


def decode(path):
    """(n, channels) floats at SR, at most two channels."""
    audio = am.ffprobe(path)["audio"]
    if not audio:
        raise ValueError(f"no audio in {path}")
    channels = min(2, audio["channels"])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-f", "s16le", "-ac", str(channels),
                          "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).reshape(-1, channels) / 32768.0


def measure(x, rate=SR):
    """Level, spectrum shares, tail and (for two channels) stereo numbers of (n, channels) audio."""
    mono = x.mean(axis=1)
    power = np.abs(np.fft.rfft(mono)) ** 2
    freq = np.fft.rfftfreq(len(mono), 1 / rate)
    total = float(power.sum()) or 1.0
    bands = {name: round(float(power[(freq >= low) & (freq < high)].sum()) / total, 3)
             for name, low, high in (("low", 0, 250), ("mid", 250, 4000), ("high", 4000, rate))}
    out = {"rms_dbfs": db(rms(x)), "peak_dbfs": db(np.abs(x).max()), "tail_dbfs": db(rms(x[-int(0.1 * rate):])),
           "bands": bands, "stereo": None}
    if x.shape[1] == 2:
        left, right = x[:, 0], x[:, 1]
        size = float(np.sqrt(np.dot(left, left) * np.dot(right, right)))
        mid, side = (left + right) / 2, (left - right) / 2
        out["stereo"] = {"correlation": round(float(np.dot(left, right)) / size, 2) if size else None,
                         "side_to_mid_db": db(rms(side) / max(rms(mid), 1e-6)),
                         "mono_loss_db": round(db(rms(x)) - db(rms(mid)), 1)}
    return out


def active_db(x, rate=SR):
    """RMS of the parts that sound (50 ms blocks above QUIET_DB) of (n, channels) audio, or None."""
    size = int(0.05 * rate)
    n = len(x) // size
    if not n:
        return None
    power = np.mean(np.square(x[:n * size].reshape(n, size, -1)), axis=(1, 2))
    loud = power[power > 10 ** (QUIET_DB / 10)]
    return round(float(10 * np.log10(loud.mean())), 1) if loud.size else None


def levels(stems, music=None, music_gain_db=0.0, rate=SR):
    """Level per effect stem and of the music, and how far the effects sit above the music."""
    out = {bus or "sfx": active_db(x, rate) for bus, x in stems.items()}
    if stems:
        total = np.zeros((max(len(x) for x in stems.values()), max(x.shape[1] for x in stems.values())))
        for bus, x in stems.items():
            if bus != "atmosphere":  # a long quiet bed would hide how loud the effects are
                total[:len(x)] += x
        effects = active_db(total, rate)
        bed = None if music is None else active_db(music, rate)
        if bed is not None:
            out["music"] = round(bed + music_gain_db, 1)
            if effects is not None:
                out["effects_over_music"] = round(effects - out["music"], 1)
    return out


def sync(cues, stems, effect, rate=SR):
    """One row per cue. stems: {bus name or "": (n, channels) audio}."""
    lags, longs, planned = {}, set(), []
    for cue in cues[:300]:
        name = str(cue.get("name"))
        if name not in lags:
            sound = effect(name)
            lags[name] = None if sound is None else sound_plan.anchor_lag(name, sound)
            if sound is not None and len(sound) > BED_SECONDS * sound_plan.SR:
                longs.add(name)
        if sound_stereo.bus_of(cue) == "atmosphere" or name in longs:
            planned.append((name, "atmosphere", None))
            continue
        want = cue.get("peak_at")
        if not isinstance(want, (int, float)) and lags[name] is not None:
            want = float(cue["at"]) + lags[name] / sound_stereo.speed(cue)
        planned.append((name, sound_stereo.bus_of(cue), None if lags[name] is None else float(want)))
    rows = []
    for i, (name, bus, want) in enumerate(planned):
        row = {"name": name, "bus": bus, "planned_s": None, "measured_s": None, "error_ms": None,
               "status": "unknown sound"}
        rows.append(row)
        if want is None and lags[name] is not None:
            row["status"] = "bed, not timed"
        if want is None:
            continue
        row.update(planned_s=round(want, 3), status="missing")
        stem = stems.get(bus)
        if stem is None:
            continue
        start = max(0, int((want - SEARCH) * rate))
        part = np.abs(stem[start:int((want + SEARCH) * rate)]).max(axis=1)
        if not part.size or db(part.max()) <= QUIET_DB:
            continue
        got = start / rate + sound_plan.anchor_lag(name, part, rate)
        error = round((got - want) * 1000)
        near = any(j != i and b == bus and w is not None and abs(w - want) < SEARCH
                   for j, (_, b, w) in enumerate(planned))
        status = "unsure: another effect is close" if near else "ok" if abs(error) <= OFF_MS else "off"
        row.update(measured_s=round(got, 3), error_ms=error, status=status)
    return rows


def findings(numbers, loud, clipped, rows):
    """Short warnings; an empty list means no check failed."""
    found = []
    if loud and not -19 <= loud["lufs"] <= -14:
        found.append(f"loudness {loud['lufs']} LUFS is outside -19..-14")
    if loud and loud["true_peak_dbtp"] is not None and loud["true_peak_dbtp"] > -1:
        found.append(f"true peak {loud['true_peak_dbtp']} dBTP is above -1")
    if clipped:
        found.append(f"{clipped} clipped samples")
    stereo = numbers["stereo"]
    if stereo and (stereo["mono_loss_db"] > 3 or (stereo["correlation"] or 0) < 0):
        found.append(f"mono risk: {stereo['mono_loss_db']} dB lost, correlation {stereo['correlation']}")
    if numbers["tail_dbfs"] > -40:
        found.append(f"ends while still loud ({numbers['tail_dbfs']} dBFS in the last 0.1 s)")
    found += [f"{r['name']} at {r['planned_s']}s: {r['status']}" + (f" ({r['error_ms']} ms)" if r["status"] == "off" else "")
              for r in rows if r["status"] in ("off", "missing", "unknown sound")]
    return found


def report(path, cues=(), stem=None, effect=None, music=None, music_gain_db=0.0):
    x = decode(path)
    numbers, loud = measure(x), am.loudness(path)
    clipped = sum(am.clipping(np.round(x[:, c] * 32768).astype(np.int32))["clipped_samples"]
                  for c in range(x.shape[1]))
    rows, stem_levels = [], {}
    if cues and stem:
        files = {"": Path(stem), **{bus: sound_stereo.bus_path(stem, bus) for bus in sound_stereo.BUSES}}
        stems = {bus: decode(f) for bus, f in files.items() if f.exists()}
        rows = sync(list(cues), stems, effect)
        stem_levels = levels(stems, None if music is None else decode(music), music_gain_db)
    return {"loudness": loud, "clipped_samples": clipped, **numbers, "levels": stem_levels,
            "silences": am.silences(path, len(x) / SR), "sync": rows,
            "findings": findings(numbers, loud, clipped, rows)}


def summary(mix, cues, stem, effect, music=None, music_gain_db=0.0):
    """One short line for the render report: the per-effect sync and mix checks. Never raises."""
    if not cues or not stem:
        return ""
    try:
        result = report(mix, cues, stem, effect, music, music_gain_db)
        rows = [r for r in result["sync"] if not r["status"].startswith("bed")]
        ok = sum(r["status"] == "ok" for r in rows)
        unsure = sum(r["status"].startswith("unsure") for r in rows)
        errors = [abs(r["error_ms"]) for r in rows if r["status"] in ("ok", "off")]
        line = f"sound sync (effect stems): {ok}/{len(rows)} ok, {unsure} unsure"
        if errors:
            line += f", worst {max(errors)} ms"
        shown = [f"{name.replace('_', ' ')} {value} dB" for name, value in result["levels"].items() if value is not None]
        if result["stereo"]:
            shown.append(f"stereo correlation {result['stereo']['correlation']}")
        if shown:
            line += ". Stems before the final loudness pass: " + ", ".join(shown)
        found = result["findings"]
        if found:
            line += ". Check: " + "; ".join(found[:5]) + (f"; +{len(found) - 5} more" if len(found) > 5 else "")
        return line
    except Exception as error:
        return f"sound sync: could not check ({str(error)[:80]})"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mix")
    parser.add_argument("--cues")
    parser.add_argument("--stem")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    cue_list, find = [], None
    if args.cues:
        import render_html
        cue_list, find = json.loads(Path(args.cues).read_text()), render_html.effect
    result = report(args.mix, cue_list, args.stem, find)
    if args.json:
        print(json.dumps(result, indent=1))
    else:
        for key in ("loudness", "rms_dbfs", "peak_dbfs", "bands", "stereo", "clipped_samples", "silences"):
            print(f"{key}: {result[key]}")
        for row in result["sync"]:
            print(f"sync {row['name']:<12} {row['bus'] or '-':<10} plan {row['planned_s']}  got {row['measured_s']}  "
                  f"{row['error_ms']} ms  {row['status']}")
        print("findings: " + ("; ".join(result["findings"]) or "none"))
