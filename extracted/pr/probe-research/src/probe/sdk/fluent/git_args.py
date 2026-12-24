"""`probe.init(repo=, commit=, path=)`: where the script's code is in git when its own folder is not (agent feedback
D66). The launcher's twins are `PROBE_GIT_REPO`, `PROBE_GIT_COMMIT` and `PROBE_GIT_PATH`."""

from __future__ import annotations

from typing import Any

from ...foundation.safe_warn import safe_warn
from ..capture.code import SnapshotError
from ..capture.code.hand_set import NamedCode, init_code

GIT_ARGUMENTS = ("repo", "commit", "path")


def apply_git_arguments(kw: dict[str, Any], *, should_raise: bool) -> dict[str, Any]:
    """Take the three out of ``kw`` for the run this init opens (`init_code`), and return them. A wrong one is said and
    ignored, or raised."""
    given = {name: kw.pop(name, None) for name in GIT_ARGUMENTS}
    try:
        init_code.set(NamedCode.parse(**given))
    except SnapshotError as exc:
        if should_raise:
            raise
        init_code.set(None)
        safe_warn.warn(f"probe.init: repo=, commit= and path= were not used: {exc}", stacklevel=4)
    return given
