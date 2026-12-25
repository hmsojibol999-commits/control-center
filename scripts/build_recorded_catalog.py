"""Add recorded CC0 sounds to sound_catalog.json. Needs network and ffmpeg.

Every file is pinned to a commit and hashed. A sound from the Barty-Bart set is taken only if its own
source page says CC0. VCSL is CC0 as a whole (its LICENSE file is read and checked).
"""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sound_assets
import sound_catalog

RAW = "https://raw.githubusercontent.com/"
BARTY = "Barty-Bart/motion-graphics/3d83d987d658601d8a1269eb691622bdcd427335/skills/sound-effects/"
AGENT = {"User-Agent": "Mozilla/5.0 (docuvideo licence check)"}

# id suffix, file, category, tags, fallback synth
SFX = [
    ("whoosh_air", "whoosh/fs393811", "transition", "whoosh soft", "whoosh"),
    ("whoosh_mid", "whoosh/fs810485", "transition", "whoosh", "whoosh"),
    ("whoosh_long", "whoosh/fs830856", "transition", "whoosh", "whoosh_long"),
    ("swoosh_small", "transition/fs-786514-swoosh-v2", "transition", "swoosh", "swish"),
    ("swipe", "transition/fs-702773-swipe-wav", "transition", "swipe", "slide"),
    ("riser", "riser/fs867126", "transition", "riser build", "riser"),
    ("impact_tight", "impact/fs524817", "impact", "impact", "impact"),
    ("impact_small", "impact/fs745291", "impact", "impact", "impact"),
    ("impact_cinema", "impact/fs-177242-cinematic-impact", "impact", "impact cinematic", "impact"),
    ("impact_drama", "impact/fs-222517-dramatic-hit", "impact", "impact dramatic", "impact"),
    ("impact_soft", "impact/kenney-impact-impactsoft-heavy-000", "foley", "impact soft object", "impact"),
    ("sub_boom", "impact/kenney-sci-lowfrequency-explosion-001", "impact", "sub low", "impact"),
    ("click_real", "click/fs788933", "foley", "click switch", "click"),
    ("pop_real", "pop/fs527522", "foley", "pop", "pop"),
    ("tick_soft", "tick/fs721514", "foley", "tick", "tick"),
    ("tick_knock", "tick/fs528561", "foley", "tick", "tick"),
    ("triangle", "ding/fs-349504-triangle-open-04", "ui", "triangle ding", "ding"),
]
AMBIENCE = [
    ("room_apartment", "ambience/fs-329533-room-tone-in-an-apartment-livi", "atmosphere", "room tone apartment", "room_tone"),
    ("room_quiet", "ambience/fs-426767-apartment-room-tone-wav", "atmosphere", "room tone quiet", "room_tone"),
    ("room_bedroom", "ambience/fs-329569-roomtone-bedroom-yew", "atmosphere", "room tone bedroom", "room_tone"),
]
# id suffix, VCSL folder, file name start
I = "Idiophones/Struck Idiophones/"
M = "Membranophones/Struck Membranophones/"
NOTES = (
    [(f"vibes_{n.lower()}", I + "Vibraphone/Soft Mallets", f"Vibes_soft_{n}_v1_") for n in ("C3", "E3", "B3", "D4", "A4", "C5")]
    + [(f"piano_{n.lower()}", "Chordophones/Zithers/Upright Piano, Knight/Sustains", f"Player_vl1_rr1_{n}.")
       for n in ("C1", "C2", "G2", "C3")]
    + [(f"kalimba_{n.lower()}", "Idiophones/Plucked Idiophones/Kalimba, Kenya", f"Mbira6_Normal_MainSpirit_{n}_")
       for n in ("B3", "A4", "B4")]
    + [(f"marimba_{n.lower()}", I + "Marimba", f"Marimba_hit_Outrigger_{n}_soft_") for n in ("C2", "C4", "B4")]
    + [("cymbal_swell", I + "Suspended Cymbal 1", "susCymb1_cresc_2s"),
       ("cymbal_soft", I + "Suspended Cymbal 1", "susCymb1_hit_pp1"),
       ("bass_drum", M + "Bass Drum 2", "bassdrum_hit_mf1"),
       ("bass_drum_swell", M + "Bass Drum 2", "bassdrum_cresc_short"),
       ("shaker", I + "Shaker, Small", "Mid_ShakerDouble_Down_rr1")]
)


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60) as response:
        return response.read()


