"""Stages of the sharded render: python scripts/render_stages.py plan | cached K | voice K | timeline | frames K N | final

The sharded workflow (.github/workflows/render-html-sharded.yml) spreads the slow work over many runners:
Chatterbox voice lines and 10 s video chunks. Every stage reads the same HTML_PAYLOAD as render_html.py and
uses its functions, so models, settings, frames and encoder are the same as in a single-runner render.
"""
import asyncio
import json
import math
import mimetypes
import os
import pathlib
import shutil
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import render_html as rh  # noqa: E402
import page_ready  # noqa: E402
import release_notes  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

OUT = rh.OUT
SENTENCES_PER_SHARD = 6  # about 3-4 minutes of Chatterbox on one runner
MAX_VOICE_SHARDS = 8
MAX_FRAME_SHARDS = 40  # more jobs than the 20 that run at once, so a free runner always has a next one


def set_output(name, value):
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(f"{name}={value}\n")
    print(f"{name}={value}", flush=True)


def is_chatterbox(spec, line):
    return spec.get("engine", "chatterbox") == "chatterbox" and (line.get("voice") or spec["voice"]).startswith("en-")


def load():
    spec = rh.load_spec()
    OUT.mkdir(exist_ok=True)
    return spec


def make_route(html, libs, assets, allowed):
    def route(r):
        url = r.request.url.split("?")[0].split("#")[0]
        if url == rh.ORIGIN:
            return r.fulfill(body=html, content_type="text/html; charset=utf-8")
        rel = url[len(rh.ORIGIN):] if url.startswith(rh.ORIGIN) else ""
        if rel in libs:
            return r.fulfill(path=libs[rel], content_type="text/javascript; charset=utf-8")
        if rel.startswith("assets/") and rel[7:] in allowed:
            kind = mimetypes.guess_type(rel)[0] or "application/octet-stream"
            return r.fulfill(path=str(assets / rel[7:]), content_type=kind)
        return r.abort()
    return route


def page_libs():
    libs = {"lib/toolbox.js": str(pathlib.Path(rh.__file__).with_name("toolbox.js"))}
    if os.environ.get("GSAP_JS"):
        libs["lib/gsap.js"] = os.environ["GSAP_JS"]
    libs.update({k: str(v) for k, v in rh.extra_libs().items()})
    return libs


def stage_plan():
    spec = load()
    if spec.get("preview"):
        sys.exit("Preview runs use render-html.yml, not the sharded workflow")
    if spec.get("reuse_video"):
        sys.exit("Audio-only replace uses render-html.yml, not the sharded workflow")
    import voice_chatterbox as cb
    lines = spec["voiceover"]
    weights = [len(cb.split_sentences(l["text"])) if is_chatterbox(spec, l) else 0.3 for l in lines]
    count = max(1, min(MAX_VOICE_SHARDS, math.ceil(sum(weights) / SENTENCES_PER_SHARD)))
    shards, load_by_shard = [[] for _ in range(count)], [0.0] * count
    for i in sorted(range(len(lines)), key=lambda n: -weights[n]):  # longest first onto the lightest shard
        k = load_by_shard.index(min(load_by_shard))
        shards[k].append(i)
        load_by_shard[k] += weights[i]
    (OUT / "plan.json").write_text(json.dumps({"shards": shards}), encoding="utf-8")
    set_output("voice_shards", json.dumps(list(range(count))))
    set_output("chatterbox", "true" if any(is_chatterbox(spec, l) for l in lines) else "false")


def chatterbox_job(cb, spec, i):
    """(text, role, rate) of line i, exactly as it is spoken and cached."""
    lines = spec["voiceover"]
    line = lines[i]
    role = cb.line_role(line, i, len(lines))
    line_rate = line.get("rate")
    return line["text"], role, int(spec.get("rate", 0) if line_rate is None else line_rate)


def stage_cached(k):
    """Is the voice stack needed for this shard? Not when every Chatterbox line is already in the cache."""
    spec = load()
    mine = json.loads((OUT / "plan.json").read_text(encoding="utf-8"))["shards"][k]
    missing = 0
    for i in mine:
        if is_chatterbox(spec, spec["voiceover"][i]):
            import voice_chatterbox as cb
            key = cb._cache_key(*chatterbox_job(cb, spec, i))
            missing += not all((cb._cache_dir() / f"{key}{ext}").exists() for ext in (".wav", ".json"))
    set_output("install", "true" if missing else "false")


