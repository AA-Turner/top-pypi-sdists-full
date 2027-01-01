"""
trade — trading dashboard CLI entry point.

Generates an interactive HTML dashboard at:
  agent/runtime/tracks/trading/visualizer/dashboard.html

Usage:
  trade              # generate dashboard, print output path
  trade --open       # generate and open in default browser (macOS/Linux)
  trade --path       # print output path only (no generation)

This is reflection's trading application CLI.
NOT a reflect subcommand — this is its own entry point.
"""

from __future__ import annotations

import sys
from pathlib import Path

from agent.lib.trade.viz import OUTPUT_PATH


def main() -> None:
    args = sys.argv[1:]

    if "--path" in args:
        print(OUTPUT_PATH)
        return

    if "--help" in args or "-h" in args:
        print(__doc__.strip())
        return

    print("Fetching data…", flush=True)
    try:
        from agent.lib.trade.data import full_snapshot
        from agent.lib.trade.viz import render

        snap = full_snapshot()
        out = render(snap)
        print(f"Dashboard written: {out}")
        print(f"Open with: open {out}")

        if "--open" in args:
            import subprocess
            opener = "open" if sys.platform == "darwin" else "xdg-open"
            subprocess.Popen([opener, str(out)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    except Exception as e:
        print(f"Error generating dashboard: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
