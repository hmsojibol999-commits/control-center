#!/usr/bin/env bash
# Temporary staging on a GitHub runner: Mongo (docker) + one web app with fake secrets.
# Usage: staging.sh APP_DIR "START COMMAND" [PORT]
# Env: HEALTH (path, default /health), PUBLIC=yes (public tunnel, ask the user first), MINUTES (public hold, max 50).
# Warning: with PUBLIC=yes the URL is printed in the Actions log (world readable in a public repo).
set -euo pipefail

APP_DIR=${1:?app dir}
START=${2:?start command}
PORT=${3:-8000}
HEALTH=${HEALTH:-/health}
PUBLIC=${PUBLIC:-no}
MINUTES=${MINUTES:-30}
[ "$MINUTES" -le 50 ] || MINUTES=50
LOG=$(mktemp)
APP_PID=""
TUN_PID=""

cleanup() {
  [ -z "$TUN_PID" ] || kill "$TUN_PID" 2>/dev/null || true
  [ -z "$APP_PID" ] || kill -- "-$APP_PID" 2>/dev/null || true
  docker rm -f staging-mongo >/dev/null 2>&1 || true
}
trap cleanup EXIT

docker run -d --name staging-mongo -p 127.0.0.1:27017:27017 mongo:7 >/dev/null
for i in $(seq 1 60); do
  docker exec staging-mongo mongosh --quiet --eval 'db.runCommand({ping:1}).ok' >/dev/null 2>&1 && break
  [ "$i" -lt 60 ] || { echo 'FAIL: mongo not ready'; exit 1; }
  sleep 1
done
echo 'mongo ready'

fake() { head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n'; }
URL=mongodb://127.0.0.1:27017/staging
cd "$APP_DIR"
# env -i: the app gets no runner token or repo secret.
setsid env -i PATH="$PATH" HOME="$HOME" PORT="$PORT" APP_ENV=staging \
  MONGO_URL="$URL" MONGODB_URI="$URL" MONGODB_URL="$URL" \
  SECRET_KEY="$(fake)" JWT_SECRET="$(fake)" TELEGRAM_BOT_TOKEN=000000:fake-staging-token \
  bash -c "$START" >"$LOG" 2>&1 &
APP_PID=$!

for i in $(seq 1 90); do
  curl -fsS "http://127.0.0.1:$PORT$HEALTH" >/dev/null 2>&1 && break
  if ! kill -0 "$APP_PID" 2>/dev/null || [ "$i" -ge 90 ]; then
    echo 'FAIL: app not healthy'; tail -n 60 "$LOG"; exit 1
  fi
  sleep 1
done
echo "PASS: app healthy on port $PORT$HEALTH"
curl -fsS "http://127.0.0.1:$PORT$HEALTH"; echo

if [ "$PUBLIC" != yes ]; then
  echo 'local only (no public URL)'
  exit 0
fi

CF=$(mktemp)
curl -fsSL -o "$CF" https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
chmod +x "$CF"
TLOG=$(mktemp)
"$CF" tunnel --url "http://127.0.0.1:$PORT" >"$TLOG" 2>&1 &
TUN_PID=$!
for i in $(seq 1 30); do
  LINK=$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' "$TLOG" | head -n1 || true)
  [ -n "$LINK" ] && break
  sleep 1
done
[ -n "${LINK:-}" ] || { echo 'FAIL: no tunnel URL'; tail -n 30 "$TLOG"; exit 1; }
echo "PUBLIC URL: $LINK (closes in $MINUTES min)"
sleep $((MINUTES * 60))
