"""Pure-helper test for voice_chatterbox (needs only numpy): python scripts/test_voice_helpers.py"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import voice_chatterbox as cb

plain = cb.gap_after("It is fine.", 0.7, 0, 0)
question = cb.gap_after("Is it fine?", 0.7, 0, 0)
shout = cb.gap_after("It is fine!", 0.7, 0, 0)
dots = cb.gap_after("It is fine...", 0.7, 0, 0)
assert dots > plain > question > shout, (dots, plain, question, shout)
assert cb.gap_after("It is fine.", 0.7, 3, 2) == cb.gap_after("It is fine.", 0.7, 3, 2)
values = {cb.gap_after("Same.", 0.7, n, m) for n in range(5) for m in range(5)}
assert len(values) > 3, values
for v in values:
    assert 0.63 <= v <= 0.77, v
assert cb.gap_after("Hi.", 5.0, 0, 0) <= 2.0
assert cb.gap_after("Hi.", 0.0, 0, 0) >= 0.15
assert cb.sentence_tempo(0, 1) == 1.0
assert cb.sentence_tempo(0, 3) == 1.0
assert cb.sentence_tempo(2, 3) == 0.96
assert cb.CACHE_VERSION == "v6"
assert cb.split_role("sad:1.2@boy") == ("sad:1.2", "boy")
assert cb.split_role("sad@robot") == ("sad", "")
assert cb.split_role("sad") == ("sad", "")
assert cb.known_role("sad:0.5@old_man") and cb.known_role("hook") and not cb.known_role("sad@robot")
assert cb.settings("sad:1.2@boy") == cb.settings("sad:1.2")
assert cb.line_role({"text": "Hi.", "style": "sad", "speaker": "boy"}, 0, 3) == "sad@boy"
assert cb.line_role({"text": "Hi.", "style": "sad"}, 1, 3) == "sad"
assert cb.line_role({"text": "Hi.", "speaker": "man"}, 0, 3) == "hook@man"
import numpy as np
t = np.arange(24000) / 24000
f0 = cb.estimate_pitch(0.3 * np.sin(2 * np.pi * 150 * t), 24000)
assert f0 and 140 < f0 < 160, f0
assert cb.estimate_pitch(0.1 * np.random.RandomState(0).randn(24000), 24000) is None
assert cb.estimate_pitch(np.zeros(24000), 24000) is None
assert abs(cb.shift_factor("woman", 160) - 205 / 160) < 0.001
assert cb.shift_factor("boy", 100) == cb.SHIFT_MAX and cb.shift_factor("man", 300) == cb.SHIFT_MIN
assert cb.shift_factor("robot", 150) == 1.0 and cb.shift_factor("man", None) == 1.0
assert cb.tempo_filters(0.84) == "atempo=0.8400"
assert cb.tempo_filters(0.3).count("atempo") == 2 and cb.tempo_filters(3.0).count("atempo") == 2
sad = cb.settings("sad")
assert sad[2] < 1.0 < cb.settings("excited")[2]
print("voice helpers OK", sorted(values))
