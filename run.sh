#!/usr/bin/env bash
# Start the SoulSeek server (serves the API and the built frontend).
set -e
cd "$(dirname "$0")"
[ -d .venv ] && source .venv/bin/activate
exec python backend/main.py