def stage_voice(k):
    spec = load()
    lines = spec["voiceover"]
    rate = spec.get("rate", 0)
    mine = json.loads((OUT / "plan.json").read_text(encoding="utf-8"))["shards"][k]
    folder = OUT / "shard"
    (folder / "voice").mkdir(parents=True, exist_ok=True)
    began, meta, notes = time.time(), {}, []
    cb_lines = [i for i in mine if is_chatterbox(spec, lines[i])]
    if cb_lines:
        import voice_chatterbox as cb
        cache = cb._cache_dir()
        before = {p.name for p in cache.iterdir()}
        jobs = []
        for i in cb_lines:
            jobs.append((*chatterbox_job(cb, spec, i), folder / "voice" / f"voice{i:03d}.wav"))
        words, notes, error = cb.synthesize_safe(jobs, log=lambda m: print(m, flush=True))
        if error is not None:  # these lines stay out of meta: the edge loop below speaks them
            notes = [cb.fallback_note(error, len(cb_lines))]
        else:
            for i, job, w in zip(cb_lines, jobs, words):
                meta[str(i)] = {"kind": "cb", "path": f"voice/voice{i:03d}.wav", "words": w}
        fresh = folder / "vcache_new"  # lines made in this run, merged into the shared cache by the timeline job
        fresh.mkdir(exist_ok=True)
        for p in cache.iterdir():
            if p.name not in before:
                shutil.copy(p, fresh / p.name)
    for i in mine:
        if str(i) in meta:
            continue
        line = lines[i]
        line_rate = line.get("rate")
        path = folder / "voice" / f"voice{i:03d}.mp3"
        w = asyncio.run(rh.tts(line["text"], line.get("voice") or spec["voice"],
                               int(rate if line_rate is None else line_rate), path))
        meta[str(i)] = {"kind": "edge", "path": f"voice/voice{i:03d}.mp3", "words": w}
    (folder / "shard.json").write_text(json.dumps({"lines": meta, "notes": notes, "seconds": round(time.time() - began)}),
                                      encoding="utf-8")
    print(f"Voice shard {k}: {len(mine)} lines in {time.time() - began:.0f}s", flush=True)


