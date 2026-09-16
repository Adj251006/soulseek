#!/usr/bin/env bash
# SoulSeek — one-command setup. Run from the project root:  bash setup.sh
set -e

cd "$(dirname "$0")"
echo "=== SoulSeek setup ==="

# ---- python -----------------------------------------------------------
if [ ! -d ".venv" ]; then
  echo "> creating virtual environment"
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
echo "> installing python dependencies"
pip install --quiet --upgrade pip
pip install --quiet -r backend/requirements.txt

[ -f .env ] || cp .env.example .env

# ---- data pipeline ----------------------------------------------------
MODE="${1:---online}"
if [ "$MODE" = "--offline" ]; then
  echo "> building the database offline (synthesised demo audio, no network)"
  python scripts/run_pipeline.py --offline
else
  echo "> building the database (LRCLIB lyrics + iTunes previews, no API keys needed)"
  python scripts/run_pipeline.py
fi

# ---- frontend ---------------------------------------------------------
echo "> building the frontend"
cd frontend
npm install --no-audit --no-fund
npm run build
cd ..

cat <<'MSG'

===========================================================
  SoulSeek is ready.

  Start it with:
      source .venv/bin/activate
      python backend/main.py

  Then open:  http://127.0.0.1:8000
===========================================================
MSG
