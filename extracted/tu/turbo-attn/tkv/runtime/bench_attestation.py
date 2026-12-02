# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City
"Benchmark attestation and scoped dispatcher overrides."

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from tkv.errors import TkvError
from tkv.kernels.dispatch_overrides import OVERRIDES

# ──────────────────────────────────────────────────────────────────────
# Override registry — consulted by the prefill dispatcher's resolvers.
# ──────────────────────────────────────────────────────────────────────

# The dict itself lives in tkv.kernels.dispatch_overrides, which the dispatcher
# resolvers read; this module is its scoped writer.
_OVERRIDES = OVERRIDES


class BenchAttestationError(TkvError, RuntimeError):
    "Raised when a benchmark attestation invariant is violated."


@contextmanager
def bench_override(**kwargs: Any) -> Iterator[None]:
    "Temporarily override dispatcher resolutions within a context."
    saved = _OVERRIDES.copy()
    _OVERRIDES.update(kwargs)
    try:
        yield
    finally:
        _OVERRIDES.clear()
        _OVERRIDES.update(saved)


# ──────────────────────────────────────────────────────────────────────
# Attestation snapshot — what arm IS this?
# ──────────────────────────────────────────────────────────────────────


def _git_head() -> str | None:
    "Return the package source's current git commit SHA, if available."
    try:
        # Locate the repo root via the package install location.
        import tkv

        pkg_dir = Path(tkv.__file__).resolve().parent
        # tkv/runtime/bench_attestation.py → repo root is two parents up
        # from tkv/__init__.py.
        repo_root = pkg_dir.parent
        result = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=2.0,
        )
        if result.returncode != 0:
            return None
        sha = result.stdout.strip()
        return sha if sha else None
    except (FileNotFoundError, subprocess.TimeoutExpired, Exception):
        return None


def _vendor_diff_loc() -> int | None:
    "Return the changed-line count for the vendored substrate, if available."
    try:
        import tkv

        pkg_dir = Path(tkv.__file__).resolve().parent
        vendor_path = pkg_dir / "kernels" / "cute" / "_fa"
        if not vendor_path.exists():
            return None
        repo_root = pkg_dir.parent
        result = subprocess.run(
            ["git", "-C", str(repo_root), "diff", "--shortstat", "HEAD", "--", str(vendor_path)],
            capture_output=True,
            text=True,
            timeout=2.0,
        )
        if result.returncode != 0:
            return None
        # Parse "1 file changed, 12 insertions(+), 3 deletions(-)" → 15
        out = result.stdout.strip()
        if not out:
            return 0
        ins, dels = 0, 0
        for tok in out.split(","):
            tok = tok.strip()
            if "insertion" in tok:
                ins = int(tok.split()[0])
            elif "deletion" in tok:
                dels = int(tok.split()[0])
        return ins + dels
    except Exception:
        return None


def _resolve_kernel_class(D: int, loader_kind: str | None = None) -> str:
    "Return the kernel class selected for the loader kind."
    if loader_kind == "bypass":
        return "TurboAttnCuteBypass"
    return "TurboAttnCute"


def attest_now(
    *,
    head_dim: int | None = None,
    loader_kind: str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    "Snapshot kernel identity and relevant environment state for a benchmark arm."
    if head_dim is not None:
        kernel_class: str | None = _resolve_kernel_class(int(head_dim), loader_kind)
    else:
        kernel_class = None

    snapshot: dict[str, Any] = {
        "kernel_class": kernel_class,
        "head_dim": head_dim,
        "loader_kind": loader_kind,
        "overrides_active": dict(_OVERRIDES),
        "env": {
            k: v for k, v in os.environ.items() if k.startswith("TKV_") or k.startswith("VLLM_")
        },
        "git_commit": _git_head(),
        "vendor_diff_LOC": _vendor_diff_loc(),
    }
    if extra:
        # Caller fields take precedence so bench scripts can override
        # e.g. a synthetic kernel_class for analytic comparison rows.
        snapshot.update(extra)
    return snapshot


# ──────────────────────────────────────────────────────────────────────
# Cross-arm consistency
# ──────────────────────────────────────────────────────────────────────


def assert_arms_distinct(
    arm_a: dict[str, Any],
    arm_b: dict[str, Any],
    *,
    axis: str,
) -> None:
    "Raise an error if two attestation snapshots agree on the specified axis."
    a_val = arm_a.get(axis)
    b_val = arm_b.get(axis)
    if a_val == b_val:
        raise BenchAttestationError(
            f"Both arms have {axis}={a_val!r} — bench cannot distinguish "
            f"them. Most likely an override leaked across arms (e.g. a "
            f"bench_override scope ended too early, or a legacy monkey-patch "
            f"from this script never restored). "
            f"arm_a={arm_a!r}\narm_b={arm_b!r}"
        )


# ──────────────────────────────────────────────────────────────────────
# Standardised JSON write path
# ──────────────────────────────────────────────────────────────────────


def write_result(
    path: str | os.PathLike,
    results: Any,
    attestation: dict[str, Any] | list[dict[str, Any]],
) -> None:
    "Write benchmark results and attestation to a JSON file."
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"attestation": attestation, "results": results}
    with open(path, "w") as f:
        json.dump(payload, f, indent=2, default=str)


__all__ = [
    "BenchAttestationError",
    "_OVERRIDES",
    "assert_arms_distinct",
    "attest_now",
    "bench_override",
    "write_result",
]
