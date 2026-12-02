"""Shared helpers for building :class:`flyte.Image` layers from this repo.

Right now there's exactly one helper — :func:`with_local_flyteplugins_union`
— but the module is named generically because the pattern (find a wheel
in the local repo's ``dist/`` and bake it via :class:`PythonWheels`) is
likely to recur for any future Image factory we ship from this package.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from flyte._image import Image, PythonWheels


def local_dist_folder() -> Optional[Path]:
    """Locate the repo's ``dist/`` directory by walking up from this file
    until THIS package's ``pyproject.toml`` is found — the file must name
    ``flyteplugins-union`` as its project. A pod often runs task code from
    a directory tree carrying some unrelated project's ``pyproject.toml``;
    matching any pyproject would send callers hunting for wheels inside the
    pod and fail the task with a misleading "no wheel found" error.

    Returns ``None`` from a pip-installed copy where no such pyproject
    exists in any parent — callers should treat that as "nothing to bake
    in, we're already running from the installed wheel".
    """
    here = Path(__file__).resolve()
    for parent in here.parents:
        pyproject = parent / "pyproject.toml"
        if not pyproject.exists():
            continue
        try:
            text = pyproject.read_text(encoding="utf-8")
        except OSError:
            continue
        if re.search(r'(?m)^\s*name\s*=\s*"flyteplugins-union"', text):
            return parent / "dist"
    return None


# PEP 425 platform-tag substrings we consider "pod-compatible" (i.e. a
# Linux pod can pip-install the wheel). manylinux/musllinux tags both
# include "linux" so a single substring check covers both. The
# untagged pure-Python wheel ("py3-none-any") is *not* pod-compatible
# for our purposes — it pip-installs but ships no juicefs binary.
_POD_PLATFORM_HINT = "linux"


def with_local_flyteplugins_union(img: Image, *, pod_platform_hint: str = _POD_PLATFORM_HINT) -> Image:
    """Layer the locally-built ``flyteplugins-union`` wheel onto ``img``.

    Walks up from this module to find the repo's ``pyproject.toml`` and
    looks in ``dist/`` for a wheel whose platform tag contains
    ``pod_platform_hint`` (default ``"linux"`` — pod runtimes). Pure
    ``py3-none-any`` wheels and dev-machine wheels (``macosx_*``,
    ``win_amd64``) are explicitly rejected because:

    * Pip won't install a macOS/Windows wheel into a Linux pod (tag
      mismatch).
    * The pure wheel pip-installs everywhere but ships no juicefs
      binary, so the volume code fails at first ``mount()`` with
      ``'juicefs' not found``.

    When the surrounding module is *not* in a source checkout (e.g. a
    pip-installed copy inside the runtime container), returns ``img``
    unchanged: the wheel was already baked in at build time on the driver
    and the task pod is now running from it.

    Mirrors the ergonomic of ``flyte.Image.with_local_v2()`` in flyte-sdk.
    """
    dist = local_dist_folder()
    if dist is None:
        return img

    all_wheels = sorted(dist.glob("flyteplugins_union*.whl"))
    if not all_wheels:
        raise RuntimeError(
            f"No flyteplugins_union*.whl found in {dist}. "
            f"Build a pod-compatible wheel first: `make dist-bundled PLATFORM=linux-amd64` "
            f"(or linux-arm64 for ARM nodes)."
        )

    matching = [w for w in all_wheels if pod_platform_hint in w.name]
    if not matching:
        present = ", ".join(w.name for w in all_wheels)
        raise RuntimeError(
            f"Found wheels in {dist} but none target a {pod_platform_hint!r} "
            f"pod runtime. Present: {present}. Pod pip won't install macOS / Windows / "
            f"pure-Python wheels (no juicefs bundled). Build one with: "
            f"`make dist-bundled PLATFORM=linux-amd64` (or linux-arm64)."
        )

    return img.clone(addl_layer=PythonWheels(wheel_dir=dist, package_name="flyteplugins_union"))
