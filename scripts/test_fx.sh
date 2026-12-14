#!/usr/bin/env bash
# Test of plan 'fx' (project video-editor-engine, task 12). Runs INSIDE the render image, repo at /w:
#   docker run --rm -v "$PWD":/w -v /tmp/work:/work -v "$CLAUDE_OUT":/out IMAGE bash /w/scripts/test_fx.sh
# Renders the same plan with and without fx; frames outside the fx windows must be identical (PSNR inf).
set -e
cd /w
W=/work/fx; mkdir -p $W
ffmpeg -hide_banner -loglevel error -y -f lavfi -i testsrc2=s=540x960:r=30:d=4 -c:v libx264 -pix_fmt yuv420p $W/base.mp4
cat > $W/plain.json <<'JSON'
{"v":1,"size":[540,960],"fps":30,"media":{"a":"base.mp4"},"clips":[{"src":"a","in":0,"out":4}]}
JSON
cat > $W/fx.json <<'JSON'
{"v":1,"size":[540,960],"fps":30,"media":{"a":"base.mp4"},"clips":[{"src":"a","in":0,"out":4}],
 "fx":[{"type":"punch","at":1.0,"dur":0.5,"power":0.12},{"type":"shake","at":2.0,"dur":0.5,"power":18},{"type":"glitch","at":3.0,"dur":0.5,"power":12}]}
JSON
python scripts/edit_run.py $W/plain.json $W $W/plain.mp4
python scripts/edit_run.py $W/fx.json $W $W/fx.mp4
ffprobe -v error -show_entries stream=width,height,nb_frames -of csv=p=0 $W/fx.mp4
ffmpeg -hide_banner -loglevel error -y -i $W/plain.mp4 -i $W/fx.mp4 -lavfi "psnr=stats_file=$W/psnr.txt" -f null -
for w in 1:31:45 2:61:75 3:91:105; do
  IFS=: read k a b <<< "$w"
  inside=$(awk -v a=$a -v b=$b '{split($1,x,":"); if (x[2]>=a && x[2]<=b && $0 !~ /psnr_avg:inf/) c++} END{print c+0}' $W/psnr.txt)
  echo "fx $k: frames that differ inside window $a-$b: $inside of $((b-a+1))"
done
outside=$(awk '{split($1,x,":"); n=x[2]; if (!((n>=31&&n<=45)||(n>=61&&n<=75)||(n>=91&&n<=105)) && $0 !~ /psnr_avg:inf/) c++} END{print c+0}' $W/psnr.txt)
echo "frames that differ OUTSIDE all windows (must be 0): $outside"
ffmpeg -hide_banner -loglevel error -y -i $W/fx.mp4 -vf "select='eq(n,37)+eq(n,67)+eq(n,97)',scale=270:480,tile=3x1" -frames:v 1 /out/fx_sheet.jpg
