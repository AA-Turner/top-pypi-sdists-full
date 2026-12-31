"""Is this process's `probe` one that `-I` hides, and where is it?"""

from __future__ import annotations

import os
import site
import sys
from pathlib import Path
from typing import NamedTuple

from probe.foundation.own_python.locate import find_isolated_package_dir
from probe.foundation.service_api import start


class HiddenInstall(NamedTuple):
    """A `probe` that `-I` hides."""

    package_dir: str  # the folder holding it
    user_base: str | None  # `pip install --user`'s; None: PYTHONPATH names its folder


def find_hidden_install() -> HiddenInstall | None:
    package_dir = start.get_package_dir()
    if package_dir is None or any(is_same_folder(package_dir, folder) for folder in site.getsitepackages()):
        return None
    user_site = site.getusersitepackages()
    if user_site and is_same_folder(package_dir, user_site):
        return HiddenInstall(package_dir, site.getuserbase())
    if any(is_same_folder(package_dir, folder) for folder in get_pythonpath()):
        return None if _is_linked_here(package_dir) else HiddenInstall(package_dir, None)
    if user_site and site.ENABLE_USER_SITE and _is_named_by_path_file(user_site, package_dir):
        return HiddenInstall(package_dir, site.getuserbase())
    return None


def _is_linked_here(package_dir: str) -> bool:
    """Is it this environment's editable install too, the `probe` that `-I` finds? Another one may come before it."""
    return (any(_is_named_by_path_file(folder, package_dir) for folder in site.getsitepackages())
            and is_same_folder(find_isolated_package_dir(sys.executable), package_dir))


def get_pythonpath() -> list[str]:
    return [os.path.abspath(name) for name in os.environ.get("PYTHONPATH", "").split(os.pathsep) if name]


def is_same_folder(one: str | None, other: str | None) -> bool:
    return bool(one and other) and os.path.realpath(one) == os.path.realpath(other)


def _is_named_by_path_file(packages: str, package_dir: str) -> bool:
    """`pip install -e`: a `.pth` file in this folder of packages names the checkout, or loads what finds it."""
    for path in Path(packages).glob("[!.]*.pth"):  # Python skips a hidden one (macOS leaves `._x.pth`)
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
        except OSError:
            continue
        for line in filter(None, map(str.strip, lines)):
            if line.startswith("import "):
                if "probe_research" in line:
                    return True
            elif "\0" not in line and is_same_folder(os.path.join(packages, line), package_dir):
                return True
    return False
