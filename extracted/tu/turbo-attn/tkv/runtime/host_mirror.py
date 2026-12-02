# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Host-side helpers for reading tensor values."

from __future__ import annotations

from collections.abc import Sequence

import torch


def require_host(t: torch.Tensor, what: str) -> torch.Tensor:
    """Return ``t`` if it lives on the host; raise if it is a device tensor."""
    if t.device.type != "cpu":
        raise TypeError(
            f"{what} must be a host tensor (got one on {t.device}). Reading a device "
            "tensor on the host blocks until the GPU drains; pass the engine's host "
            "mirror instead."
        )
    return t


def host_ints(t: torch.Tensor, what: str) -> list[int]:
    """``t`` as a list of Python ints; ``t`` must be a host tensor."""
    return require_host(t, what).tolist()


def host_max(t: torch.Tensor, what: str) -> int:
    """Largest element of the host tensor ``t`` (0 when empty)."""
    require_host(t, what)
    return int(t.max().item()) if t.numel() else 0


def check_mirror(
    host: Sequence[int] | torch.Tensor,
    device: torch.Tensor,
    what: str,
    *,
    upper_bound: bool = False,
) -> None:
    "In debug mode, check whether a host mirror matches its device tensor."
    from tkv.config import tkv_flags

    if not tkv_flags().debug_host_mirror:
        return
    want = host_ints(host, what) if isinstance(host, torch.Tensor) else [int(v) for v in host]
    got = device.tolist()[: len(want)]
    bad = any(h < d for h, d in zip(want, got, strict=False)) if upper_bound else got != want
    if bad:
        raise RuntimeError(
            f"TKV_DEBUG_HOST_MIRROR: host mirror of {what} {want} disagrees with the "
            f"device tensor {got}"
        )


def cumsum_with_zero(lengths: Sequence[int]) -> list[int]:
    "Build cumulative sequence offsets from lengths, starting at zero."
    out = [0]
    total = 0
    for n in lengths:
        total += int(n)
        out.append(total)
    return out


__all__ = ["check_mirror", "cumsum_with_zero", "host_ints", "host_max", "require_host"]
