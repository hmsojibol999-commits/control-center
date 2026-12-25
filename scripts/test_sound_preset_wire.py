"""Test the SOUND_PRESET wiring in render_html (flag off = no change). Needs numpy + playwright import only."""
import os
import pathlib
import sys
import tempfile
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_html as r

ROOT = pathlib.Path(__file__).resolve().parent.parent


def check_schema():
    import sound_presets
    text = (ROOT / "cloudflare" / "htmlspec.ts").read_text(encoding="utf-8")
    line = text.split("sound_preset: z.enum([")[1].split("]")[0]
    assert sorted(n.strip().strip('"') for n in line.split(",")) == sorted(sound_presets.PRESETS), line


def check_duck():
    r.PRESET = None
    assert r.duck_ratio() == 6  # no preset: same ducking as before
    real = r.subprocess.run
    try:
        for name, ratio in (("clean", "6"), ("punchy", "7"), ("cinematic", "5.5")):
            run(True, {"sound_preset": name})
            seen = []
            r.subprocess.run = lambda cmd, **kw: (seen.append(" ".join(cmd)), type("Done", (), {"stderr": ""}))[1]
            r.mux(pathlib.Path("s.mp4"), pathlib.Path("f.mp4"), 2.0, [("v.wav", 0, 1.0)], ("m.wav", "wav"), 0.2, None)
            assert any(f"ratio={ratio}:attack=20" in cmd for cmd in seen), (name, seen)
    finally:
        r.subprocess.run = real


def check_sharded_final(out):
    """The sharded workflow mixes in render_stages.stage_final: it must apply the preset too."""
    import render_stages as st
    seen = {}
    spec = {"music": "none", "music_volume": 0.35, "sound_preset": "cinematic", "assets": []}
    tl = {"chunks": 0, "frames": 0, "fps": 30, "duration": 1.0, "draft": True, "total": 1.0, "cues": [], "clips": [],
          "report": []}
    st.OUT = out
    st.load = lambda: dict(spec)
    st.read_timeline = lambda: (tl, "")
    st.page_libs = lambda: {}
    st.release_notes.extra_lines = lambda *a: ""
    r.render_frames = lambda *a, **k: None
    r.mux = lambda *a, **k: seen.update(volume=a[5])
    r.audio_report = lambda path: ""
    for flag, volume in ((False, 0.35), (True, 0.28), (None, 0.28)):  # None: no env variable at all
        set_flag(flag)
        st.stage_final()
        assert seen["volume"] == volume, (flag, seen)




def energy(path, a, b):
    with wave.open(str(path)) as w:
        assert w.getsampwidth() == 2, w.getsampwidth()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768
        sr = w.getframerate()
    return float(np.sum(x[int(a * sr):int(b * sr)] ** 2))


def set_flag(flag):
    if flag is None:
        os.environ.pop("SOUND_PRESET", None)
    else:
        os.environ["SOUND_PRESET"] = "1" if flag else "0"


def run(flag, spec_extra):
    set_flag(flag)
    spec = {"music_volume": 0.35, **spec_extra}
    got = r.apply_preset(spec)
    return spec, got


def main():
    check_schema()
    spec, got = run(False, {"sound_preset": "cinematic"})
    assert got is None and spec["music_volume"] == 0.35 and r.PRESET is None  # flag off: nothing changes
    spec, got = run(None, {"sound_preset": "cinematic"})
    assert got and spec["music_volume"] != 0.35  # no env variable needed
    spec, got = run(None, {})
    assert got is None and spec["music_volume"] == 0.35
    spec, got = run(True, {})
    assert got is None and spec["music_volume"] == 0.35  # flag on, no preset named: nothing changes
    spec, got = run(True, {"sound_preset": "cinematic"})
    assert got and spec["music_volume"] == r.PRESET["music_volume"] != 0.35
    spec, got = run(True, {"sound_preset": "nonsense"})
    assert got and got["music_volume"] == 0.20  # unknown name falls back to the default preset

    cues = [{"at": 0.2, "name": "blip", "volume": 0.8}]
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)
        r.OUT = pathlib.Path(d)
        run(False, {"sound_preset": "cinematic"})
        dry = pathlib.Path(d) / "dry.wav"
        assert r.sfx_track(cues, 3.0, dry) == 1
        run(True, {"sound_preset": "cinematic"})
        wet = pathlib.Path(d) / "wet.wav"
        assert r.sfx_track(cues, 3.0, wet) == 1
        start = 0.2 + len(r.effect("blip")) / r.SR + 0.05  # just after the dry sound ends
        tail_dry, tail_wet = energy(dry, start, start + 0.4), energy(wet, start, start + 0.4)
        assert tail_wet > tail_dry * 5 + 1e-9, (tail_dry, tail_wet)  # reverb tail exists only with the preset
        check_duck()
        check_sharded_final(pathlib.Path(d))
    os.environ.pop("SOUND_PRESET", None)
    print("ok sound preset wiring")


if __name__ == "__main__":
    main()
