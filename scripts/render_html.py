"""Render a render_html request (env HTML_PAYLOAD) to out/video.mp4."""
import asyncio
import base64
import concurrent.futures
import hashlib
import json
import mimetypes
import multiprocessing
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.request
import wave
import zlib

import numpy as np
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import page_ready  # noqa: E402

ORIGIN = "http://render.local/"
OUT = pathlib.Path("out")
SR = 44100
MAX_SECONDS = 600
MAX_DOWNLOAD = 25 * 1024 * 1024
AUDIO_FORMATS = {".mp3": "mp3", ".wav": "wav", ".ogg": "ogg", ".m4a": "mov"}

# Mix targets. The voice sits at a clear speaking level, music about 10 LU under it.
# music_volume 0.35 (the old default) means "music at MUSIC_LUFS"; other values scale from there.
VOICE_LUFS = -16
MUSIC_LUFS = -26
V2_MAKEUP_DB = 2.0  # MIX_V2 has no final loudnorm: raise the lines so the whole mix lands near VOICE_LUFS
MUSIC_BASE_VOLUME = 0.35


def load_spec():
    payload = os.environ["HTML_PAYLOAD"]
    if payload.startswith("repo:") and os.environ.get("GITHUB_REF_NAME") not in ("main", "master"):
        # Test hook for branch runs only: render a spec file stored under examples/ in the repo.
        rel = payload[5:].strip()
        if not rel.startswith("examples/") or ".." in rel:
            sys.exit("repo: payload must be a path under examples/")
        spec = json.loads(open(rel, encoding="utf-8").read())
        if spec.get("html_file"):
            html_rel = spec.pop("html_file")
            if not html_rel.startswith("examples/") or ".." in html_rel:
                sys.exit("html_file must be a path under examples/")
            spec["html"] = open(html_rel, encoding="utf-8").read()
        for key, value in {"fps": 60, "music": "default", "music_volume": 0.35, "sfx": [], "assets": [],
                           "preview_times": [], "preview": False, "rate": 0, "voice": "en-US-AriaNeural"}.items():
            spec.setdefault(key, value)
        return spec
    raw = base64.b64decode(payload, validate=True)
    inflater = zlib.decompressobj(31)  # gzip
    data = inflater.decompress(raw, 4_000_000)
    if inflater.unconsumed_tail or not inflater.eof:
        sys.exit("Payload is too large or damaged")
    return json.loads(data)


class HttpsOnlyRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse a redirect that leaves https before the request is sent."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://"):
            sys.exit("Download redirected away from https")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(url, path):
    if not url.startswith("https://"):
        sys.exit("Only https downloads are allowed")
    request = urllib.request.Request(url, headers={"User-Agent": "docuvideo"})
    with urllib.request.build_opener(HttpsOnlyRedirect).open(request, timeout=60) as response:
        if not response.geturl().startswith("https://"):
            sys.exit("Download redirected away from https")
        data = response.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        sys.exit(f"File is larger than {MAX_DOWNLOAD} bytes: {path.name}")
    path.write_bytes(data)


CUT_NOTES = []


def cut_out(path):
    """Make a plain light background transparent (flood fill from the edges) and save as PNG."""
    from PIL import Image, ImageDraw, ImageFilter
    img = Image.open(path).convert("RGB")
    w, h = img.size
    marker = (255, 0, 255)
    work = img.copy()
    for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)]:
        if sum(work.getpixel(seed)) > 600:  # start only from light pixels
            ImageDraw.floodfill(work, seed, marker, thresh=40)
    arr = np.asarray(work)
    bg = (arr[..., 0] == 255) & (arr[..., 1] == 0) & (arr[..., 2] == 255)
    share = float(bg.mean())
    alpha = Image.fromarray(np.where(bg, 0, 255).astype("uint8"), "L")
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
    out = img.convert("RGBA")
    out.putalpha(alpha)
    out.save(path, "PNG")
    if share < 0.02:
        CUT_NOTES.append(f"cutout {path.name}: background not removed (is it plain white?)")
    elif share > 0.97:
        CUT_NOTES.append(f"cutout {path.name}: almost everything removed (subject too light?)")


def probe(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]))


async def tts(text, voice, rate, path, pitch=0, volume=0):
    """Save speech to path and return word timings in seconds."""
    import edge_tts
    for attempt in range(3):
        try:
            speaker = edge_tts.Communicate(text, voice, rate=f"{rate:+d}%", volume=f"{volume:+d}%",
                                           pitch=f"{pitch:+d}Hz", boundary="WordBoundary")
            words = []
            with open(path, "wb") as out:
                async for chunk in speaker.stream():
                    if chunk["type"] == "audio":
                        out.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        start = chunk["offset"] / 1e7
                        words.append({"text": chunk["text"], "start": start, "end": start + chunk["duration"] / 1e7})
            return words
        except Exception:
            if attempt == 2:
                raise
            await asyncio.sleep(3)


def chatterbox_voice(lines, voice, rate):
    """Speak all English lines with Chatterbox. Returns {index: (path, words)}; {} means use edge-tts."""
    picked = [i for i, line in enumerate(lines) if (line.get("voice") or voice).startswith("en-")]
    if not picked:
        return {}
    began = time.time()
    try:
        import voice_chatterbox as cb
        jobs = []
        for i in picked:
            line = lines[i]
            role = cb.line_role(line, i, len(lines))
            line_rate = line.get("rate")
            jobs.append((line["text"], role, int(rate if line_rate is None else line_rate), OUT / f"voice{i:03d}.wav"))
        words, notes = cb.synthesize(jobs, log=lambda m: print(m, flush=True))
    except Exception as error:  # one voice for the whole video, so fall back for every line
        CUT_NOTES.append(f"voice engine: edge-tts (Chatterbox FAILED: {str(error)[:300]})")
        print(CUT_NOTES[-1], flush=True)
        return {}
    CUT_NOTES.append(f"voice engine: chatterbox, {time.time() - began:.0f}s to generate")
    CUT_NOTES.extend(notes[:8])
    return {i: (job[3], w) for i, job, w in zip(picked, jobs, words)}


LINE_GAINS = []  # style level in dB per voice clip, filled by make_voice and used by MIX_V2


