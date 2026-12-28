"""Where each video chunk starts and ends. Pure, so the frame runners and the final join always agree."""
import math

WORKERS = 4  # browsers per runner
SHARDED_SECONDS = 1.5  # short chunks spread heavy scenes over many runners
FRAME_SHARDS = 40  # frame jobs of a final render; the workflow runs 20 at once (max-parallel)


def frame_shards(frames, fps, draft):
    """Frame jobs for one render. Final: always 40, short or long. Draft: one per 6 s."""
    if not draft:
        return max(1, min(FRAME_SHARDS, frames))
    return 1 if frames <= fps * 10 else min(FRAME_SHARDS, math.ceil(frames / (fps * 6)))


def chunk_bounds(frames, fps, shards, default_seconds):
    """[(first, last)]. Sharded: a multiple of shards x WORKERS equal chunks, so no browser waits for work."""
    if not shards or shards <= 1:
        size = int(fps * default_seconds)
        return [(first, min(frames, first + size)) for first in range(0, frames, size)]
    per_round = shards * WORKERS
    rounds = max(1, math.ceil(frames / (fps * SHARDED_SECONDS * per_round)))
    count = min(frames, per_round * rounds)
    return [(i * frames // count, (i + 1) * frames // count) for i in range(count)]
