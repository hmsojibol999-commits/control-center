#!/usr/bin/env python3
"""User media stored as DRAFT release assets (project video-editor-engine, task 2).

Usage:
  media_fetch.py list                 media drafts: id, files, age in days
  media_fetch.py get MEDIA_ID DIR     download every file of that draft into DIR
  media_fetch.py delete MEDIA_ID      delete that draft (do this when the edit is finished)
  media_fetch.py prune DAYS           delete media drafts older than DAYS days
Needs GH_TOKEN with contents: write (a read-only token cannot see drafts: tested 2026-12-13) and GITHUB_REPOSITORY.
Only draft releases whose tag starts with 'media-' are ever touched.
"""
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = os.environ.get("GITHUB_REPOSITORY", "hmsojibol999-commits/video_generator")
TOKEN = os.environ.get("GH_TOKEN", "")
API = "https://api.github.com"


def curl(args, accept="application/vnd.github+json"):
    if not TOKEN:
        sys.exit("GH_TOKEN is not set")
    cmd = ["curl", "-fsSL", "-H", f"Authorization: Bearer {TOKEN}", "-H", f"Accept: {accept}"] + args
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode:
        sys.exit("GitHub request failed: " + r.stderr.decode(errors="replace")[:200])
    return r.stdout


def media_drafts():
    found, page = [], 1
    while True:
        batch = json.loads(curl([f"{API}/repos/{REPO}/releases?per_page=100&page={page}"]))
        found += [r for r in batch if r.get("draft") and str(r.get("tag_name", "")).startswith("media-")]
        if len(batch) < 100:
            return found
        page += 1


def age_days(release):
    made = datetime.datetime.fromisoformat(release["created_at"].replace("Z", "+00:00"))
    return (datetime.datetime.now(datetime.timezone.utc) - made).total_seconds() / 86400


def find(media_id):
    if not re.fullmatch(r"media-[0-9a-f-]{4,40}", media_id):
        sys.exit("bad media id")
    for release in media_drafts():
        if release["tag_name"] == media_id:
            return release
    sys.exit(f"no draft {media_id} (deleted? wrong id?)")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "list":
        drafts = media_drafts()
        for r in drafts:
            files = ", ".join(f"{a['name']} ({a['size'] / 1e6:.1f} MB)" for a in r["assets"])
            print(f"{r['tag_name']}: {files or 'no files'}; {age_days(r):.1f} days old")
        if not drafts:
            print("no media drafts")
    elif cmd == "get" and len(sys.argv) == 4:
        release, out = find(sys.argv[2]), Path(sys.argv[3])
        out.mkdir(parents=True, exist_ok=True)
        for asset in release["assets"]:
            name = Path(asset["name"]).name
            curl(["-o", str(out / name), f"{API}/repos/{REPO}/releases/assets/{asset['id']}"], accept="application/octet-stream")
            print(f"got {name} ({(out / name).stat().st_size} bytes)")
        if not release["assets"]:
            sys.exit("the draft has no files")
    elif cmd == "delete" and len(sys.argv) == 3:
        release = find(sys.argv[2])
        curl(["-X", "DELETE", f"{API}/repos/{REPO}/releases/{release['id']}"])
        print(f"deleted {release['tag_name']}")
    elif cmd == "prune" and len(sys.argv) == 3:
        limit, count = float(sys.argv[2]), 0
        for r in media_drafts():
            if age_days(r) > limit:
                curl(["-X", "DELETE", f"{API}/repos/{REPO}/releases/{r['id']}"])
                count += 1
        print(f"pruned {count} drafts older than {limit} days")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
