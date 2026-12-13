#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
PYTHON=".venv/bin/python"

if ! "$PYTHON" -c "import uvicorn" >/dev/null 2>&1; then
  echo "Installing JARVIS dependencies…"
  "$PYTHON" -m pip install --upgrade pip
  "$PYTHON" -m pip install -r requirements.txt
fi

mkdir -p .jarvis

if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
  if ! bash scripts/start_desktop.sh; then
    echo "Cloud desktop could not start; continuing with the headless browser fallback."
  fi
else
  echo "Docker Compose is unavailable; starting JARVIS with the headless browser option."
fi

if [ -f .jarvis/dashboard.pid ] && kill -0 "$(cat .jarvis/dashboard.pid)" 2>/dev/null; then
  echo "JARVIS dashboard is already running (PID $(cat .jarvis/dashboard.pid))."
else
  nohup "$PYTHON" -m uvicorn dashboard.app:app --host 0.0.0.0 --port 8000 \
    > .jarvis/dashboard.log 2>&1 &
  echo "$!" > .jarvis/dashboard.pid
  echo "Starting JARVIS dashboard…"
fi

for _ in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8000/health >/dev/null 2>&1; then
    echo "JARVIS CORE is online. Open the private forwarded port 8000."
    exit 0
  fi
  sleep 1
done

echo "Dashboard did not become healthy. Recent log output:" >&2
tail -n 60 .jarvis/dashboard.log >&2 || true
exit 1
