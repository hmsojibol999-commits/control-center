"""Tests for sound_catalog (pure python)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sound_catalog as c


def sound(name="tap_01", **over):
    a = dict(name=name, source="https://example.org/" + name, license="cc0", fallback="click",
             file="private/" + name + ".wav", category="ui", desc="soft tap", tags=["tap", "soft"],
             use_cases=["button"], duration=0.2, rate=48000, channels=2, lufs=-24.0, peak_db=-6.0,
             transient_s=0.01)
    a.update(over)
    return a


def main():
    assert c.validate([sound()])["ok"], c.validate([sound()])  # private file absent here: still valid
    for bad in (dict(license="cc-by-nc"), dict(category="noise"), dict(transient_s=0.5), dict(channels=6),
                dict(peak_db=1.0), dict(tags=[]), dict(source="http://example.org/x"), dict(duration=0)):
        assert not c.validate([sound(**bad)])["ok"], bad
    assert not c.validate([])["ok"]
    assert not c.validate([sound(), sound()])["ok"]  # same name and url
    items = [sound("a", tags=["soft"]), sound("b"), sound("z", category="impact"), sound("d", tags=["hard"])]
    assert [a["name"] for a in c.search(items, "ui", ["Tap", "soft"])] == ["b", "a"]
    assert [a["name"] for a in c.search(items, "impact")] == ["z"]
    print("ok sound catalog")


if __name__ == "__main__":
    main()
