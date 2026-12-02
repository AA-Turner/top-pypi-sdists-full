import os
from pathlib import Path
import platform
import subprocess
import sys

current_path = Path(__file__).resolve()
root_path = str(current_path.parents[1])
sys.path.append(root_path)

from db_contrib_tool import pyinstaller  # noqa: E402
import scripts.evergreen_util as util  # noqa: E402


def main():
    operating_system = platform.system().lower()
    machine = util.get_arch()
    # We need to run pyinstaller in an older system with an older version of glibc in it. If
    # pyinstaller is run on a system with a newer glibc it will not work on systems with an
    # older glibc version
    # See: https://github.com/orgs/pyinstaller/discussions/5669
    if operating_system == "linux" and machine in ("arm64, x64"):
        dockerfile = os.path.join("scripts", "pyinstaller-docker", "Dockerfile")
        subprocess.run(
            [
                "docker",
                "build",
                ".",
                "-t",
                "dct-pyinstaller",
                "-f",
                dockerfile,
                "--build-arg",
                f"USER_ID={os.getuid()}",
                "--build-arg",
                f"GROUP_ID={os.getgid()}",
            ],
            check=True,
            stderr=sys.stderr,
            stdout=sys.stdout,
        )
        subprocess.run(
            [
                "docker",
                "run",
                "-v",
                f"{os.curdir}:/src/",
                "-u",
                f"{os.getuid()}:{os.getgid()}",
                "dct-pyinstaller",
            ],
            check=True,
            stderr=sys.stderr,
            stdout=sys.stdout,
        )
    else:
        pyinstaller.install()


if __name__ == "__main__":
    main()
