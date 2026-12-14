#!/usr/bin/env python3
"""Runner side of the editing engine (project video-editor-engine). Runs in the render image.

Env: MODE (probe | transcribe | render), MEDIA_ID, JOB_ID (32 hex), PAYLOAD (json), GH_TOKEN, GITHUB_REPOSITORY.
  probe       measure every file of the draft, key frame sheets                       payload: {}
  transcribe  words with times + subtitle lines of one file                          payload: {"file":"clip.mp4","lang":"auto","model":"small","src":"a"}
  render      edit plan -> mp4 (preview = half size and fast)                        payload: {"plan":{...},"preview":true,"name":"edit1"}
All results are put into the PRIVATE draft release MEDIA_ID as result-<JOB_ID>-<name> files; the last one is
result-<JOB_ID>-status.json (its presence means the job finished). Nothing about the media is printed:
the repo and its Actions logs are public.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

MODE = os.environ.get("MODE", "")
MEDIA_ID = os.environ.get("MEDIA_ID", "")
JOB_ID = os.environ.get("JOB_ID", "")
OUT, UP, MEDIA = Path("out"), Path("out/up"), Path("media")
PY = sys.executable


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip()[-400:] or f"{Path(str(cmd[1])).name} failed")
    return r


def stash(src, name):
    target = UP / f"result-{JOB_ID}-{name}"
    shutil.copyfile(src, target)
    return target


def do_probe():
    names = sorted(p for p in MEDIA.iterdir() if p.is_file())
    run([PY, "scripts/media_probe.py", OUT / "probe", *names])
    return [stash(OUT / "probe" / "summary.txt", "summary.txt"), stash(OUT / "probe" / "probe.json", "probe.json")] + \
        [stash(f, f.name) for f in sorted((OUT / "probe").glob("*_frames.jpg"))]


def do_transcribe(payload):
    name = Path(str(payload.get("file", ""))).name
    lang, model, key = str(payload.get("lang", "auto")), str(payload.get("model", "small")), str(payload.get("src", "a"))
    if not (MEDIA / name).is_file():
        raise RuntimeError(f"file {name!r} is not in the draft")
    if not re.fullmatch(r"auto|[a-z]{2,3}", lang) or model not in {"tiny", "base", "small", "medium"} or not re.fullmatch(r"[A-Za-z0-9_]{1,20}", key):
        raise RuntimeError("bad lang, model or src")
    run([PY, "scripts/media_transcribe.py", MEDIA / name, OUT / "tr", "--lang", lang, "--model", model])
    lines = run([PY, "scripts/subs_from_transcript.py", OUT / "tr" / "transcript.json", key]).stdout
    (OUT / "tr" / "lines.json").write_text(lines, encoding="utf-8")
    return [stash(OUT / "tr" / n, n) for n in ("transcript.txt", "lines.json", "transcript.json")]


def do_render(payload):
    plan = payload.get("plan")
    if not isinstance(plan, dict):
        raise RuntimeError("payload.plan must be an object")
    preview = bool(payload.get("preview", True))
    name = re.sub(r"[^A-Za-z0-9_-]", "", str(payload.get("name", "edit")))[:40] or "edit"
    kind = "preview" if preview else "final"
    (OUT / "render").mkdir(parents=True, exist_ok=True)
    plan_file, mp4 = OUT / "plan.json", OUT / "render" / f"{name}-{kind}.mp4"
    plan_file.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    log = run([PY, "scripts/edit_run.py", plan_file, MEDIA, mp4] + (["--preview"] if preview else [])).stdout
    run([PY, "scripts/media_probe.py", OUT / "probe", mp4])
    (OUT / "render" / "log.txt").write_text(log, encoding="utf-8")
    return [stash(mp4, mp4.name), stash(OUT / "render" / "log.txt", f"{name}-{kind}-log.txt"),
            stash(OUT / "probe" / "summary.txt", f"{name}-{kind}-summary.txt")] + \
        [stash(f, f"{name}-{kind}-frames.jpg") for f in (OUT / "probe").glob("*_frames.jpg")]


def main():
    status, files = {"job_id": JOB_ID, "mode": MODE, "media_id": MEDIA_ID, "ok": False}, []
    UP.mkdir(parents=True, exist_ok=True)
    try:
        if not re.fullmatch(r"[a-f0-9]{32}", JOB_ID) or not re.fullmatch(r"media-[0-9a-z-]{4,40}", MEDIA_ID):
            raise RuntimeError("bad job id or media id")
        payload = json.loads(os.environ.get("PAYLOAD") or "{}")
        run([PY, "scripts/media_fetch.py", "get", MEDIA_ID, MEDIA])
        if MODE == "probe":
            files = do_probe()
        elif MODE == "transcribe":
            files = do_transcribe(payload)
        elif MODE == "render":
            files = do_render(payload)
        else:
            raise RuntimeError(f"unknown mode {MODE!r}")
        status["ok"] = True
    except (Exception, SystemExit) as error:
        status["error"] = str(error)[:400]
    status["files"] = [f.name.split(f"result-{JOB_ID}-", 1)[-1] for f in files]
    status_file = UP / f"result-{JOB_ID}-status.json"
    status_file.write_text(json.dumps(status, ensure_ascii=False), encoding="utf-8")
    try:
        run([PY, "scripts/media_fetch.py", "put", MEDIA_ID, *files, status_file])
    except RuntimeError as error:
        sys.exit(f"could not store the results: {error}")
    print(f"edit job {MODE}: {'ok' if status['ok'] else 'failed'}, {len(files)} result files stored in the private draft")
    if not status["ok"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
