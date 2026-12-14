#!/usr/bin/env python3
"""Subtitle lines from a transcript (project video-editor-engine, task 7).

Usage: subs_from_transcript.py TRANSCRIPT.json SRC_KEY [--max-words 4] [--max-secs 2.6] > lines.json
Groups the word times of media_transcribe.py output into short lines: [{"src":"a","s":1.2,"e":2.9,"text":"..."}].
Put the list into the plan as subs.lines. For Bangla: keep s/e, let Claude rewrite 'text' into Bangla script
(Whisper gives Devanagari letters for Bangla speech). Times are SOURCE seconds; edit_run.py maps them through the cuts.
"""
import argparse
import json
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("transcript")
    ap.add_argument("src")
    ap.add_argument("--max-words", type=int, default=4)
    ap.add_argument("--max-secs", type=float, default=2.6)
    ap.add_argument("--gap", type=float, default=0.5, help="a pause longer than this starts a new line")
    args = ap.parse_args()
    data = json.load(open(args.transcript, encoding="utf-8"))
    words = [w for seg in data["segments"] for w in seg["words"] if w["w"]]
    lines, cur = [], []

    def flush():
        if cur:
            lines.append({"src": args.src, "s": cur[0]["s"], "e": cur[-1]["e"], "text": " ".join(w["w"] for w in cur)})
            cur.clear()

    for w in words:
        if cur and (len(cur) >= args.max_words or w["e"] - cur[0]["s"] > args.max_secs or w["s"] - cur[-1]["e"] > args.gap):
            flush()
        cur.append(w)
        if w["w"][-1] in ".!?।":
            flush()
    flush()
    json.dump(lines, sys.stdout, ensure_ascii=False)
    print()


if __name__ == "__main__":
    main()