def make_voice(lines, voice, rate, engine="chatterbox", prepared=None):
    """Return clips [(path, start, tempo)], timings for the page and the time the last line ends.

    A line without "start" begins "pause" seconds after the previous one. Lines never overlap.
    """
    clips, timings, end = [], [], 0.0
    LINE_GAINS.clear()
    if prepared is not None:  # sharded run: every line was already spoken, {i: (path, words, kind)}
        ready = {i: (pathlib.Path(p), w) for i, (p, w, kind) in prepared.items() if kind == "cb"}
    else:
        ready = chatterbox_voice(lines, voice, rate) if engine == "chatterbox" else {}
    for i, line in enumerate(lines):
        if i in ready:
            path, words = ready[i]
        elif prepared is not None:
            path, words = pathlib.Path(prepared[i][0]), prepared[i][1]
        else:
            path = OUT / f"voice{i:03d}.mp3"
            line_rate = line.get("rate")
            from voice_edge import edge_settings
            e_voice, e_rate, e_pitch, e_volume = edge_settings(
                line, voice, int(rate if line_rate is None else line_rate))
            words = asyncio.run(tts(line["text"], e_voice, e_rate, path, e_pitch, e_volume))
        length = probe(path)
        default_pause = 0.55 if i in ready else 0.35
        style = line.get("style")
        if style:  # an emotion sets its own pause before the line
            try:
                import voice_chatterbox as cb
                if i in ready or cb.split_role(style)[0].partition(":")[0] in cb.EMOTIONS:
                    default_pause = cb.settings(style)[4]
            except Exception:
                pass
        pause = line.get("pause", default_pause)
        start = line.get("start")
        start = end + pause if start is None else max(start, end)
        tempo = 1.0
        following = lines[i + 1].get("start") if i + 1 < len(lines) else None
        if following is not None and following - start - 0.1 > 0:
            tempo = min(1.35, max(1.0, length / (following - start - 0.1)))  # speed up a little to fit
        # Chatterbox wavs are already trimmed: use the real length so pauses are not cut short.
        spoken = (length if i in ready else (words[-1]["end"] if words else length)) / tempo
        end = start + spoken
        timings.append({
            "start": round(start, 3), "end": round(end, 3), "text": line["text"],
            "words": [{"text": w["text"], "start": round(start + w["start"] / tempo, 3),
                       "end": round(start + w["end"] / tempo, 3)} for w in words],
        })
        clips.append((path, start, tempo))
        from voice_chatterbox import style_gain_db
        LINE_GAINS.append(style_gain_db(style))
    return clips, timings, end


def write_wav(path, samples):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1 if samples.ndim == 1 else samples.shape[1])
        out.setsampwidth(2)
        out.setframerate(SR)
        out.writeframes((np.clip(samples, -1, 1) * 32767).astype(np.int16).tobytes())


def effect(name):
    """Synthesize one sound effect. All are soft: slow attacks, no bright hiss, low peak level."""
    import sound_assets
    if name in sound_assets.items():  # a recorded sound from the catalog
        sound = sound_assets.leveled(name)
        if sound is not None:
            return sound
        entry = sound_assets.items()[name]
        print(f"WARNING sfx '{name}': synth '{entry['fallback']}' plays instead, {sound_assets.NOTES[name]}", flush=True)
        return effect(entry["fallback"])
    sound = synth(name)
    return None if sound is None else sound_assets.level(sound, sound_assets.synth_category(name))


def synth(name):
    """The code-made sound as written, before its category loudness."""

    def sine(freq, length, decay):
        t = np.arange(int(length * SR)) / SR
        return np.sin(2 * np.pi * freq * t) * np.exp(-decay * t) * np.minimum(1, t / 0.008)

    def noise(length, low, high, peak=0.5):
        n = int(length * SR)
        raw = np.random.default_rng(7).standard_normal(n + 400)
        out = np.zeros(n)
        value = 0.0
        smooth = np.linspace(low, high, n)
        for i in range(n):  # one-pole low-pass with a moving cutoff
            value += smooth[i] * (raw[i] - value)
            out[i] = value
        x = np.arange(n) / n  # envelope: rise to `peak` (fraction of length), then fall; peak=0.5 equals the old sin^2
        rise = np.sin(0.5 * np.pi * np.minimum(x, peak) / peak) ** 2
        fall = np.cos(0.5 * np.pi * np.clip((x - peak) / (1 - peak), 0, 1)) ** 2
        return out * np.where(x < peak, rise, fall)

    def sweep(f0, f1, length, decay):
        t = np.arange(int(length * SR)) / SR
        phase = 2 * np.pi * np.cumsum(np.linspace(f0, f1, len(t))) / SR
        return np.sin(phase) * np.exp(-decay * t) * np.minimum(1, t / 0.01)

    def join(parts, gap):
        out = np.zeros(int(gap * SR) * (len(parts) - 1) + max(len(x) for x in parts))
        for i, part in enumerate(parts):
            at = int(gap * SR) * i
            out[at:at + len(part)] += part
        return out

    def soften(x, release=0.05):
        r = max(1, min(len(x), int(release * SR)))
        x = x.copy()
        x[-r:] *= np.linspace(1, 0, r)
        return x

    if name == "whoosh":  # low, airy swell
        return noise(0.55, 0.02, 0.16, 0.2) * 2.0  # loudest at ~0.11 s, in step with the motion start
    if name == "swish":  # short, dark brush
        return noise(0.3, 0.16, 0.035, 0.2) * 2.0
    if name == "pop":  # soft bubble
        return soften(sweep(380, 620, 0.14, 22)) * 0.5
    if name == "click":
        return soften(sine(1500, 0.03, 120)) * 0.35
    if name == "tick":
        return soften(sine(1000, 0.06, 70)) * 0.35
    if name == "ding":  # warm bell
        return soften(sine(1046, 1.2, 3.5) + 0.3 * sine(2093, 1.2, 6), 0.2) * 0.32
    if name == "correct":
        return join([soften(sine(f, 0.55, 6)) * 0.3 for f in (523, 659, 784)], 0.1)
    if name == "wrong":
        return join([soften(sine(f, 0.3, 8)) * 0.35 for f in (220, 165)], 0.16)
    if name == "riser":
        return soften(sweep(220, 900, 1.0, 0.3) * np.linspace(0, 0.2, SR), 0.1)
    if name == "slide":  # element glides in: short brush plus a rising glide
        return join([noise(0.24, 0.05, 0.14, 0.2) * 1.2, soften(sweep(180, 420, 0.22, 10)) * 0.3], 0)
    if name == "strike":  # strike-through: dull thud and a quick scratch
        return join([soften(sine(140, 0.14, 32)) * 0.5, noise(0.1, 0.22, 0.05) * 1.4], 0)
    if name == "highlight":  # marker swipe
        return join([soften(sweep(600, 1100, 0.2, 9)) * 0.28, noise(0.2, 0.04, 0.1, 0.3) * 0.8], 0)
    if name == "reveal":  # soft high shimmer, brighter than "correct"
        return join([soften(sine(f, 0.5, 7)) * 0.22 for f in (659, 880, 1175)], 0.07)
    try:  # extra sounds: only names that are not built in above (see scripts/sfx_library.py)
        import sfx_library
        return sfx_library.make(name)
    except Exception as error:  # a broken extra sound must never stop a render
        print(f"sfx_library: {name}: {str(error)[:120]}", flush=True)
        return None


