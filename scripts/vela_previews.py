"""S6: render the VELA page once, then mix sound plans A, B and C onto the same frames.

Usage (inside the render image): python3 scripts/vela_previews.py
Writes out/vela-{a,b,c}.mp4 and out/vela-sound-report.txt.
"""
import base64
import gzip
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import render_html as r
import sound_plan
import sound_qa


def silent_video():
    """The normal renderer with no voice, music or effects."""
    spec = {"html": (ROOT / "examples/ad-vela.html").read_text(encoding="utf-8"),
            "width": 1920, "height": 1080, "fps": 60, "voiceover": [], "engine": "edge",
            "voice": "en-US-AriaNeural", "rate": 0, "assets": [], "sfx": [], "music": "none",
            "music_volume": 0, "preview": False, "preview_times": []}
    os.environ["HTML_PAYLOAD"] = base64.b64encode(gzip.compress(json.dumps(spec).encode())).decode()
    r.main()
    report = (r.OUT / "report.txt").read_text(encoding="utf-8")
    if "page error" in report or "blocked:" in report:
        sys.exit("page problem, see the render report")
    silent = r.OUT / "vela-silent.mp4"
    (r.OUT / "video.mp4").replace(silent)
    return silent


def variant(key, silent, total):
    plan = json.loads((ROOT / f"examples/sound/vela-{key}.json").read_text(encoding="utf-8"))
    result = sound_plan.compile_plan(plan, r.effect)
    if not result["ok"]:
        sys.exit(f"plan {key}: {result['errors']}")
    cues = result["cues"]
    music = r.OUT / f"music-{key}.wav"
    if plan["music"] == "default":
        r.default_music(total, music)
    else:
        r.mood_music(plan["music"], total, music)
    effects = r.OUT / f"sfx-{key}.wav"
    if not r.sfx_track(cues, total, effects):
        sys.exit(f"plan {key}: no effect was placed")
    final = r.OUT / f"vela-{key}.mp4"
    r.mux(silent, final, total, [], (music, "wav"), plan["music_volume"], effects)
    qa = sound_qa.report(final, cues, effects, r.effect)
    loud = qa["loudness"] or {}
    lines = [f"{key.upper()}: {plan['identity']}",
             f"  loudness {loud.get('lufs')} LUFS, true peak {loud.get('true_peak_dbtp')} dBTP, "
             f"tail {qa['tail_dbfs']} dBFS, stereo {qa['stereo']}"]
    lines += [f"  sync {row['name']}: plan {row['planned_s']} got {row['measured_s']} "
              f"({row['error_ms']} ms) {row['status']}" for row in qa["sync"]]
    lines.append("  findings: " + ("; ".join(qa["findings"]) or "none"))
    return "\n".join(lines)


def main():
    silent = silent_video()
    report = (r.OUT / "report.txt").read_text(encoding="utf-8")
    total = float(report.split("duration=", 1)[1].split("s", 1)[0])
    text = "\n".join(variant(key, silent, total) for key in "abc")
    (r.OUT / "vela-sound-report.txt").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
