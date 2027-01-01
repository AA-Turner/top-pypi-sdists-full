"""Offline compilation for the driver-only inference image."""

from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def build_image(nvcc, source, destination, flags=()):
    """Build a complete image and replace the installed one only on success.

    Both entry points build the same two instruction sets. No PTX fallback:
    runtime discovery must not select kernels on an untested architecture.
    """
    destination = Path(destination)
    destination.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=destination.parent) as folder:
        temporary = Path(folder) / destination.name
        subprocess.run(
            [
                nvcc,
                "--fatbin",
                *flags,
                "-gencode",
                "arch=compute_89,code=sm_89",
                "-gencode",
                "arch=compute_90a,code=sm_90a",
                "-O3",
                "-std=c++17",
                "-o",
                str(temporary),
                str(source),
            ],
            check=True,
        )
        temporary.replace(destination)