def sfx_track(cues, seconds, path):
    import sound_assets
    import sound_stereo
    catalog = sound_assets.items()
    stereo = sound_stereo.wants_stereo(cues[:300]) or any(  # pan or a stereo recording: two channels
        isinstance(c, dict) and catalog.get(str(c.get("name")), {}).get("channels") == 2 for c in cues[:300])
    silence = np.zeros((int(seconds * SR) + 1, 2) if stereo else int(seconds * SR) + 1)
    stems = {"": silence}  # "" is the plain effects stem; a cue with a bus gets its own
    for bus in sound_stereo.BUSES:  # a stem left by an earlier render must not be mixed in
        sound_stereo.bus_path(path, bus).unlink(missing_ok=True)
    cache, used = {}, 0
    for cue in cues[:300]:
        try:
            at, name, volume = float(cue["at"]), str(cue["name"]), float(cue.get("volume", 0.8))
        except (KeyError, TypeError, ValueError):
            continue
        if not 0 <= at < seconds:
            continue
        first = name not in cache
        if first:
            cache[name] = effect(name)
        sound = cache[name]
        if sound is None:
            if first:
                note = f"sfx '{name}' is not a known sound: skipped (list_toolbox shows every name)"
                print("WARNING " + note, flush=True)
                try:
                    with open(OUT / "report.txt", "a", encoding="utf-8") as handle:
                        handle.write("\n" + note)
                except OSError:
                    pass
            continue
        i = int(at * SR)
        seg = sound_stereo.shape(sound, cue, SR)
        if stereo:
            seg = sound_stereo.place(seg, cue)
        bus = sound_stereo.bus_of(cue)
        if cue.get("bus") and not bus:
            print(f"WARNING sfx bus '{cue['bus']}' is not known: used the plain effects stem", flush=True)
        if bus not in stems:
            stems[bus] = np.zeros_like(silence)
        mix = stems[bus]
        if len(seg) > len(mix) - i:  # cut by the end of the video: fade out, do not chop
            seg = np.array(seg[: len(mix) - i], float)
            k = min(len(seg), int(0.5 * SR))
            ramp = np.linspace(1, 0, k)
            seg[len(seg) - k:] *= ramp if seg.ndim == 1 else ramp[:, None]
        mix[i:i + len(seg)] += seg * min(1.0, max(0.0, volume))
        used += 1
    if used:
        if PRESET:  # sfx gain and reverb tail from the preset
            import sound_presets
            n = len(silence)
            for bus, mix in stems.items():
                sides = [mix[:, c] for c in (0, 1)] if stereo else [mix]
                sides = [sound_presets.reverb(x * PRESET["sfx_gain"], PRESET["reverb_mix"], PRESET["reverb_decay"])[:n]
                         for x in sides]
                stems[bus] = np.stack(sides, axis=1) if stereo else sides[0]
        # one gain for all stems, so their balance stays; stacked effects must not hard-clip
        peak = max(float(np.max(np.abs(x))) for x in [sum(stems.values()), *stems.values()])
        gain = 0.9 / peak if peak > 0.9 else 1.0
        for bus, mix in stems.items():
            write_wav(sound_stereo.bus_path(path, bus) if bus else path, mix * gain)
    return used


def mood_music(mood, seconds, path):
    """Music for a mood (happy sad tense epic calm funny romantic), made by code: see scripts/mood_music.py."""
    import mood_music as mm
    write_wav(path, mm.make(mood, seconds))


