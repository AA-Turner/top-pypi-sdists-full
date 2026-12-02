import gzip
import os
from pathlib import Path
import subprocess
import sys
import platform

current_path = Path(__file__).resolve()
root_path = str(current_path.parents[1])
sys.path.append(root_path)

import scripts.evergreen_util as util  # noqa: E402


def main():
    operating_system = platform.system().lower()

    binary_path = os.path.join(root_path, "dist", "db-contrib-tool")
    if operating_system == "windows":
        binary_path = f"{binary_path}.exe"

    if not os.path.exists(binary_path):
        raise RuntimeError(f"db-contrib-tool binary was expected at {binary_path}")

    print("Running db-contrib-tool --help as a sanity check")
    subprocess.run([binary_path, "--help"], stdout=sys.stdout, stderr=sys.stderr, check=True)

    binary_name = util.create_binary_name()

    os.rename(binary_path, binary_name)
    with open(binary_name, "rb") as f_in:
        with gzip.open(f"{binary_name}.gz", "wb") as f_out:
            f_out.writelines(f_in)


if __name__ == "__main__":
    main()
