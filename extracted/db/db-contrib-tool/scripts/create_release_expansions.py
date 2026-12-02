from pathlib import Path
import sys


current_path = Path(__file__).resolve()
root_path = str(current_path.parents[1])
sys.path.append(root_path)

import scripts.evergreen_util as util  # noqa: E402


def main():
    version = util.get_current_version()
    binary_name = util.create_binary_name()
    archive_name = f"{binary_name}.gz"
    with open("release_expansions.yml", "w") as file:
        file.write(f"binary_name: {archive_name}\n")
        file.write(f"binary_version: {version}\n")


if __name__ == "__main__":
    main()
