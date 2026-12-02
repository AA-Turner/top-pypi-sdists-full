"""Python utilities around evergreen expansions."""

import os
import platform
import importlib.metadata
import mimetypes
from functools import cache
from pathlib import Path
from typing import Any, Optional
import re

import requests
import yaml

GITHUB_API_URL = "https://api.github.com"
GITHUB_UPLOADS_URL = "https://uploads.github.com"
GITHUB_REPO = "10gen/db-contrib-tool"


@cache
def get_expansions() -> dict:
    current_path = Path(__file__).resolve()
    evergreen_workdir = current_path.parents[2]
    expansions_file = os.path.join(evergreen_workdir, "expansions.yml")
    if not os.path.exists(expansions_file):
        print(f"expansions file not found at {expansions_file}")
        return None

    with open(expansions_file, "r") as file:
        return yaml.safe_load(file)


def get_expansion(key: str, default: Any = None) -> Any:
    expansions = get_expansions()
    if expansions is None:
        return default
    return expansions.get(key, default)


def get_current_version() -> str:
    version = importlib.metadata.version("db-contrib-tool")
    return f"v{version}"


def is_patch() -> bool:
    return get_expansion("is_patch")


def get_github_headers() -> dict:
    github_token = get_expansion("github_token", "")
    assert len(github_token) > 0, f"Github token length was {len(github_token)}"
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {github_token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def get_github_release() -> Optional[dict]:
    # Returns the GitHub release for the current version, or None if it does not exist.
    headers = get_github_headers()

    # GitHub returns 404 both for a missing release and for a repo the token cannot
    # see, so confirm repo access first; otherwise a bad token looks like "no release".
    repo_response = requests.get(
        f"{GITHUB_API_URL}/repos/{GITHUB_REPO}", headers=headers, timeout=30
    )
    repo_response.raise_for_status()

    response = requests.get(
        f"{GITHUB_API_URL}/repos/{GITHUB_REPO}/releases/tags/{get_current_version()}",
        headers=headers,
        timeout=30,
    )
    if response.status_code == requests.codes.not_found:
        return None
    response.raise_for_status()
    return response.json()


def create_github_release() -> dict:
    # Equivalent to PyGithub's create_git_tag_and_release: tag the revision, then
    # create the release pointing at that tag.
    version = get_current_version()
    revision = get_expansion("revision")
    headers = get_github_headers()

    tag_response = requests.post(
        f"{GITHUB_API_URL}/repos/{GITHUB_REPO}/git/tags",
        headers=headers,
        json={
            "tag": version,
            "message": f"Release {version}",
            "object": revision,
            "type": "commit",
        },
        timeout=30,
    )
    tag_response.raise_for_status()

    ref_response = requests.post(
        f"{GITHUB_API_URL}/repos/{GITHUB_REPO}/git/refs",
        headers=headers,
        json={"ref": f"refs/tags/{version}", "sha": tag_response.json()["sha"]},
        timeout=30,
    )
    ref_response.raise_for_status()

    release_response = requests.post(
        f"{GITHUB_API_URL}/repos/{GITHUB_REPO}/releases",
        headers=headers,
        json={
            "tag_name": version,
            "name": version,
            "body": f"Release {version}",
        },
        timeout=30,
    )
    release_response.raise_for_status()
    return release_response.json()


def get_github_release_asset_names(release: dict) -> list:
    return [asset["name"] for asset in release.get("assets", [])]


def upload_github_release_asset(release: dict, asset_path: str) -> dict:
    name = Path(asset_path).name
    content_type = mimetypes.guess_type(name)[0] or "application/octet-stream"
    with open(asset_path, "rb") as asset_file:
        response = requests.post(
            f"{GITHUB_UPLOADS_URL}/repos/{GITHUB_REPO}/releases/{release['id']}/assets",
            headers={**get_github_headers(), "Content-Type": content_type},
            params={"name": name},
            data=asset_file,
            timeout=600,
        )
    response.raise_for_status()
    return response.json()


def get_arch():
    machine = platform.machine().lower()
    if machine == "aarch64":
        machine = "arm64"

    if machine == "amd64" or machine == "x86_64":
        machine = "x64"
    return machine


def create_binary_name():
    operating_system = platform.system().lower()
    machine = get_arch()
    version = get_current_version()

    # On ppc64le RHEL, pyinstaller builds are not forward compatible (At least not from RHEL 8 -> 9),
    # so we need to create and name each binary with the exact OS.
    if machine == "ppc64le":
        # Get the major version from the release string
        # like '4.18.0-513.5.1.el8_9.ppc64le' -> major release 8
        major_version = re.findall("el(\d+)", os.uname().release)
        assert len(major_version) == 1
        operating_system = f"rhel{major_version[0]}"

    name = f"db-contrib-tool_{version}_{operating_system}_{machine}"
    if operating_system == "windows":
        name = f"{name}.exe"

    return name
