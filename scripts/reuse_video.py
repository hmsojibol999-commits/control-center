"""Audio-only replace: keep the picture of an earlier render and mix new sound onto it (no frame rendering).

The old picture is used only if size, fps and length match and sample frames of the current page look the same.
"""
import io
import subprocess
import urllib.request

import numpy as np
from PIL import Image

MAX_VIDEO = 1024 * 1024 * 1024
BLOCK = 16
# Worst 16x16 block, mean grey difference. Measured (640x480, x264 crf 18): same page 1.9 to 3.0, changed word or
# moved box above 100.
MAX_BLOCK_DIFF = 12.0
# Largest shift of one colour channel in a 16x16 block's average. Averaging cancels codec noise, so a tint that barely
# moves grey still shows. Measured (owl page): same page up to 12.5 (720p draft) and 5.6 (1080p final), a light blue
# watch face instead of cream 25.6 and up, while its grey difference was as low as 10. A tint under 16 is not seen.
MAX_COLOUR_SHIFT = 16.0


def fetch(url, path, opener):
    if not url.startswith("https://"):
        raise ValueError("reuse_video must be an https URL")
    request = urllib.request.Request(url, headers={"User-Agent": "docuvideo"})
    with opener.open(request, timeout=120) as response, open(path, "wb") as out:
        size = 0
        while chunk := response.read(1 << 20):
            size += len(chunk)
            if size > MAX_VIDEO:
                raise ValueError("the earlier video is larger than 1 GB")
            out.write(chunk)


def probe(path):
    """(width, height, fps, seconds) of the first video stream."""
    text = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                           "stream=width,height,r_frame_rate,duration", "-of", "default=nw=1", str(path)],
                          capture_output=True, text=True, check=True).stdout
    info = dict(line.split("=", 1) for line in text.split())
    top, bottom = info["r_frame_rate"].split("/")
    return int(info["width"]), int(info["height"]), float(top) / float(bottom), float(info["duration"])


def grey(data, size=None):
    image = Image.open(io.BytesIO(data)).convert("RGB")
    if size and image.size != size:
        image = image.resize(size, Image.LANCZOS)
    return np.asarray(image.convert("L"), dtype=float)


def colour_shift(a, b):
    h, w = (a.shape[0] // BLOCK) * BLOCK, (a.shape[1] // BLOCK) * BLOCK
    d = (a[:h, :w] - b[:h, :w]).reshape(h // BLOCK, BLOCK, w // BLOCK, BLOCK, 3)
    return float(np.abs(d.mean(axis=(1, 3))).max())


def difference(new, old, size):
    """(changed, grey block difference, colour shift) of two picture files' bytes, both at `size`."""
    block = block_diff(grey(new, size), grey(old, size))
    a, b = (Image.open(io.BytesIO(data)).convert("RGB") for data in (new, old))
    a, b = (np.asarray(i if i.size == size else i.resize(size, Image.LANCZOS), dtype=float) for i in (a, b))
    shift = colour_shift(a, b)
    return block > MAX_BLOCK_DIFF or shift > MAX_COLOUR_SHIFT, block, shift


def old_frame(path, at):
    return subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{at:.4f}", "-i", str(path), "-frames:v", "1",
                           "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True, check=True).stdout


def block_diff(a, b):
    h, w = (a.shape[0] // BLOCK) * BLOCK, (a.shape[1] // BLOCK) * BLOCK
    d = np.abs(a[:h, :w] - b[:h, :w]).reshape(h // BLOCK, BLOCK, w // BLOCK, BLOCK)
    return float(d.mean(axis=(1, 3)).max())


def prepare(old, silent, width, height, fps, total, frame, samples=12):
    """Check `old` against the current page and write its picture, without sound, to `silent`.

    frame(t) returns a lossless screenshot of the page at time t, at any supersampling. Returns a report line;
    raises ValueError.
    """
    w, h, rate, seconds = probe(old)
    if (w, h) != (width, height) or abs(rate - fps) > 0.01 or abs(seconds - total) > 1.5 / fps:
        raise ValueError(f"earlier video is {w}x{h} {rate:g}fps {seconds:.2f}s, this spec is "
                         f"{width}x{height} {fps}fps {total:.2f}s: a full render is needed")
    worst = 0.0
    for i in range(samples):
        at = int(total * fps * (i + 0.5) / samples) / fps  # exactly on a frame
        # seek half a frame early: a rounded timestamp just past the frame makes ffmpeg return the next one
        changed, diff, shift = difference(frame(at), old_frame(old, max(0.0, at - 0.5 / fps)), (width, height))
        if changed:
            raise ValueError(f"picture differs at {at:.2f}s (block difference {diff:.0f}, colour shift {shift:.0f}): "
                             "a full render is needed")
        worst = max(worst, diff)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(old), "-map", "0:v", "-c", "copy",
                    str(silent)], check=True)
    return f"audio-only replace: picture reused, {samples} frames checked (worst block difference {worst:.1f})"