def default_music(seconds, path):
    """A calm, warm background loop: slow pad, soft bass and a few gentle plucks."""
    mix = np.zeros(int(seconds * SR) + SR)

    def tone(freq, at, length, volume):
        t = np.arange(int(length * SR)) / SR
        env = np.minimum(1, t / 0.04) * np.exp(-3 * t / length) * np.minimum(1, (length - t) / 0.05)
        i = int(at * SR)
        seg = (np.sin(2 * np.pi * freq * t) * env * volume)[: max(0, len(mix) - i)]
        mix[i : i + len(seg)] += seg

    def pad(freq, at, length, volume):
        t = np.arange(int(length * SR)) / SR
        env = np.minimum(1, t / 1.2) * np.minimum(1, (length - t) / 1.2)
        i = int(at * SR)
        seg = (np.sin(2 * np.pi * freq * t) * env * volume)[: max(0, len(mix) - i)]
        mix[i : i + len(seg)] += seg

    chords = [[220, 261.6, 329.6], [174.6, 220, 261.6], [261.6, 329.6, 392], [196, 246.9, 293.7]]
    for bar in range(int(seconds // 5) + 1):
        chord = chords[bar % 4]
        for freq in chord:
            for detune in (0.997, 1.003):
                pad(freq * detune, bar * 5, 5.6, 0.05)
        tone(chord[0] / 2, bar * 5, 5, 0.12)
        for n in range(5):
            tone(chord[(n * 2) % 3] * 2, bar * 5 + 0.5 + n, 0.9, 0.05)
    write_wav(path, mix[: int(seconds * SR)])


RECORDED_MUSIC = ("rec_minimal", "rec_cinematic", "rec_tactile", "rec_ambient", "rec_energetic", "rec_luxury")


def music_choice(asked, page_music):
    """A page may pick a recorded bed with window.MUSIC, but only when the request left music at its default."""
    return page_music if asked == "default" and page_music in RECORDED_MUSIC else asked


def music_track(choice, total, folder=None):
    """-> ((path, format) or None, bed, note). bed: a stereo mix of recordings, kept free of the synth filters."""
    if choice == "none":
        return None, False, ""
    folder, note = folder or OUT, ""
    path = folder / "music.wav"
    if choice in RECORDED_MUSIC:
        try:
            import recorded_music
            write_wav(path, recorded_music.make(choice[4:], total))
            return (path, "wav"), True, ""
        except Exception as error:
            note = f"WARNING music {choice}: synth 'calm' plays instead, {str(error)[:120]}"
            print(note, flush=True)
            choice = "calm"
    if choice == "default":
        default_music(total, path)
    elif choice in ("happy", "sad", "tense", "epic", "calm", "funny", "romantic"):
        mood_music(choice, total, path)
    else:
        suffix = pathlib.Path(choice.split("?")[0]).suffix.lower()
        if suffix not in AUDIO_FORMATS:
            sys.exit("Music URL must end in .mp3, .wav, .ogg or .m4a")
        path = folder / f"music{suffix}"
        download(choice, path)
        return (path, AUDIO_FORMATS[suffix]), False, note
    return (path, "wav"), False, note


def qa_music(music, bed, volume):
    """For sound_qa: a recorded bed goes in as written, so its level can be compared with the effects."""
    if not bed or volume <= 0:
        return {}
    return {"music": music[0], "music_gain_db": 20 * float(np.log10(volume / MUSIC_BASE_VOLUME))}


def mix_v2_on():
    """MIX_V2=1 turns on the extra voice processing (level match per line, EQ, de-esser). Off by default."""
    return os.environ.get("MIX_V2") == "1"


PRESET = None  # set by apply_preset when the spec names a sound_preset


def sound_preset_on():
    """spec['sound_preset'] (clean, punchy, cinematic, calm) sets music level, sfx gain and sfx reverb.
    A spec without it changes nothing. SOUND_PRESET=0 turns presets off."""
    return os.environ.get("SOUND_PRESET") != "0"


def apply_preset(spec):
    """Turned off or no sound_preset in the spec: change nothing and return None. Otherwise set music_volume and PRESET."""
    global PRESET
    PRESET = None
    if not sound_preset_on() or not spec.get("sound_preset"):
        return None
    import sound_presets
    PRESET = sound_presets.preset(str(spec["sound_preset"]))
    spec["music_volume"] = PRESET["music_volume"]
    return PRESET


def duck_ratio():
    """Music ducking ratio under speech: 6 without a preset, else 10 * preset duck (clean 0.60 gives 6)."""
    return round(10 * PRESET["duck"], 2) if PRESET else 6


def line_gain_db(path, target):
    """Static gain in dB that brings one voice file to `target` LUFS (0 if it cannot be measured)."""
    run = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True)
    found = re.findall(r"I:\s+(-?[\d.]+) LUFS", run.stderr)
    if not found or float(found[-1]) < -50:
        return 0.0
    return target - float(found[-1])


def voice_line_filter(index, n, tempo, start, v2, gain_db=0.0):
    """Filter text for one voice line. v2 adds a per-line level match so quiet and loud lines sit together."""
    level = f"volume={gain_db:.2f}dB,alimiter=limit=0.84:level=false:latency=1," if v2 else ""
    return (f"[{index}:a]atempo={tempo:.3f},{level}adelay={int(start * 1000)}:all=1,"
            f"aresample={SR}[v{n}]")


def voice_eq_filter(v2):
    """EQ and de-esser for the joined voice (v2 only): trim mud, add presence, tame hiss."""
    if not v2:
        return ""
    return ("equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1:g=2,"
            "deesser=i=0.4:m=0.5:f=0.5,")


def wav_channels(path):
    with wave.open(str(path), "rb") as handle:
        return handle.getnchannels()


def sfx_mix_options(cues, clips):
    """For mux: hits marked duck dip the music when nobody speaks."""
    duck = [] if clips else [c.get("peak_at", c.get("at")) for c in cues if isinstance(c, dict) and c.get("duck")]
    return {"duck": duck}


def recorded_note():
    """One short report line: how many catalog sounds played, and each one that fell back to synth."""
    import sound_assets
    if not sound_assets.NOTES:
        return ""
    bad = [f"{k}={v}" for k, v in sorted(sound_assets.NOTES.items()) if v != "recorded"]
    good = len(sound_assets.NOTES) - len(bad)
    return f"recorded sounds: {good} played, {len(bad)} synth fallback" + (": " + "; ".join(bad[:8]) if bad else "")


def mux(silent, final, total, clips, music, music_volume, effects, duck=(), bed=False):
    """Mix voice, music and effects as separate stems, then set the final loudness.

    Voice: join lines, remove rumble, even out the level, set to VOICE_LUFS.
    Music: filtered, set to MUSIC_LUFS (scaled by music_volume), ducked while someone speaks.
    Effects: peak-limited, ducked a little under speech. Synth and recorded get the same chain, because
    both are already leveled per category; a lower limit would undo that.
    """
    if not clips and not music and not effects:
        silent.replace(final)
        return ""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent)]
    graph, mix, index = [], [], 1
    voices = []
    for n, (path, start, tempo) in enumerate(clips):
        cmd += ["-i", str(path)]
        gain = 0.0
        if mix_v2_on():  # line target = VOICE_LUFS plus what the style asks for
            gain = line_gain_db(path, VOICE_LUFS + V2_MAKEUP_DB + (LINE_GAINS[n] if n < len(LINE_GAINS) else 0.0))
        graph.append(voice_line_filter(index, n, tempo, start, mix_v2_on(), gain))
        voices.append(f"[v{n}]")
        index += 1
    stems = []  # effect stems as (file, ducking); the plain one first, then any bus stems
    if effects:
        import sound_stereo
        stems = [(effects, sound_stereo.PLAIN_DUCK)]
        stems += [(sound_stereo.bus_path(effects, bus), duck) for bus, duck in sound_stereo.BUSES.items()
                  if sound_stereo.bus_path(effects, bus).exists()]
    keys = int(bool(music)) + len(stems) if voices else 0
    if voices:
        dynamics = ("alimiter=limit=0.84:level=false:latency=1" if mix_v2_on() else
                    "acompressor=threshold=0.125:ratio=3:attack=8:release=120:makeup=1.5,"
                    f"loudnorm=I={VOICE_LUFS}:TP=-2:LRA=7")
        chain = (f"{''.join(voices)}amix=inputs={len(voices)}:duration=longest:normalize=0,apad,"
                 f"atrim=0:{total:.3f},highpass=f=80,{voice_eq_filter(mix_v2_on())}"
                 f"{dynamics},aresample={SR}")
        if keys:
            chain += f",asplit={1 + keys}[vo]" + "".join(f"[k{j}]" for j in range(keys))
        else:
            chain += "[vo]"
        graph.append(chain)
        mix.append("[vo]")
    key = 0
    if music:
        path, fmt = music
        cmd += ["-protocol_whitelist", "file", "-stream_loop", "-1", "-f", fmt, "-i", str(path)]
        import sound_stereo
        # a bed of recordings already has its level: no low-pass, no dynamic loudness pass
        shaping = "highpass=f=35," if bed else f"highpass=f=60,lowpass=f=9000,loudnorm=I={MUSIC_LUFS}:TP=-3:LRA=7,"
        graph.append(f"[{index}:a]aresample={SR},atrim=0:{total:.3f},asetpts=PTS-STARTPTS,{shaping}"
                     f"volume={music_volume / MUSIC_BASE_VOLUME:.3f},{sound_stereo.duck_filter(duck)}"
                     f"afade=t=out:st={max(0, total - 1):.3f}:d=1[m]")
        index += 1
        if voices:  # lower the music while someone is speaking
            graph.append(f"[m][k{key}]sidechaincompress=threshold=0.02:ratio={duck_ratio():g}:attack=20:release=400[m2]")
            key += 1
            mix.append("[m2]")
        else:
            mix.append("[m]")
    if len(stems) > 1:  # buses: duck each stem its own way, then one filter and limiter for all effects
        parts = []
        for j, (path, (threshold, ratio, attack, release)) in enumerate(stems):
            cmd += ["-i", str(path)]
            graph.append(f"[{index}:a]aresample={SR}[s{j}]")
            index += 1
            if voices:
                graph.append(f"[s{j}][k{key}]sidechaincompress=threshold={threshold}:ratio={ratio}:"
                             f"attack={attack}:release={release}[d{j}]")
                key += 1
                parts.append(f"[d{j}]")
            else:
                parts.append(f"[s{j}]")
        graph.append(f"{''.join(parts)}amix=inputs={len(parts)}:duration=longest:normalize=0,"
                     + "alimiter=limit=0.9:level=false:latency=1[fx]")
        mix.append("[fx]")
    elif effects:
        cmd += ["-i", str(effects)]
        graph.append(f"[{index}:a]aresample={SR},alimiter=limit=0.9:level=false:latency=1[s]")
        index += 1
        if voices:
            graph.append(f"[s][k{key}]sidechaincompress=threshold=0.03:ratio=3:attack=10:release=250[s2]")
            key += 1
            mix.append("[s2]")
        else:
            mix.append("[s]")
    if bed or (effects and wav_channels(effects) == 2):  # bring every stem to stereo at the same level
        import sound_stereo
        for k, label in enumerate(mix):
            graph.append(f"{label}{sound_stereo.UPMIX}[w{k}]")
            mix[k] = f"[w{k}]"
    joined = f"{''.join(mix)}amix=inputs={len(mix)}:duration=longest:normalize=0"
    encode = ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", str(final)]
    # v2 with voice: levels are already set, only limit peaks, so quiet lines are not lifted again
    if mix_v2_on() and voices:
        graph.append(f"{joined},alimiter=limit=0.84:level=false:latency=1,aresample=48000,apad[a]")
        subprocess.run(cmd + ["-filter_complex", ";".join(graph), "-map", "0:v", "-map", "[a]"] + encode, check=True)
        return ""
    # Otherwise: mix to a file, measure it, then apply ONE gain to the whole video. A single-pass loudnorm
    # here changed the gain over time and erased the difference between quiet and loud sounds.
    premix = pathlib.Path(final).with_name("premix.wav")
    graph.append(f"{joined},aresample=48000,apad,atrim=0:{total:.3f}[a]")
    subprocess.run(cmd + ["-filter_complex", ";".join(graph), "-map", "[a]", "-c:a", "pcm_f32le", str(premix)],
                   check=True)
    lufs, peak = measure_level(premix)
    gain = final_gain_db(lufs, peak)
    level = (f"[1:a]volume={gain:.2f}dB,aresample=192000,alimiter=limit={10 ** (FINAL_CEIL_DB / 20):.3f}:"
             "level=false:latency=1,aresample=48000,apad[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-i", str(premix),
                    "-filter_complex", level, "-map", "0:v", "-map", "[a]"] + encode, check=True)
    premix.unlink(missing_ok=True)
    held = lufs is not None and lufs > -60 and gain < VOICE_LUFS - lufs - 0.05
    return f"final level: constant {gain:+.1f} dB" + (" (held back so peaks are not crushed)" if held else "")


