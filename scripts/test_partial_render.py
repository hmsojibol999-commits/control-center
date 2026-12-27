import pathlib
import shutil
import subprocess
import tempfile

from partial_render import forced_chunks, sample_frames, split_old

bounds = [(0, 45), (45, 90), (90, 130)]
assert forced_chunks(bounds, 30, [[1.6, 2.0]]) == {1}
assert forced_chunks(bounds, 30, [[1.4, 3.1]]) == {0, 1, 2}
assert forced_chunks(bounds, 30, []) == set()
assert sample_frames(45, 90) == [45, 67, 89] and sample_frames(3, 4) == [3]

try:
    import io

    import numpy as np
    from PIL import Image

    import reuse_video
except ImportError:
    print("partial_render: colour test SKIPPED (no numpy or Pillow)")
else:
    def png(pixels):
        data = io.BytesIO()
        Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8)).save(data, "PNG")
        return data.getvalue()

    cream = np.full((64, 64, 3), (224, 219, 208), dtype=float)
    noisy = cream + np.random.default_rng(1).integers(-6, 7, cream.shape)
    tinted = np.full((64, 64, 3), (202, 212, 222), dtype=float)
    assert not reuse_video.difference(png(noisy), png(cream), (64, 64))[0], "codec-like noise is not a change"
    changed, block, shift = reuse_video.difference(png(tinted), png(cream), (64, 64))
    assert changed and block < reuse_video.MAX_BLOCK_DIFF < shift, (block, shift)
    print("partial_render: colour test OK")

if not shutil.which("ffmpeg"):
    print("partial_render OK (ffmpeg missing: cut test SKIPPED)")
    raise SystemExit


def hashes(path):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "framemd5", "-"],
                         capture_output=True, text=True, check=True).stdout
    return [line.split(",")[-1].strip() for line in out.splitlines() if not line.startswith("#")]


with tempfile.TemporaryDirectory() as name:
    tmp = pathlib.Path(name)
    chunks = []
    for i, (first, last) in enumerate(bounds):
        chunks.append(tmp / f"c{i}.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30",
                        "-vf", f"select=gte(n\\,{first}),setpts=PTS-STARTPTS", "-frames:v", str(last - first),
                        "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-pix_fmt", "yuv420p", str(chunks[-1])],
                       check=True)
    (tmp / "list.txt").write_text("".join(f"file '{c}'\n" for c in chunks))
    old = tmp / "old.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
                    "-c", "copy", str(old)], check=True)
    for piece, chunk in zip(split_old(old, bounds, tmp / "cut"), chunks):
        assert hashes(piece) == hashes(chunk), piece
    try:
        split_old(old, [(0, 40), (40, 130)], tmp / "bad")
    except ValueError:
        pass
    else:
        raise AssertionError("a cut off a keyframe must fail")
print("partial_render OK (cut pieces equal the original chunks)")
