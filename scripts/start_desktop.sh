#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v docker >/dev/null 2>&1 || ! docker compose version >/dev/null 2>&1; then
  echo "Docker Engine and Docker Compose are required in this Codespace." >&2
  exit 1
fi

if ! grep -q '^JARVIS_DESKTOP_PASSWORD=' .env 2>/dev/null; then
  if ! command -v openssl >/dev/null 2>&1; then
    echo "OpenSSL is required to generate a private desktop password." >&2
    exit 1
  fi
  password="$(openssl rand -base64 16 | tr -dc 'A-Za-z0-9' | cut -c1-8)"
  touch .env
  chmod 600 .env
  printf '\nJARVIS_DESKTOP_PASSWORD=%s\n' "$password" >> .env
  echo "Generated a desktop password and saved it in the ignored .env file."
  echo "Desktop password: $password"
  echo "Save it somewhere private; do not paste it into chat."
fi

if ! grep -q '^JARVIS_BROWSER_CDP_URL=' .env 2>/dev/null; then
  printf '\nJARVIS_BROWSER_CDP_URL=http://127.0.0.1:9222\n' >> .env
  chmod 600 .env
fi

docker compose up -d --build
echo "JARVIS cloud desktop started. Open the private forwarded port 6080."
echo "The browser debugging port 9222 is bound to localhost only."
