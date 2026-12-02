import os
from pathlib import Path
import sys

current_path = Path(__file__).resolve()
root_path = str(current_path.parents[1])
sys.path.append(root_path)

import scripts.evergreen_util as util  # noqa: E402


def main():
    if util.is_patch():
        return

    release = util.get_github_release()
    if not release:
        raise RuntimeError("Release was not found, it should have already been created.")

    binary_name = util.create_binary_name()
    archive_name = f"{binary_name}.gz"

    if not os.path.exists(archive_name):
        raise RuntimeError(f"db-contrib-tool binary archive was expected at {archive_name}")

    if archive_name in util.get_github_release_asset_names(release):
        print(f"Release asset already existed for {archive_name}")
        return

    asset = util.upload_github_release_asset(release, archive_name)
    print(f"Created release asset at: {asset['browser_download_url']}")


if __name__ == "__main__":
    main()