FINAL_CEIL_DB = -2.0  # highest sample the final limiter lets through
FINAL_LIMIT_DB = 6.0  # the limiter may take at most this much off the highest peaks
FINAL_MAX_GAIN_DB = 20.0


def final_gain_db(lufs, peak_db):
    """The one gain for the finished mix: towards VOICE_LUFS, but never so much that peaks get crushed."""
    if lufs is None or peak_db is None or lufs <= -60:
        return 0.0
    return round(min(VOICE_LUFS - lufs, FINAL_CEIL_DB - peak_db + FINAL_LIMIT_DB, FINAL_MAX_GAIN_DB), 2)


def measure_level(path):
    """-> (integrated LUFS, true peak dBFS), or (None, None) when ffmpeg gives no numbers."""
    text = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    summary = text[text.rfind("Summary:"):]
    loud = re.search(r"I:\s+(-?[\d.]+) LUFS", summary)
    peak = re.search(r"Peak:\s+(-?[\d.]+) dBFS", summary)
    return (float(loud.group(1)), float(peak.group(1))) if loud and peak else (None, None)


def audio_report(path):
    """Measure the finished mix so its level can be checked without listening."""
    try:
        result = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128=peak=true",
                                 "-f", "null", "-"], capture_output=True, text=True)
        text = result.stderr
        summary = text[text.rfind("Summary:"):]
        loud = re.search(r"I:\s+(-?[\d.]+) LUFS", summary)
        lra = re.search(r"LRA:\s+(-?[\d.]+) LU", summary)
        peak = re.search(r"Peak:\s+(-?[\d.]+) dBFS", summary)
        if not (loud and peak):
            return ""
        i, tp = float(loud.group(1)), float(peak.group(1))
        notes = []
        if i > -14:
            notes.append("loud")
        if i < -19:
            notes.append("quiet")
        if tp > -1:
            notes.append("peaks near clipping")
        spread = float(lra.group(1)) if lra else 0.0
        line = f"audio: loudness {i:.1f} LUFS, range {spread:.1f} LU, true peak {tp:.1f} dBTP"
        return line + (" WARNING: " + ", ".join(notes) if notes else " (balanced)")
    except Exception as error:
        return f"audio: could not measure ({str(error)[:80]})"


# WebGL on CPU runners (FX.stage3d, GL transitions): without these newer Chromium refuses a software context.
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]


def extra_libs():
    """Libraries named in scripts/libs.json (files inside LIBS_DIR) and the scripts/fx-*.js wrappers. They are served
    as lib/<name>.js and cost nothing unless a page asks for them with <script src="lib/<name>.js">."""
    found = {}
    here = pathlib.Path(__file__).parent
    for wrapper in sorted(here.glob("fx-*.js")):
        found[f"lib/{wrapper.stem}.js"] = wrapper
    base = os.environ.get("LIBS_DIR")
    if base:
        found.update(page_ready.three_libs(base))
        manifest = json.loads((here / "libs.json").read_text(encoding="utf-8"))
        for name, rel in manifest.items():
            path = pathlib.Path(base) / rel
            if ".." not in rel and path.is_file():
                found[f"lib/{name}.js"] = path
    return found


def inject(html, timings):
    """Put VOICE, SFX, the toolbox and GSAP in front of the page's own scripts."""
    data = json.dumps(timings, ensure_ascii=False).replace("<", "\\u003c")
    tags = (f'<meta charset="utf-8"><script>window.VOICE={data};window.SFX=[];</script>'
            f'<script src="{ORIGIN}lib/toolbox.js"></script>')
    if os.environ.get("GSAP_JS"):
        tags += f'<script src="{ORIGIN}lib/gsap.js"></script>'
    tags += page_ready.importmap(html, ORIGIN)
    for pattern in (r"<head[^>]*>", r"<html[^>]*>", r"<!doctype[^>]*>"):
        found = re.search(pattern, html, re.IGNORECASE)
        if found:
            return html[:found.end()] + tags + html[found.end():]
    return tags + html


def preview_times(spec, timings, duration, total):
    times = spec.get("preview_times") or []
    if not times:
        times = [v["start"] + min(0.9, (v["end"] - v["start"]) * 0.85) for v in timings]
        if len(times) < 6:
            times += [duration * (i + 0.5) / 6 for i in range(6 - len(times))]
        times.sort()
        if len(times) > 9:
            times = [times[round(i * (len(times) - 1) / 8)] for i in range(9)]
    return [min(max(0, t), total - 0.001) for t in times[:9]]


