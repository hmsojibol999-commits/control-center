#!/usr/bin/env bash
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
W=$(mktemp -d); cp "$SRC"/scene.html "$SRC"/make.mjs "$W"; cd "$W"
command -v ffmpeg >/dev/null || (sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg)
pip install -q kokoro-onnx soundfile
npm i -g --silent hyperframes
hyperframes --version
hyperframes browser ensure
node make.mjs
hyperframes render --output out.mp4 --fps 30 --quality standard
ffprobe -v error -show_entries format=duration,size -of compact out.mp4
ffmpeg -v error -i out.mp4 -af volumedetect -vn -f null - 2>&1 | grep volume || true
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 out.mp4)
ffmpeg -v error -y -i out.mp4 -vf "fps=10/$D,scale=270:-1,tile=5x2" -frames:v 1 "${CLAUDE_OUT:-$W}/sheet.jpg"
cp out.mp4 "$SRC/out.mp4"
