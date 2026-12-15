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
assert cb.CACHE_VERSION == "v5"
sad = cb.settings("sad")
assert sad[2] < 1.0 < cb.settings("excited")[2]
print("voice helpers OK", sorted(values))