def stage_timeline():
    spec = load()
    lines = spec["voiceover"]
    assets = OUT / "assets"
    assets.mkdir(exist_ok=True)
    for asset in spec["assets"]:
        name = asset["name"]
        if pathlib.Path(name).name != name or name.startswith("."):
            sys.exit("Invalid asset name")
        rh.download(asset["url"], assets / name)
        if asset.get("cutout"):
            rh.cut_out(assets / name)
    allowed = {asset["name"] for asset in spec["assets"]}

    cache = pathlib.Path(os.environ.get("VOICE_CACHE") or pathlib.Path.home() / ".cache" / "docuvideo" / "voice")
    cache.mkdir(parents=True, exist_ok=True)
    prepared, notes, seconds = {}, [], []
    parts_root = OUT / "parts"
    part_dirs = sorted(parts_root.glob("voice-*"))
    if not part_dirs and (parts_root / "shard.json").exists():  # a single artifact may be unpacked straight into parts/
        part_dirs = [parts_root]
    for part in part_dirs:
        info = json.loads((part / "shard.json").read_text(encoding="utf-8"))
        for i, m in info["lines"].items():
            prepared[int(i)] = (str(part / m["path"]), m["words"], m["kind"])
        notes += info["notes"]
        seconds.append(info["seconds"])
        fresh = part / "vcache_new"
        if fresh.is_dir():
            for f in fresh.iterdir():
                shutil.copy(f, cache / f.name)
    missing = [i for i in range(len(lines)) if i not in prepared]
    if missing:
        sys.exit(f"Voice lines missing from the shards: {missing}")
    clips, timings, voice_end = rh.make_voice(lines, spec["voice"], spec.get("rate", 0),
                                              spec.get("engine", "chatterbox"), prepared=prepared)
    html = rh.inject(spec["html"], timings)

    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--proxy-server=http://127.0.0.1:9",
                                          "--force-webrtc-ip-handling-policy=disable_non_proxied_udp", *rh.GL_ARGS])  # WebGL, or 3D screenshots can be blank
        context = browser.new_context(viewport={"width": spec["width"], "height": spec["height"]},
                                      device_scale_factor=1, service_workers="block")
        context.route("**/*", make_route(html, page_libs(), assets, allowed))
        context.route_web_socket("**/*", lambda ws: ws.close())
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        page.goto(rh.ORIGIN, wait_until="load")
        page.evaluate("() => document.fonts.ready.then(() => true)")
        page_ready.wait_ready(page)
        info = page.evaluate("""() => ({
            duration: typeof DURATION === 'number' ? DURATION : null,
            seek: typeof seek === 'function' })""")
        if not info["seek"] or not info["duration"] or not 0 < info["duration"] <= rh.MAX_SECONDS:
            sys.exit(f"HTML must define DURATION (0-{rh.MAX_SECONDS}) and seek(t). Page errors: {errors[:3]}")
        duration = info["duration"]
        cues = spec.get("sfx", []) + page.evaluate("() => Array.isArray(window.SFX) ? window.SFX : []")
        spec["sheet"] = page.evaluate("() => window.SHEET === undefined ? null : window.SHEET")
        import sound_plan  # cues with peak_at get their start time here
        cues = sound_plan.resolve(cues, rh.effect, rh.SR)
        choice = rh.music_choice(spec["music"],
                                 page.evaluate("() => typeof window.MUSIC === 'string' ? window.MUSIC : ''"))
        import visual_gate  # the page's contact/facing checks, before any frame runner starts
        fails, moments = visual_gate.run(page, lambda at: page.evaluate("t => seek(t)", at), duration, html)
        visual = visual_gate.line(fails, moments)
        print(visual, flush=True)
        if fails:
            sys.exit(visual)
        import visual_qa  # near-empty picture gate (same as render_html; this is the path real renders take)
        span = max(duration, voice_end + 0.3)
        stop, qa_line = visual_qa.gate(page, lambda at: page.evaluate("t => seek(t)", min(at, duration - 0.001)),
                                       lambda at: page.screenshot(type="jpeg", quality=92),
                                       [span * (i + 0.5) / 12 for i in range(12)])
        print(qa_line, flush=True)
        if stop:
            sys.exit(qa_line)
        browser.close()

    draft = bool(spec.get("draft"))
    fps = min(spec["fps"], rh.DRAFT_FPS) if draft else spec["fps"]
    total = max(duration, voice_end + 0.3)
    if total > rh.MAX_SECONDS:
        sys.exit("Voice-over makes the video longer than the limit")
    frames = round(total * fps)
    total = frames / fps
    # one job per 6 s of video; each gets several chunks and renders them side by side
    shards = 1 if frames <= fps * 10 else min(MAX_FRAME_SHARDS, math.ceil(frames / (fps * 6)))
    chunks = len(rh.chunk_plan.chunk_bounds(frames, fps, shards, rh.CHUNK_SECONDS))

    report = [f"duration={total:.2f}s"]
    report += [f"voice[{i}] {v['start']:.2f}-{v['end']:.2f}s words={len(v['words'])}" for i, v in enumerate(timings)]
    if seconds:
        report.append(f"voice engine: sharded over {len(seconds)} runners, slowest {max(seconds)}s")
    report += notes[:8]
    report.append(visual)
    report.append(qa_line)
    report += [f"page error: {e}" for e in errors[:5]]
    (OUT / "page.html").write_text(html, encoding="utf-8")
    (OUT / "timeline.json").write_text(json.dumps({
        "clips": [[str(c[0]), c[1], c[2]] for c in clips], "timings": timings, "voice_end": voice_end,
        "duration": duration, "total": total, "frames": frames, "fps": fps, "draft": draft,
        "cues": cues, "music": choice, "chunks": chunks, "shards": shards, "report": report}), encoding="utf-8")
    print("\n".join(report), flush=True)
    import sound_gate  # before the frame runners start
    gate = sound_gate.run(rh, cues, total, clips, choice, spec, OUT / "gate")
    if gate["fails"]:
        sys.exit(sound_gate.line(gate["fails"], gate["warns"]))
    print(sound_gate.line([], gate["warns"]), flush=True)
    set_output("frame_shards", json.dumps(list(range(shards))))


def read_timeline():
    timeline = json.loads((OUT / "timeline.json").read_text(encoding="utf-8"))
    html = (OUT / "page.html").read_text(encoding="utf-8")
    return timeline, html


def stage_frames(k, count):
    spec = load()
    tl, html = read_timeline()
    allowed = {asset["name"] for asset in spec["assets"]}
    rh.render_frames(html, page_libs(), OUT / "assets", allowed, spec, tl["frames"], tl["fps"], tl["duration"],
                     OUT / "silent.mp4", tl["draft"], part=(k, count))


