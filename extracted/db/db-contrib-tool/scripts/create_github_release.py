from pathlib import Path
import sys

current_path = Path(__file__).resolve()
sys.path.append(str(current_path.parents[1]))

import scripts.evergreen_util as util  # noqa: E402


def main():
    if util.is_patch():
        return

    if util.get_github_release():
        print("Github release for the current version is already made, skipping.")
        return

    release = util.create_github_release()
    print(f"Created release at: {release['html_url']}")


if __name__ == "__main__":
    main()
