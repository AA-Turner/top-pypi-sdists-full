"""Calibrate a model on a GPU and write its calibration bundle."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> None:
    # Not calibrations/: every file there must have a row in its README.
    out = Path.cwd() / "qwen3.5-0.8b_demo.json"

    cmd = [
        sys.executable,
        "-m",
        "tkv.auto_calibrate",
        "--model",
        "Qwen/Qwen3.5-0.8B",
        "--output",
        str(out),
    ]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print(f"\nWrote calibration bundle to {out}")
    print("Use it by setting TKV_CALIBRATION_FILE=<path> on the server.")


if __name__ == "__main__":
    main()
