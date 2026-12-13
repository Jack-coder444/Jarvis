#!/usr/bin/env bash
set -euo pipefail

: "${VNC_PASSWORD:?Set VNC_PASSWORD to an eight-character random password}"
if [ "${#VNC_PASSWORD}" -lt 8 ]; then
  echo "VNC_PASSWORD must be at least eight characters." >&2
  exit 1
fi

mkdir -p /config/chromium
export DISPLAY=:1

Xvfb :1 -screen 0 1440x900x24 -ac +extension GLX +render -noreset &
XVFB_PID=$!
cleanup() {
  kill "$XVFB_PID" 2>/dev/null || true
}
trap cleanup EXIT
sleep 2

dbus-launch --exit-with-session startxfce4 &
x11vnc -storepasswd "$VNC_PASSWORD" /config/vnc.pass >/dev/null
chmod 600 /config/vnc.pass
x11vnc -display :1 -rfbport 5901 -forever -shared -rfbauth /config/vnc.pass -localhost &
websockify --web=/usr/share/novnc/ 6080 127.0.0.1:5901 &
chromium --no-sandbox --disable-dev-shm-usage --remote-debugging-address=0.0.0.0 \
  --remote-debugging-port=9222 --user-data-dir=/config/chromium \
  --no-first-run --no-default-browser-check --start-maximized about:blank &
wait -n
