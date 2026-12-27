"""Partial re-render: cut an earlier video back into its chunks, so unchanged chunks need no new frames.

The final join copies the chunk streams, so every chunk of an earlier video starts on a keyframe and can be cut
out again without re-encoding. This works only when the chunk bounds are the same as in that render.
"""
import pathlib
import shutil
import subprocess


def forced_chunks(bounds, fps, redo):
    """Indexes of chunks that touch a [start, end] second range the caller wants rendered again."""
    return {i for i, (first, last) in enumerate(bounds)
            for start, end in redo if first / fps < end and last / fps > start}


def sample_frames(first, last):
    """Frames of a kept chunk to compare with the current page: first, middle, last."""
    return sorted({first, (first + last - 1) // 2, last - 1})


def frame_count(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=nb_read_packets", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return int(out.strip().strip(","))


def split_old(old, bounds, folder):
    """Cut `old` at the chunk bounds. Returns one path per chunk; ValueError if any piece has the wrong length."""
    folder = pathlib.Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    total = frame_count(old)
    if total != bounds[-1][1]:
        raise ValueError(f"earlier video has {total} frames, this one {bounds[-1][1]}: a full render is needed")
    cuts = ",".join(str(first) for first, _ in bounds[1:])
    command = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(old), "-map", "0:v", "-c", "copy", "-f", "segment",
               "-reset_timestamps", "1"]
    command += ["-segment_frames", cuts] if cuts else ["-segment_time", "1000000"]
    subprocess.run(command + [str(folder / "old_%04d.mp4")], check=True)
    pieces = [folder / f"old_{i:04d}.mp4" for i in range(len(bounds))]
    for piece, (first, last) in zip(pieces, bounds):
        if not piece.exists() or frame_count(piece) != last - first:
            raise ValueError(f"cannot cut the earlier video at frame {first}: a full render is needed")
    return pieces


def keep_unchanged(old, bounds, chunks, fps, size, frame, redo, folder):
    """Copy every unchanged chunk of `old` to its new path. `chunks` is [(index, path, first, last)] still to
    render; frame(n) returns a screenshot of frame n of the current page. Returns the indexes kept."""
    import reuse_video
    w, h, rate, _ = reuse_video.probe(old)
    if (w, h) != tuple(size) or abs(rate - fps) > 0.01:
        raise ValueError(f"earlier video is {w}x{h} {rate:g}fps: a full render is needed")
    pieces = split_old(old, bounds, folder)
    forced = forced_chunks(bounds, fps, redo)
    kept = []
    for index, path, first, last in chunks:
        if index in forced:
            continue
        for n in sample_frames(first, last):
            before = reuse_video.old_frame(pieces[index], max(0.0, (n - first - 0.5) / fps))
            diff = reuse_video.block_diff(reuse_video.grey(frame(n), tuple(size)), reuse_video.grey(before))
            if diff > reuse_video.MAX_BLOCK_DIFF:
                break
        else:
            shutil.copy(pieces[index], path)
            kept.append(index)
    return kept