def sync_report(cues):
    """Which sound starts when, and how long after its start the loudest part lands (lag vs the motion start)."""
    import sound_plan
    lags, lines = {}, []
    for cue in sorted(cues, key=lambda c: float(c.get("at", 0)))[:300]:
        name = str(cue.get("name"))
        if name not in lags:
            sound = rh.effect(name)
            if sound is None or len(sound) > 6.5 * rh.SR:  # a long bed has no hit to time
                lags[name] = None
                continue
            lags[name] = sound_plan.lag(sound, rh.SR)  # also reads stereo recordings
        if lags[name] is not None and len(lines) < 40:
            at = float(cue["at"])
            lines.append(f"sfx {name:<9} start {at:6.2f}s  loudest {at + lags[name]:6.2f}s  lag {lags[name]:.2f}s")
    if not lines:
        return ""
    worst = max(l for l in lags.values() if l is not None)
    return "\n--- sound sync ---\n" + "\n".join(lines) + f"\nworst lag {worst:.2f}s (under 0.15s is in step)"


def stage_final():
    spec = load()
    rh.apply_preset(spec)  # same as render_html.main; no change unless the spec names a sound_preset
    tl, html = read_timeline()
    got = len(list((OUT / "chunks").glob("*_[0-9][0-9][0-9][0-9].mp4")))
    if got < tl["chunks"]:
        sys.exit(f"Only {got} of {tl['chunks']} video chunks arrived")
    allowed = {asset["name"] for asset in spec["assets"]}
    silent = OUT / "silent.mp4"
    # Every chunk exists, so this only joins them (no re-encode).
    rh.render_frames(html, page_libs(), OUT / "assets", allowed, spec, tl["frames"], tl["fps"], tl["duration"],
                     silent, tl["draft"], shards=tl.get("shards"))
    total = tl["total"]
    music, bed, music_note = rh.music_track(tl.get("music") or spec["music"], total, OUT)
    effects = OUT / "sfx.wav" if rh.sfx_track(tl["cues"], total, OUT / "sfx.wav") else None
    import sound_gate  # this may be another runner than the gate's: a download can still fail here
    lost = sound_gate.problems(tl["cues"], total, rh.effect)
    if lost:
        sys.exit(sound_gate.line(lost))
    clips = [(pathlib.Path(p), s, t) for p, s, t in tl["clips"]]
    level_note = rh.mux(silent, OUT / "video.mp4", total, clips, music, spec["music_volume"], effects,
           bed=bed, **rh.sfx_mix_options(tl["cues"], clips))
    print(f"Done: out/video.mp4 ({total:.2f}s)", flush=True)
    warns = sound_gate.quality(tl["cues"], rh.effect)[1]
    note = "\n".join(x for x in (level_note, music_note, rh.recorded_note(),
                                 sound_gate.line([], warns) if warns else "") if x)
    if note:
        print(note, flush=True)
    report = "\n".join(tl["report"] + ([note] if note else []))[:3000]  # early: release notes are cut short
    report += sync_report(tl["cues"])
    summary = rh.audio_report(OUT / "video.mp4")
    if effects:
        import sound_qa
        synced = sound_qa.summary(OUT / "video.mp4", tl["cues"], effects, rh.effect,
                                  **rh.qa_music(music, bed, spec["music_volume"]))
        summary = "\n".join(x for x in (summary, synced) if x)
    extra = release_notes.extra_lines(OUT / "video.mp4", total, os.environ.get("HTML_PAYLOAD", ""), html)  # flags OFF = ""
    (OUT / "report.txt").write_text(report + ("\n" + summary if summary else "") + ("\n" + extra if extra else ""),
                                    encoding="utf-8")
    if summary:
        print(summary)
    if extra:
        print(extra)


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else ""
    if stage == "plan":
        stage_plan()
    elif stage == "cached":
        stage_cached(int(sys.argv[2]))
    elif stage == "voice":
        stage_voice(int(sys.argv[2]))
    elif stage == "timeline":
        stage_timeline()
    elif stage == "frames":
        stage_frames(int(sys.argv[2]), int(sys.argv[3]))
    elif stage == "final":
        stage_final()
    else:
        sys.exit("usage: render_stages.py plan | cached K | voice K | timeline | frames K N | final")