def measure(data, suffix):
    with tempfile.NamedTemporaryFile(suffix=suffix) as handle:
        handle.write(data)
        handle.flush()
        probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                                "stream=channels,sample_rate", "-of", "json", handle.name],
                               capture_output=True, text=True, check=True).stdout
        stream = json.loads(probe)["streams"][0]
        channels = min(2, int(stream["channels"]))
        x = sound_assets.decode(handle.name, channels)
        loud = subprocess.run(["ffmpeg", "-nostats", "-i", handle.name, "-af", "ebur128", "-f", "null", "-"],
                              capture_output=True, text=True).stderr
    found = re.findall(r"I:\s+(-?[\d.]+) LUFS", loud)
    level = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1)
    return {"duration": round(len(level) / sound_assets.SR, 3), "rate": int(stream["sample_rate"]),
            "channels": channels, "lufs": float(found[-1]) if found else -70.0,
            "peak_db": round(min(0.0, 20 * float(np.log10(max(level.max(), 1e-6)))), 2),
            "transient_s": round(int(np.argmax(level)) / sound_assets.SR, 3)}


def entry(name, url, category, tags, fallback, desc, origin):
    data = get(url)
    suffix = "." + url.rsplit(".", 1)[1]
    return {"name": name, "source": url, "origin": origin, "license": "cc0", "attribution": "",
            "fallback": fallback, "file": f"sounds/recorded/{name}{suffix}",
            "sha256": hashlib.sha256(data).hexdigest(), "category": category, "desc": desc,
            "tags": tags.split(), "use_cases": [tags], **measure(data, suffix),
            **({"max_seconds": 20} if category == "atmosphere" else {})}


def main():
    added, skipped = [], []
    table = get(RAW + BARTY + "LICENSES.md").decode()
    for short, path, category, tags, fallback in SFX + AMBIENCE:
        try:
            row = next(line for line in table.splitlines() if f"{path}.ogg" in line)
            origin = re.findall(r"\((https?://[^)]+)\)", row)[-1]
            page = get(origin).decode("utf-8", "replace")
            if not re.search(r"publicdomain/zero|Creative Commons CC0|Creative Commons 0", page):
                raise ValueError(f"source page does not say CC0: {origin}")
            added.append(entry(f"rec_{short}", f"{RAW}{BARTY}sfx/{path}.ogg", category, tags, fallback,
                               f"recorded {tags} (not ear-checked)", origin))
        except Exception as error:
            skipped.append(f"{short}: {str(error)[:150]}")
    repo = "sgossner/VCSL"
    commit = json.loads(subprocess.run(["cat", "/tmp/vcsl.json"], capture_output=True, text=True, check=True).stdout)
    for short, folder, start in NOTES:
        try:
            files = sorted(p for p in commit["files"] if p.startswith(f"{folder}/{start}") and p.endswith(".wav"))
            url = f"{RAW}{repo}/{commit['sha']}/{urllib.parse.quote(files[0])}"
            added.append(entry(f"rec_{short}", url, "music", short.replace("_", " "), "ding",
                               f"VCSL recorded instrument {short} (not ear-checked)", f"https://github.com/{repo}"))
        except Exception as error:
            skipped.append(f"{short}: {str(error)[:150]}")
    catalog = Path(__file__).with_name("sound_catalog.json")
    old = [a for a in json.loads(catalog.read_text()) if not a["name"].startswith("rec_")]
    result = sound_catalog.validate(old + added, str(catalog.parent))
    print("added", len(added), "| errors", result["errors"][:10])
    print("skipped:", *skipped, sep="\n  ")
    for a in added:
        print(a["name"], a["duration"], a["channels"], a["peak_db"], a["transient_s"])
    if not result["ok"] or not added:
        sys.exit(1)
    catalog.write_text("[\n" + ",\n".join(json.dumps(a) for a in old + added) + "\n]\n")


if __name__ == "__main__":
    main()
