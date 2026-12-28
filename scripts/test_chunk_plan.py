from chunk_plan import chunk_bounds, frame_shards

for frames, shards in ((6481, 20), (486, 2), (7, 20), (552, 1), (18000, 20)):
    bounds = chunk_bounds(frames, 30, shards, 2.5)
    assert bounds[0][0] == 0 and bounds[-1][1] == frames
    assert all(a < b for a, b in bounds)
    assert all(x[1] == y[0] for x, y in zip(bounds, bounds[1:]))
assert len(chunk_bounds(6481, 30, 20, 2.5)) % 80 == 0
assert chunk_bounds(552, 30, 1, 2.5)[0] == (0, 75)
assert frame_shards(150, 30, False) == 40 and frame_shards(18000, 30, False) == 40
assert frame_shards(7, 30, False) == 7
assert frame_shards(300, 30, True) == 1 and frame_shards(1200, 30, True) == 7
assert len(chunk_bounds(150, 30, 40, 2.5)) == 150
print("chunk_plan OK")
