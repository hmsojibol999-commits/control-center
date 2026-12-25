"""Final level: ONE gain for the whole video, so quiet and loud parts keep their difference.

The gain rule is pure. The real mux check needs ffmpeg and is skipped without it.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import render_html as r  # noqa: E402

assert r.final_gain_db(-24, -12) == 8.0
assert r.final_gain_db(-10, -1) == -6.0
assert r.final_gain_db(-30, -3) == 7.0  # held by the peaks
assert r.final_gain_db(-50, -40) == 20.0  # capped
assert r.final_gain_db(-70, -90) == 0.0 and r.final_gain_db(None, None) == 0.0

# each alimiter delays by 5 ms unless it compensates (measured with ffmpeg 6.1.1), and no effect is low-passed
source = pathlib.Path(r.__file__).read_text(encoding="utf-8")
chains = [part for part in source.split("alimiter=")[1:]]
assert chains and all("latency=1" in part[:80] for part in chains), [part[:60] for part in chains]
assert "lowpass=f=7500" not in source

if not shutil.which("ffmpeg"):
    print("test_final_level: ok (mux part skipped, no ffmpeg)")
    sys.exit(0)

SR = r.SR
t = np.arange(40 * SR) / SR
input_amp = np.where((t > 20) & (t < 30), 0.5, 0.02)
with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp)
    r.write_wav(tmp / "fx.wav", input_amp * np.sin(2 * np.pi * 440 * t))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=s=64x64:r=10:d=40",
                    "-c:v", "mpeg4", str(tmp / "silent.mp4")], check=True)
    note = r.mux(tmp / "silent.mp4", tmp / "out.mp4", 40.0, [], None, 0.35, tmp / "fx.wav")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(tmp / "out.mp4"), "-vn", "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    out = np.frombuffer(raw, np.float32).astype(float)


def gain(second):
    part = out[second * SR:(second + 1) * SR]
    return 20 * np.log10(np.sqrt(np.mean(part ** 2)) / (input_amp[second * SR + 1] / np.sqrt(2)))


loud_from = int(np.argmax(np.abs(out) > 0.5 * np.abs(out).max())) / SR  # the loud part starts at 20 s
assert abs(loud_from - 20.0) < 0.003, loud_from
gains = [gain(s) for s in (5, 15, 19, 25, 31, 35)]
assert max(gains) - min(gains) <= 1.0, [round(float(g), 1) for g in gains]
assert note.startswith("final level: constant"), note
print("test_final_level: ok", [round(float(g), 1) for g in gains], note)