def motion_scan(frame, total):
    """Preview check (project engine-detail-upgrade task 5): look at the whole video every ~total/150 s (0.2 s at least) and measure
    brightness and frame-to-frame change. Returns (report lines, time of the biggest change or None). Flashes, big jumps and long stills show up
    as numbers even when the 9 contact frames miss them."""
    try:
        import io
        import numpy as np
        from PIL import Image
    except Exception as error:
        return [f"motion scan: skipped ({error})"], None
    step = max(0.2, total / 150)
    ts, bright, diff, prev = [], [], [], None
    t = 0.0
    while t < total - 0.001:
        try:
            im = np.asarray(Image.open(io.BytesIO(frame(t))).convert("L").resize((54, 96)), dtype=float)
        except Exception:
            t += step
            continue
        ts.append(t)
        bright.append(float(im.mean()))
        diff.append(0.0 if prev is None else float(np.abs(im - prev).mean()))
        prev = im
        t += step
    if len(ts) < 3:
        return ["motion scan: too few frames"], None
    lines = [f"motion scan: {len(ts)} frames every {step:.2f}s (brightness 0-255, change = mean pixel change)"]
    order = sorted(range(1, len(ts)), key=lambda i: -diff[i])
    peaks = []
    for i in order:
        if all(abs(ts[i] - ts[j]) >= 1.0 for j in peaks):
            peaks.append(i)
        if len(peaks) == 4:
            break
    lines.append("biggest changes: " + ", ".join(f"{ts[i]:.2f}s ({diff[i]:.0f})" for i in peaks))
    flashes = [ts[i] for i in range(1, len(ts) - 1)
               if (bright[i] - bright[i - 1]) * (bright[i] - bright[i + 1]) > 0 and min(abs(bright[i] - bright[i - 1]), abs(bright[i] - bright[i + 1])) > 35]
    lines.append("flashes (one-frame brightness spike >35): " + (", ".join(f"{x:.2f}s" for x in flashes[:6]) if flashes else "none"))
    stills, start = [], None
    for i in range(1, len(ts) + 1):
        still = i < len(ts) and diff[i] < 0.3
        if still and start is None:
            start = ts[i - 1]
        if not still and start is not None:
            if ts[i - 1] - start >= 3.0:
                stills.append(f"{start:.1f}-{ts[i - 1]:.1f}s")
            start = None
    lines.append("still for 3 s or more: " + (", ".join(stills[:4]) if stills else "none"))
    return lines, ts[peaks[0]] if peaks else None


def contact_sheet(count, width, height):
    portrait = height > width
    # Fewer frames per sheet means bigger frames (image viewers shrink anything over ~1500 px).
    if portrait:
        cols, thumb = (3, 420) if count <= 6 else (5, 300)
    else:
        cols, thumb = (2, 700) if count <= 6 else (3, 500)
    cols = min(count, cols)
    rows = (count + cols - 1) // cols
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "1", "-i", str(OUT / "p%02d.jpg"),
                    "-vf", f"scale={thumb}:-2,tile={cols}x{rows}:padding=6:color=white",
                    "-frames:v", "1", "-q:v", "4", str(OUT / "preview.jpg")], check=True)


def motion_strip(count, width, height):
    # Consecutive frames 0.2 s apart so entrances, wipes and transitions can be judged.
    thumb = 340 if height > width else 380
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "1", "-i", str(OUT / "m%02d.jpg"),
                    "-vf", f"scale={thumb}:-2,tile=4x{(count + 3) // 4}:padding=4:color=black",
                    "-frames:v", "1", "-q:v", "4", str(OUT / "motion.jpg")], check=True)


import chunk_plan

CHUNK_SECONDS = 2.5  # short chunks so every runner core has a browser to drive (measured 2.1x on 4 CPUs)


DRAFT_FPS = 20
DRAFT_SHORT_SIDE = 720


def output_size(width, height, draft):
    """Encoded picture size. A draft is shrunk so its short side is 720; the page keeps its full viewport,
    so the layout is the same as in the final."""
    k = min(1.0, DRAFT_SHORT_SIDE / min(width, height)) if draft else 1.0
    return round(width * k / 2) * 2, round(height * k / 2) * 2


def _open_page(p, html, libs, assets_dir, allowed, width, height, scale):
    """A browser with the page loaded and ready, set up exactly as for rendering."""
    def route(r):
        url = r.request.url.split("?")[0].split("#")[0]
        if url == ORIGIN:
            return r.fulfill(body=html, content_type="text/html; charset=utf-8")
        rel = url[len(ORIGIN):] if url.startswith(ORIGIN) else ""
        if rel in libs:
            return r.fulfill(path=libs[rel], content_type="text/javascript; charset=utf-8")
        if rel.startswith("assets/") and rel[7:] in allowed:
            kind = mimetypes.guess_type(rel)[0] or "application/octet-stream"
            return r.fulfill(path=str(pathlib.Path(assets_dir) / rel[7:]), content_type=kind)
        return r.abort()

    browser = p.chromium.launch(args=["--proxy-server=http://127.0.0.1:9",
                                      "--force-webrtc-ip-handling-policy=disable_non_proxied_udp", *GL_ARGS])
    context = browser.new_context(viewport={"width": width, "height": height},
                                  device_scale_factor=scale, service_workers="block")
    context.route("**/*", route)
    context.route_web_socket("**/*", lambda ws: ws.close())
    page = context.new_page()
    page.set_default_timeout(120_000)  # heavy pages: 4 browsers loading at once passed 30 s (run 52084782653)
    page.goto(ORIGIN, wait_until="load")
    page.add_style_tag(content="[data-render-hide]{display:none!important}")
    page.evaluate("() => document.fonts.ready.then(() => true)")
    page_ready.wait_ready(page)
    return browser, page


def _chunk_worker(job):
    """Render frames [first, last) in its own browser; lossless PNG goes straight into x264. seek(t) is pure,
    so any chunk can start anywhere and the result equals a one-pass render."""
    (html, libs, assets_dir, allowed, width, height, fps, duration, first, last, path, scale, enc, threads, size) = job
    part = str(path) + ".part.mp4"

    with sync_playwright() as p:
        browser, page = _open_page(p, html, libs, assets_dir, allowed, width, height, scale)
        ffmpeg = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "png", "-framerate", str(fps), "-i", "-",
             "-vf", f"scale={size[0]}:{size[1]}:flags=lanczos", "-threads", str(threads)] + enc + [part],
            stdin=subprocess.PIPE)
        try:
            for n in range(first, last):
                page.evaluate("t => seek(t)", min(n / fps, duration - 0.001))
                ffmpeg.stdin.write(page.screenshot(type="png"))
        finally:
            ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError("FFmpeg failed while encoding a chunk")
        browser.close()
    os.replace(part, path)
    return str(path)


def _keep_old_chunks(spec, html, libs, assets_dir, allowed, fps, duration, size, scale, bounds, pending):
    """patch_video: take unchanged chunks from the earlier video. Any problem means: render everything."""
    import partial_render
    import reuse_video
    try:
        reuse_video.fetch(spec["patch_video"], OUT / "old.mp4", urllib.request.build_opener(HttpsOnlyRedirect))
        with sync_playwright() as p:
            browser, page = _open_page(p, html, libs, assets_dir, allowed, spec["width"], spec["height"], scale)

            def frame(n):
                page.evaluate("t => seek(t)", min(n / fps, duration - 0.001))
                return page.screenshot(type="png")

            kept = partial_render.keep_unchanged(OUT / "old.mp4", bounds, pending, fps, size, frame,
                                                 spec.get("redo") or [], OUT / "old_cut")
            browser.close()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"Partial render not possible, rendering all: {error}", flush=True)
        return []
    print(f"Partial render: {len(kept)} of {len(pending)} chunks kept from the earlier video", flush=True)
    return kept


