"""Run native metrics and error-envelope regressions with Bazel's hermetic Python standard library."""

import os
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    subprocess.run(
        [
            str(Path(__file__).with_name("metrics_test_binary").resolve(strict=True)),
            "metrics::tests",
            "python_bridge::envelope_tests",
        ],
        env={**os.environ, "PYTHONHOME": sys.base_prefix},
        check=True,
    )
