"""Sound asset catalog: audio fields and search on top of asset_manifest (licence, source, hash checks).

A catalog is a JSON list. Each sound has the manifest fields (name = id, source, license, attribution,
fallback = synth sfx name, file, sha256) plus: category, desc, tags, use_cases (lists of text),
duration (s), rate (Hz), channels (1|2), lufs, peak_db (dBFS), transient_s (hit time from file start).
The catalog holds metadata only: licensed audio files stay in private storage, never in this repo.

validate(items, base) -> {"ok", "errors", "warnings"}; search(items, category, tags) -> best first.
CLI: python scripts/sound_catalog.py catalog.json
"""
import json
import os
import sys

import asset_manifest

CATEGORIES = ("music", "atmosphere", "foley", "ui", "impact", "transition")


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def validate(items, base="."):
    if not isinstance(items, list) or not items or not all(isinstance(a, dict) for a in items):
        return {"ok": False, "errors": ["catalog must be a non-empty list of objects"], "warnings": []}
    # a private file is not in the repo checkout, so the file check only runs where the file exists
    seen = [dict(a, file=None) if a.get("file") and not os.path.exists(os.path.join(base, str(a["file"]))) else a
            for a in items]
    res = asset_manifest.validate(seen, base)
    errors, warnings = list(res["errors"]), list(res["warnings"])
    for i, a in enumerate(items):
        tag = a.get("name") or f"#{i}"
        if a.get("category") not in CATEGORIES:
            errors.append(f"{tag}: category must be one of {', '.join(CATEGORIES)}")
        if not str(a.get("desc") or "").strip():
            errors.append(f"{tag}: desc missing")
        for key in ("tags", "use_cases"):
            v = a.get(key)
            if not isinstance(v, list) or not v or not all(isinstance(x, str) and x for x in v):
                errors.append(f"{tag}: {key} must be a non-empty list of text")
        d, t = a.get("duration"), a.get("transient_s")
        if not _num(d) or d <= 0:
            errors.append(f"{tag}: duration must be above 0")
        elif not _num(t) or not 0 <= t <= d:
            errors.append(f"{tag}: transient_s must be inside the duration")
        if not _num(a.get("rate")) or a["rate"] < 22050:
            errors.append(f"{tag}: rate must be 22050 or more")
        if a.get("channels") not in (1, 2):
            errors.append(f"{tag}: channels must be 1 or 2")
        if not _num(a.get("lufs")):
            errors.append(f"{tag}: lufs missing")
        if not _num(a.get("peak_db")) or a["peak_db"] > 0:
            errors.append(f"{tag}: peak_db must be 0 or below")
    return {"ok": not errors, "errors": errors, "warnings": warnings}


def search(items, category=None, tags=()):
    """Sounds of the category, most shared tags first. With tags given, sounds sharing none are left out."""
    want = {t.lower() for t in tags}
    scored = []
    for a in items:
        if category and a.get("category") != category:
            continue
        hit = len(want & {t.lower() for t in a.get("tags", [])})
        if want and not hit:
            continue
        scored.append((-hit, str(a.get("name")), a))
    return [a for _, _, a in sorted(scored, key=lambda s: s[:2])]


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as handle:
        result = validate(json.load(handle), os.path.dirname(os.path.abspath(sys.argv[1])))
    print(json.dumps(result, indent=1))
    sys.exit(0 if result["ok"] else 1)