def render_frames(html, libs, assets_dir, allowed, spec, frames, fps, duration, silent, draft, part=None,
                  shards=None):
    """Split the video into CHUNK_SECONDS chunks, render them in parallel browsers (a failed chunk is retried) and
    join them without re-encoding. Chunks already on disk from the same render are reused."""
    cpus = os.cpu_count() or 2
    workers = max(1, int(os.environ.get("RENDER_WORKERS") or min(4, cpus)))
    threads = max(2, cpus // workers)
    size = output_size(spec["width"], spec["height"], draft)
    if draft:
        scale, enc = size[0] / spec["width"], ["-c:v", "libx264", "-crf", "22", "-preset", "veryfast", "-pix_fmt", "yuv420p"]
    else:  # 2x supersampling, lossless frames, x264 slow crf 18 (measured: ~40% smaller than 15, VMAF within 1)
        scale, enc = 2, ["-c:v", "libx264", "-crf", "18", "-preset", "slow", "-profile:v", "high",
                         "-x264-params", "aq-mode=3", "-pix_fmt", "yuv420p"]
    folder = OUT / "chunks"
    folder.mkdir(exist_ok=True)
    tag = hashlib.sha1(f"{html}|{fps}|{spec['width']}|{spec['height']}|{draft}|{size}".encode()).hexdigest()[:10]
    bounds = chunk_plan.chunk_bounds(frames, fps, part[1] if part else shards, CHUNK_SECONDS)
    chunks = [(idx, folder / f"{tag}_{idx:04d}.mp4", first, last) for idx, (first, last) in enumerate(bounds)]
    if part is not None:  # sharded run: this runner renders chunk i when i % shards == shard, then stops
        chunks = [c for c in chunks if c[0] % part[1] == part[0]]
    pending = [c for c in chunks if not c[1].exists()]
    print(f"Frames: {frames} in {len(chunks)} chunks, {len(chunks) - len(pending)} reused, {workers} workers", flush=True)
    libs_str = {k: str(v) for k, v in libs.items()}
    if pending and spec.get("patch_video"):
        kept = set(_keep_old_chunks(spec, html, libs_str, str(assets_dir), sorted(allowed), fps, duration, size, scale,
                                    bounds, pending))
        pending = [c for c in pending if c[0] not in kept]
    for attempt in range(3):
        if not pending:
            break
        failed = []
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers,
                                                    mp_context=multiprocessing.get_context("spawn")) as pool:
            futures = {pool.submit(_chunk_worker, (html, libs_str, str(assets_dir), sorted(allowed), spec["width"],
                                                   spec["height"], fps, duration, c[2], c[3], str(c[1]), scale, enc,
                                                   threads, size)): c for c in pending}
            for future in concurrent.futures.as_completed(futures):
                c = futures[future]
                try:
                    future.result()
                    print(f"Chunk {c[0] + 1}/{len(chunks)} done", flush=True)
                except Exception as error:
                    failed.append(c)
                    print(f"Chunk {c[0] + 1} failed (try {attempt + 1}/3): {str(error)[:200]}", flush=True)
        pending = failed
    if pending:
        sys.exit(f"Chunks failed after 3 tries: {[c[0] + 1 for c in pending]}")
    if part is not None:
        return
    listing = folder / "list.txt"
    listing.write_text("".join(f"file '{c[1].resolve()}'\n" for c in chunks), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-c", "copy", str(silent)], check=True)


def main():
    spec = load_spec()
    apply_preset(spec)
    OUT.mkdir(exist_ok=True)
    assets = OUT / "assets"
    assets.mkdir(exist_ok=True)
    for asset in spec["assets"]:
        name = asset["name"]
        if pathlib.Path(name).name != name or name.startswith("."):
            sys.exit("Invalid asset name")
        download(asset["url"], assets / name)
        if asset.get("cutout"):
            cut_out(assets / name)
    allowed = {asset["name"] for asset in spec["assets"]}
    libs = {"lib/toolbox.js": pathlib.Path(__file__).with_name("toolbox.js")}
    if os.environ.get("GSAP_JS"):
        libs["lib/gsap.js"] = pathlib.Path(os.environ["GSAP_JS"])
    libs.update(extra_libs())

    # Voice first: the page lays out its animation from these timings.
    # It must also run before Playwright, whose event loop would clash with asyncio.run().
    clips, timings, voice_end = make_voice(spec["voiceover"], spec["voice"], spec.get("rate", 0),
                                          spec.get("engine", "chatterbox"))
    html = inject(spec["html"], timings)
    blocked = []

    def route(r):
        url = r.request.url.split("?")[0].split("#")[0]
        if url == ORIGIN:
            return r.fulfill(body=html, content_type="text/html; charset=utf-8")
        path = url[len(ORIGIN):] if url.startswith(ORIGIN) else ""
        if path in libs:
            return r.fulfill(path=str(libs[path]), content_type="text/javascript; charset=utf-8")
        if path.startswith("assets/") and path[7:] in allowed:
            kind = mimetypes.guess_type(path)[0] or "application/octet-stream"
            return r.fulfill(path=str(assets / path[7:]), content_type=kind)
        blocked.append(url[:120])
        return r.abort()

    draft = bool(spec.get("draft"))  # quick check only: 720p, 20 fps, fast encode
    fps = min(spec["fps"], DRAFT_FPS) if draft else spec["fps"]
    preview = bool(spec.get("preview"))
    silent = OUT / "silent.mp4"
    reused = ""  # report line when the picture of an earlier render is kept
    errors = []
    with sync_playwright() as p:
        # The dead proxy blocks any network traffic that request routing does not catch.
        browser = p.chromium.launch(args=["--proxy-server=http://127.0.0.1:9",
                                          "--force-webrtc-ip-handling-policy=disable_non_proxied_udp", *GL_ARGS])
        context = browser.new_context(viewport={"width": spec["width"], "height": spec["height"]},
                                      device_scale_factor=2,  # 2x supersampling, scaled down when encoding
                                      service_workers="block")
        context.route("**/*", route)
        context.route_web_socket("**/*", lambda ws: ws.close())
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        page.goto(ORIGIN, wait_until="load")
        page.add_style_tag(content="[data-render-hide]{display:none!important}")
        page.evaluate("() => document.fonts.ready.then(() => true)")
        try:
            page_ready.wait_ready(page)
        except Exception as error:
            sys.exit(f"{str(error)[:300]}. Page errors: {errors[:3]} blocked: {blocked[:3]}")
        info = page.evaluate("""() => ({
            duration: typeof DURATION === 'number' ? DURATION : null,
            seek: typeof seek === 'function' })""")
        if not info["seek"] or not info["duration"] or not 0 < info["duration"] <= MAX_SECONDS:
            sys.exit(f"HTML must define DURATION (0-{MAX_SECONDS}) and seek(t). Page errors: {errors[:3]} blocked: {blocked[:3]}")
        duration = info["duration"]
        cues = spec.get("sfx", []) + page.evaluate("() => Array.isArray(window.SFX) ? window.SFX : []")
        spec["sheet"] = page.evaluate("() => window.SHEET === undefined ? null : window.SHEET")
        import sound_plan  # cues with peak_at get their start time here
        cues = sound_plan.resolve(cues, effect, SR)
        choice = music_choice(spec["music"], page.evaluate("() => typeof window.MUSIC === 'string' ? window.MUSIC : ''"))

        total = max(duration, voice_end + 0.3)  # hold the last frame while the voice finishes
        if total > MAX_SECONDS:
            sys.exit("Voice-over makes the video longer than the limit")

        def frame(at, full=False):
            page.evaluate("t => seek(t)", min(at, duration - 0.001))
            if full:  # lossless 2x frame for the video
                return page.screenshot(type="png")
            return page.screenshot(type="jpeg", quality=92, scale="css")

        import visual_gate  # the page's contact/facing checks, before any video frame
        fails, moments = visual_gate.run(page, lambda at: page.evaluate("t => seek(t)", at), duration, html)
        visual = visual_gate.line(fails, moments)
        print(visual, flush=True)
        if fails and not preview:
            sys.exit(visual)

        if not preview:  # the preview reports the same fault in its visual qa lines
            import visual_qa
            stop, qa_line = visual_qa.gate(page, lambda at: page.evaluate("t => seek(t)", min(at, duration - 0.001)), frame,
                                           [total * (i + 0.5) / 12 for i in range(12)])
            print(qa_line, flush=True)
            if stop:
                sys.exit(qa_line)

        if preview:
            times = preview_times(spec, timings, duration, total)
            if moments and not spec.get("preview_times"):  # action moments first, then the usual spread
                times = sorted(set(moments[:6] + times))[:9] if len(moments) < 9 else moments[:9]
            for n, at in enumerate(times):
                try:
                    shot = frame(at)
                except Exception as error:  # report it, still show the frame
                    errors.append(f"seek({at:.2f}): {str(error)[:200]}")
                    shot = page.screenshot(type="jpeg", quality=92, scale="css")
                (OUT / f"p{n:02d}.jpg").write_bytes(shot)
            motion_at = spec.get("motion_at")
            scan_lines, peak_at = motion_scan(frame, total)
            try:
                import layout_scan
                scan_lines += layout_scan.scan(page, lambda at: page.evaluate("t => seek(t)", min(at, duration - 0.001)),
                                               [total * (i + 0.5) / 12 for i in range(12)])
            except Exception as error:
                scan_lines.append(f"layout scan: skipped ({str(error)[:120]})")
            try:
                import visual_qa
                scan_lines += visual_qa.scan(page, lambda at: page.evaluate("t => seek(t)", min(at, duration - 0.001)), frame,
                                             [total * (i + 0.5) / 12 for i in range(12)], layout_scan.DOM_JS)
            except Exception as error:
                scan_lines.append(f"visual qa: skipped ({str(error)[:120]})")
            try:
                import detail_check  # all code-level detail gaps at once; warning only
                scan_lines.append(detail_check.line(html))
            except Exception as error:
                scan_lines.append(f"detail check: skipped ({str(error)[:120]})")
            if motion_at is None:
                motion_at = max(0.0, peak_at - 0.4) if peak_at is not None else (max(0.0, timings[1]["start"] - 0.4) if len(timings) > 1 else 0.0)
            for n in range(8):
                at = min(motion_at + n * 0.2, total - 0.001)
                try:
                    shot = frame(at)
                except Exception:
                    shot = page.screenshot(type="jpeg", quality=85, scale="css")
                (OUT / f"m{n:02d}.jpg").write_bytes(shot)
            browser.close()
            contact_sheet(len(times), spec["width"], spec["height"])
            motion_strip(8, spec["width"], spec["height"])
            import sound_gate  # the preview reports what would stop the full render
            gate = sound_gate.run(sys.modules[__name__], cues, total, clips, choice, spec, OUT / "gate")
            scan_lines.insert(0, sound_gate.line(gate["fails"], gate["warns"]))
            scan_lines.insert(0, visual)
        else:
            frames = round(total * fps)
            total = frames / fps
            if spec.get("reuse_video"):  # audio-only replace: check the picture while the page is open
                import reuse_video
                try:
                    opener = urllib.request.build_opener(HttpsOnlyRedirect)
                    reuse_video.fetch(spec["reuse_video"], OUT / "old.mp4", opener)
                    reused = reuse_video.prepare(OUT / "old.mp4", silent, *output_size(spec["width"], spec["height"], draft), fps, total,
                                                 lambda at: frame(at, True))
                except (ValueError, OSError, subprocess.CalledProcessError) as error:
                    sys.exit(f"audio-only replace: {error}")
                print(reused, flush=True)
            browser.close()  # each worker opens its own browser
            import sound_gate  # all audio before any frame: a problem stops here, not after the long render
            gate = sound_gate.run(sys.modules[__name__], cues, total, clips, choice, spec, OUT)
            if gate["fails"]:
                sys.exit(sound_gate.line(gate["fails"], gate["warns"]))
            print(sound_gate.line([], gate["warns"]), flush=True)
            if not reused:
                render_frames(html, libs, assets, allowed, spec, frames, fps, duration, silent, draft)

    report = [f"duration={total:.2f}s"]
    report.append(f"output: {'x'.join(map(str, output_size(spec['width'], spec['height'], draft)))} at {fps} fps"
                  + (f" (draft: asked {spec['fps']} fps)" if fps != spec["fps"] else ""))
    report += [f"voice[{i}] {v['start']:.2f}-{v['end']:.2f}s words={len(v['words'])}" for i, v in enumerate(timings)]
    if preview:
        report.append("frames at: " + ", ".join(f"{t:.2f}" for t in times))
        report.append(f"motion strip: 8 frames from {motion_at:.2f}s, every 0.2s (default = biggest change found by the scan; set motion_at to inspect another moment)")
        report += scan_lines
    report += CUT_NOTES + ([reused] if reused else [])
    report += [f"page error: {e}" for e in errors[:5]] + [f"blocked: {u}" for u in blocked[:5]]
    (OUT / "report.txt").write_text("\n".join(report)[:3000], encoding="utf-8")
    print("\n".join(report))
    if preview:
        return

    music, bed, music_note, effects = (gate[k] for k in ("music", "bed", "music_note", "effects"))
    level_note = mux(silent, OUT / "video.mp4", total, clips, music, spec["music_volume"], effects,
                     bed=bed, **sfx_mix_options(cues, clips))
    note = "\n".join(x for x in (level_note, music_note, recorded_note(),
                                 sound_gate.line([], gate["warns"]) if gate["warns"] else "") if x)
    if note:
        with open(OUT / "report.txt", "a", encoding="utf-8") as handle:
            handle.write("\n" + note)
        print(note)
    print(f"Done: out/video.mp4 ({total:.2f}s)")
    summary = audio_report(OUT / "video.mp4")
    if summary:
        with open(OUT / "report.txt", "a", encoding="utf-8") as handle:
            handle.write("\n" + summary)
        print(summary)
    if effects:
        import sound_qa
        synced = sound_qa.summary(OUT / "video.mp4", cues, effects, effect,
                                  **qa_music(music, bed, spec["music_volume"]))
        with open(OUT / "report.txt", "a", encoding="utf-8") as handle:
            handle.write("\n" + synced)
        print(synced)
    import release_notes  # flags REPORT_V2 / MEDIA_CHECK, OFF by default
    extra = release_notes.extra_lines(OUT / "video.mp4", total, os.environ.get("HTML_PAYLOAD", ""), html)
    if extra:
        with open(OUT / "report.txt", "a", encoding="utf-8") as handle:
            handle.write("\n" + extra)
        print(extra)


if __name__ == "__main__":
    main()
