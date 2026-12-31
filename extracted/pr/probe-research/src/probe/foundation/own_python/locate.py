"""Where another Python finds `probe`: it is asked, since only it knows what its start does to its path."""

from __future__ import annotations

import functools
import os
import re

#: Between marks: a Python may greet at its start or its end (a cluster's `sitecustomize`).
LOCATE_PACKAGE = ("import importlib.util, os; found = importlib.util.find_spec('probe'); "
                  "print('<probe-in>%s</probe-in>' "
                  "% (os.path.dirname(os.path.dirname(found.origin)) if found and found.origin else ''))")
_LOCATED = re.compile(r"<probe-in>(.*?)</probe-in>", re.DOTALL)
LOCATE_WAIT_S = 20.0


def find_isolated_package_dir(python: str) -> str | None:
    """The folder `python` finds `probe` in under `-I`, as the service runs it: "" none, None it did not say."""
    return _ask_package_dir(python, "-I")


def find_installed_package_dir(python: str) -> str | None:
    """`find_isolated_package_dir`, a `--user` one too (`-E` hides PYTHONPATH alone)."""
    return _ask_package_dir(python, "-E")


@functools.lru_cache(maxsize=None)
def _ask_package_dir(python: str, flag: str) -> str | None:
    import subprocess

    env = {name: value for name, value in os.environ.items() if name != "PYTHONPATH"}  # neither flag reads it
    try:
        done = subprocess.run([python, flag, "-c", LOCATE_PACKAGE], cwd=os.sep, env=env,  # noqa: S603 -- our own Python
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=LOCATE_WAIT_S)
    except (OSError, subprocess.SubprocessError):
        return None
    said = _LOCATED.search(done.stdout)
    return said.group(1) if said and done.returncode == 0 else None
