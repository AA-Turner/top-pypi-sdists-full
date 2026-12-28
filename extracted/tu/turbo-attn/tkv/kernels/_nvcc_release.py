# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""nvcc's release line, for the generations every built kernel is filed under.

Both generations digest it: the torch extension's
(tkv/kernels/_jit_common.py, ``_toolchain_identity``) and the device module's
(tkv/kernels/_devmod.py, ``device_toolchain``). A failed ``nvcc --version``
must never pick a generation of its own: one no real build fills makes every
lookup miss, and a ``TKV_NO_JIT`` boot then refuses kernels it holds as "not
pre-cached". So :func:`resolve` answers, in order:

* no nvcc file: :data:`NO_NVCC`, the generation of a host where nothing
  compiles;
* the probe's line;
* the release recorded beside existing builds, when the stores record
  exactly one;
* one retry with a longer deadline;
* the newest recorded release;
* unknown, and the caller refuses with :func:`refusal`.
"""

from __future__ import annotations

import contextlib
import logging
import os
import re
import subprocess
from collections.abc import Callable

logger = logging.getLogger(__name__)

_RELEASE_RE = re.compile(r"(?:release\s+|cuda_)(\d+)\.(\d+)")


def parse_version(release: str) -> tuple[int, int] | None:
    """Return ``(major, minor)`` parsed from an nvcc release line, or ``None``."""
    m = _RELEASE_RE.search(release or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def supports_split_compile(release: str) -> bool:
    """Whether ``nvcc`` supports ``--split-compile=0`` (CUDA 12.8+)."""
    ver = parse_version(release)
    return ver is not None and ver >= (12, 8)


#: The release line of a host with no nvcc at all, where nothing compiles.
NO_NVCC = "nvcc:none"

#: ``nvcc --version`` deadlines: the first probe, then one retry. A loaded
#: host can take longer than the first to start nvcc at all.
PROBE_TIMEOUTS_S = (30.0, 120.0)


class NvccReleaseUnknown(RuntimeError):
    """nvcc is present but did not say which release it is, and no store records one."""


def probe(nvcc: str, timeout: float) -> tuple[str | None, str]:
    """``(release line, "")``, or ``(None, why the probe failed)``."""
    try:
        proc = subprocess.run(
            [nvcc, "--version"], capture_output=True, text=True, timeout=timeout, check=False
        )
    except subprocess.TimeoutExpired:
        return None, f"timed out after {timeout:.0f} s"
    except (OSError, subprocess.SubprocessError) as exc:
        return None, str(exc) or type(exc).__name__
    out = (proc.stdout or "").strip()
    if proc.returncode != 0:
        tail = (proc.stderr or "").strip()[-200:]
        return None, f"exit {proc.returncode}" + (f": {tail}" if tail else "")
    if not out:
        return None, "empty output"
    return out.splitlines()[-1], ""


def store_roots() -> list[str]:
    """The ``_tkv_gen`` roots builds are filed under: the local cache, the baked root."""
    from tkv.config import tkv_flags
    from tkv.kernels import _jit_common as jc

    roots = []
    with contextlib.suppress(Exception):
        roots.append(os.path.join(jc._ext_root(), "_tkv_gen"))
    baked = tkv_flags().baked_kernel_dir
    if baked:
        roots.append(os.path.join(baked, "_tkv_gen"))
    return roots


def recorded(record_file: str, release_of: Callable[[str, str], str | None]) -> list[str]:
    """Releases recorded beside builds in the stores, newest record first.

    ``release_of(generation, record)`` is the nvcc release line a record
    names, or ``None`` when the record does not count for this process (it
    does not reproduce its generation's name, or it was built for another
    torch). A generation that holds no build does not count either.
    """
    found: list[tuple[float, str]] = []
    for gen_root in store_roots():
        try:
            names = sorted(os.listdir(gen_root))
        except OSError:
            continue
        for name in names:
            path = os.path.join(gen_root, name, record_file)
            try:
                with open(path) as fh:
                    record = fh.read().strip()
                mtime = os.path.getmtime(path)
                holds_build = any(
                    not e.startswith(".") for e in os.listdir(os.path.join(gen_root, name))
                )
            except OSError:
                continue
            release = release_of(name, record) if record and holds_build else None
            if release and release != NO_NVCC:
                found.append((mtime, release))
    out: list[str] = []
    for _, release in sorted(found, reverse=True):
        if release not in out:
            out.append(release)
    return out


def resolve(
    nvcc: str, recorded_releases: Callable[[], list[str]], what: str
) -> tuple[str | None, str]:
    """``(release line, "")``, or ``(None, why it is unknown)``. See the module doc."""
    if not os.path.isfile(nvcc):
        return NO_NVCC, ""
    line, why = probe(nvcc, PROBE_TIMEOUTS_S[0])
    if line is not None:
        return line, ""
    releases = recorded_releases()
    if len(releases) == 1:
        logger.warning(
            "tkv %s: %s --version failed (%s); using the release recorded beside the builds, %r",
            what,
            nvcc,
            why,
            releases[0],
        )
        return releases[0], ""
    line, why_retry = probe(nvcc, PROBE_TIMEOUTS_S[1])
    if line is not None:
        logger.warning(
            "tkv %s: %s --version failed once (%s) and answered on retry", what, nvcc, why
        )
        return line, ""
    reason = f"{why}; retry: {why_retry}"
    if releases:
        logger.warning(
            "tkv %s: %s --version failed (%s); the stores record %s, using the newest",
            what,
            nvcc,
            reason,
            releases,
        )
        return releases[0], ""
    return None, reason


def refusal(nvcc: str, reason: str, what: str, fix: str) -> NvccReleaseUnknown:
    """The error a lookup raises when :func:`resolve` could not name the release."""
    return NvccReleaseUnknown(
        f"tkv {what}: nvcc --version failed ({reason}) for {nvcc}, and no kernel store "
        f"({', '.join(store_roots()) or 'none configured'}) records the release its builds "
        "were made with. The kernel generation is unknown, so no built kernel can be "
        "looked up: this is not a missing pre-cached kernel. "
        f"Fix the nvcc at {fix}, or remove it on a host that compiles nothing."
    )
