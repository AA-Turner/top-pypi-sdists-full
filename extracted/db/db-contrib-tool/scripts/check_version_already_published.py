import json
from pathlib import Path
import sys

import requests
from retry import retry


current_path = Path(__file__).resolve()
sys.path.append(str(current_path.parents[1]))

import scripts.evergreen_util as util  # noqa: E402

api_url = "https://pypi.org/pypi/db-contrib-tool/json"


@retry(tries=3, delay=3)
def is_version_published() -> int:
    response = requests.get(api_url)
    if not response.ok:
        raise RuntimeError("Error getting versions from pypi")

    text = json.loads(response.text)
    versions = text["releases"]
    # remove the leading 'v' from the version
    current_version = util.get_current_version()[1:]
    if current_version in versions:
        return 1
    return 0


def main() -> int:
    try:
        return is_version_published()
    except Exception as e:
        print(e)
        print("Internal error while trying to see if version is already published in pypi.")
        return 2


if __name__ == "__main__":
    sys.exit(main())
