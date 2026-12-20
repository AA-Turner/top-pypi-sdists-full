# SPDX-License-Identifier: Apache-2.0
"Configuration accessors and environment helpers for ``TKV_*`` flags."

from __future__ import annotations

import difflib
import logging
import os
from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple

from tkv.config import TKV_FLAGS, tkv_flags
from tkv.errors import TkvConfigError

logger = logging.getLogger(__name__)

# '', 'native_tq' and 'cuda_standalone' all select the same split-K CUDA
# decode + Turbo split-D prefill path — the only engine there is. These are
# the real values set in production / tests (e.g. TKV_ENGINE=native_tq).
_VALID_ENGINES: tuple[str, ...] = ("", "native_tq", "cuda_standalone", "triton")


def should_use_triton_engine(device: object | None = None) -> bool:
    """Return True when the portable pure-Triton engine should be used.

    Selected explicitly via ``TKV_ENGINE=triton``, or automatically when
    running on non-CUDA accelerators (AMD ROCm via ``torch.version.hip``
    or Intel XPU).
    """
    import torch

    eng = resolve_engine()
    if eng == "triton":
        return True
    if eng in ("native_tq", "cuda_standalone"):
        return False
    if getattr(torch.version, "hip", None) is not None:
        return True
    if device is not None:
        dev = torch.device(device)
        if dev.type == "xpu":
            return True
    return False


def resolve_engine() -> str:
    "Return the validated, normalized ``TKV_ENGINE`` value."
    raw = tkv_flags().engine
    norm = raw.strip().lower()
    if norm == "flash_attn":
        raise TkvConfigError(
            "TKV_ENGINE=flash_attn is removed — there is no decompress+FA "
            "engine anymore. Every stage routes through the split-K CUDA "
            "decode + Turbo split-D prefill path unconditionally; unset "
            "TKV_ENGINE or use '' / 'native_tq' / 'cuda_standalone'."
        )
    if norm not in _VALID_ENGINES:
        raise TkvConfigError(
            f"Unknown TKV_ENGINE={raw!r}. Valid values: {_VALID_ENGINES} "
            "(all select the split-K CUDA decode + Turbo split-D prefill "
            "path)."
        )
    return norm


_VALID_MLA_PREFILL_IMPLS: tuple[str, ...] = ("kernel", "reference", "decompress")


def resolve_mla_prefill_impl() -> str:
    "Return the validated ``TKV_MLA_PREFILL_IMPL`` value."
    val = tkv_flags().mla_prefill_impl
    if val not in _VALID_MLA_PREFILL_IMPLS:
        raise TkvConfigError(
            f"Unknown TKV_MLA_PREFILL_IMPL={val!r}. "
            f"Valid values: {_VALID_MLA_PREFILL_IMPLS}. Default is 'kernel'."
        )
    return val


class RemovedFlag(NamedTuple):
    """A deleted ``TKV_*`` flag: the release that removed it and what to do instead."""

    removed_in: str
    instead: str


#: Deleted ``TKV_*`` flags that are warned about and ignored instead of refused.
#: An entry is kept for :data:`REMOVED_FLAG_KEEP_RELEASES` minor releases.
REMOVED_TKV_FLAGS: dict[str, RemovedFlag] = {}

REMOVED_FLAG_KEEP_RELEASES = 10

_WARNED_REMOVED: set[str] = set()


def warn_removed_tkv_envs(environ: Mapping[str, str] | None = None) -> list[str]:
    """Warn once per process for each removed ``TKV_*`` flag that is set; return the set names."""
    source = os.environ if environ is None else environ
    found = sorted(n for n in REMOVED_TKV_FLAGS if source.get(n, "").strip())
    for name in found:
        if name not in _WARNED_REMOVED:
            _WARNED_REMOVED.add(name)
            gone = REMOVED_TKV_FLAGS[name]
            logger.warning(
                "%s was removed in turbo-attn %s and is ignored: %s",
                name,
                gone.removed_in,
                gone.instead,
            )
    return found


def unknown_tkv_envs(environ: Mapping[str, str] | None = None) -> list[str]:
    "Return set ``TKV_*`` names not defined in the flag registry."
    known = {spec.env for spec in TKV_FLAGS.values()}
    source = os.environ if environ is None else environ
    return sorted(
        name
        for name, value in source.items()
        if name.startswith("TKV_")
        and name not in known
        and name not in REMOVED_TKV_FLAGS
        and value.strip()
    )


def suggest_tkv_envs(name: str, *, limit: int = 3) -> list[str]:
    """Registered ``TKV_*`` names closest to ``name``, best first (did-you-mean)."""
    known = sorted({spec.env for spec in TKV_FLAGS.values()})
    return difflib.get_close_matches(name, known, n=limit, cutoff=0.75)


def diagnose_unknown_tkv_envs(
    environ: Mapping[str, str] | None = None,
) -> dict[str, list[str]]:
    "Map each unknown ``TKV_*`` name to its suggestions."
    return {name: suggest_tkv_envs(name) for name in unknown_tkv_envs(environ)}


def format_unknown_tkv_envs(unknown: Mapping[str, list[str]]) -> str:
    """One line per unknown name, with its suggestion when there is one."""
    lines = []
    for name, close in unknown.items():
        hint = f" (did you mean {' or '.join(close)}?)" if close else ""
        lines.append(f"{name}{hint}")
    return "; ".join(lines)


def refuse_unknown_tkv_envs() -> None:
    """Refuse every ``TKV_*`` variable that is not a flag in the registry.

    :data:`tkv.config.TKV_FLAGS` is the whole set of flags tkv reads, so a
    ``TKV_*`` name outside it selects nothing: a typo, or a flag that has
    been deleted. Either way the process serves a configuration the
    operator did not choose while their deploy file says otherwise, and
    nothing in the run says so. Deriving the refusal from the registry is
    what makes it cover BOTH — deleting a flag refuses it from then on with
    no second list to maintain, and a misspelling is refused for the same
    reason a removed name is. A name in :data:`REMOVED_TKV_FLAGS` is warned
    about and ignored instead.
    """
    warn_removed_tkv_envs()
    unknown = diagnose_unknown_tkv_envs()
    if unknown:
        raise TkvConfigError(
            f"Unsupported TKV_* environment variable(s): {format_unknown_tkv_envs(unknown)}. "
            "Every flag tkv reads is declared in the registry in tkv/config.py "
            "(`tkv config --doc` prints the table); a name outside it "
            "selects nothing. Correct the spelling, use the current name, or "
            "unset it."
        )


def cache_dir() -> Path:
    """User-cache base for tkv: ``$TKV_CACHE_DIR``, else ``$XDG_CACHE_HOME/tkv``,
    else ``~/.cache/tkv``. Nothing is created."""
    configured = tkv_flags().cache_dir
    if configured:
        return Path(configured)
    xdg = os.environ.get("XDG_CACHE_HOME")
    if xdg:
        return Path(xdg) / "tkv"
    return Path.home() / ".cache" / "tkv"


def clear_no_jit() -> None:
    "Remove ``TKV_NO_JIT`` from the environment."
    os.environ.pop("TKV_NO_JIT", None)


def fuse_qrot_explicit() -> bool:
    "Return whether ``TKV_FUSE_QROT`` is explicitly set to a non-empty value."
    return bool(os.environ.get("TKV_FUSE_QROT", "").strip())
