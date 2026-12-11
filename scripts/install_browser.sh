#!/usr/bin/env bash
set -euo pipefail

echo "Installing JARVIS Python dependencies..."
python -m pip install -r requirements.txt

echo "Installing Chromium and its system dependencies for Playwright..."
python -m playwright install --with-deps chromium

echo
echo "Cloud browser setup complete. Restart the JARVIS dashboard."
