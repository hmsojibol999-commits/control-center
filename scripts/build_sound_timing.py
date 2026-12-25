"""Write sound_timing.json: onset, peak and length of every sound, for window.SOUNDS in the page.

Run in the render image (the recordings are downloaded): python3 scripts/build_sound_timing.py
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import render_html as r  # noqa: E402
import sfx_library  # noqa: E402
import sound_assets  # noqa: E402
import sound_plan  # noqa: E402

BUILT_IN = ("whoosh", "swish", "pop", "click", "tick", "ding", "correct", "wrong", "riser", "slide", "strike",
            "highlight", "reveal")
OUT = pathlib.Path(__file__).with_name("sound_timing.json")


def row(name, sound):
    return {"onset": round(sound_plan.onset(sound), 3), "peak": round(sound_plan.lag(sound), 3),
            "length": round(len(sound) / r.SR, 3), "anchor": sound_plan.anchor(name)}


if __name__ == "__main__":
    table = {name: row(name, r.effect(name)) for name in [*BUILT_IN, *sfx_library.B, *sound_assets.items()]}
    bad = [name for name in sound_assets.items() if sound_assets.NOTES.get(name) != "recorded"]
    if bad:
        sys.exit(f"not written, recordings missing: {bad}")
    OUT.write_text(json.dumps(table, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(table)} sounds")
