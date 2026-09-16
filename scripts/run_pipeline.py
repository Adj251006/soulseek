#!/usr/bin/env python3
"""Run the whole preprocessing pipeline in order.

    python scripts/run_pipeline.py              # online: iTunes + LRCLIB
    python scripts/run_pipeline.py --offline    # no network: synthesised audio
    python scripts/run_pipeline.py --force      # redo every step
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


def run(name: str, extra: list[str]) -> None:
    cmd = [sys.executable, str(SCRIPTS / name), *extra]
    result = subprocess.run(cmd, cwd=str(SCRIPTS))
    if result.returncode != 0:
        raise SystemExit(f"\n{name} failed (exit {result.returncode})")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true",
                    help="skip the network steps and synthesise demo audio instead")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()

    f = ["--force"] if args.force else []
    lim = ["--limit", str(args.limit)] if args.limit else []

    run("import_songs.py", [])
    if not args.offline:
        run("fetch_previews.py", f + lim)
        run("fetch_lyrics.py", f + lim)
    run("make_demo_audio.py", f)          # fills any gaps with synthesised audio
    run("analyze_audio.py", f)
    run("analyze_lyrics.py", f)
    run("generate_embeddings.py", f)
    run("generate_clap_embeddings.py", f)
    run("build_database.py", [])
    print("\n\033[1mPipeline complete.\033[0m")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
