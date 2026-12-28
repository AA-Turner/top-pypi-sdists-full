# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Shared per-device storage for split-KV partial buffers."

from __future__ import annotations

import logging

import torch

logger = logging.getLogger(__name__)


def device_key(device) -> str:
    """One name per card. ``cuda`` is the current one, which a tensor's own device names by index."""
    device = torch.device(device)
    if device.type == "cuda" and device.index is None:
        return f"cuda:{torch.cuda.current_device() if torch.cuda.is_available() else 0}"
    return str(device)


def _capturing(device: torch.device) -> bool:
    # The arena's own device says whether a CUDA stream can be capturing;
    # torch.cuda.is_available() would re-read the environment, and this runs
    # on every split launch.
    return device.type == "cuda" and torch.cuda.is_current_stream_capturing()


class _Arena:
    __slots__ = ("o", "lse", "views", "recorded", "boot_reserved")

    def __init__(
        self, device: torch.device, o_elems: int, lse_elems: int, boot_reserved: bool = False
    ) -> None:
        self.o = torch.empty(int(o_elems), dtype=torch.float32, device=device)
        self.lse = torch.empty(int(lse_elems), dtype=torch.float32, device=device)
        # (S, T, H, D) -> (o_view, lse_view); a view is a handle, not storage.
        self.views: dict[tuple[int, int, int, int], tuple[torch.Tensor, torch.Tensor]] = {}
        # True once a view was handed out inside a stream capture: from
        # then on a graph holds this storage's pointer and it must not move.
        self.recorded = False
        # True once a served process reserved it at boot, before the memory
        # profiler sized the KV pool around it: from then on the request path
        # never grows it (see :func:`fit_prefill_splits`).
        self.boot_reserved = bool(boot_reserved)


#: Per device (:func:`device_key`).
_ARENAS: dict[str, _Arena] = {}
#: The boot reservation's size per device, ``(o_elems, lse_elems)``: a floor
#: :func:`release_split_scratch` restores, so the verify sweep's release of its
#: timing candidates cannot drop what the prefill auto-split was promised.
_BOOT_FLOOR: dict[str, tuple[int, int]] = {}
#: Clamps already logged, one line per device.
_WARNED: set[str] = set()


def _elems(num_splits: int, num_tokens: int, num_heads: int, head_dim: int) -> tuple[int, int]:
    o = int(num_splits) * int(num_tokens) * int(num_heads) * int(head_dim)
    return o, int(num_splits) * int(num_tokens) * int(num_heads)


def reserve_split_scratch(
    *,
    num_splits: int,
    num_tokens: int,
    num_heads: int,
    head_dim: int,
    device,
    boot: bool = False,
) -> None:
    "Ensure the arena can hold partials for this shape."
    o_elems, lse_elems = _elems(num_splits, num_tokens, num_heads, head_dim)
    reserve_split_scratch_elems(
        o_elems=o_elems,
        lse_elems=lse_elems,
        device=device,
        boot=boot,
        what=f"splits={num_splits} tokens={num_tokens} heads={num_heads} head_dim={head_dim}",
    )


def reserve_split_scratch_elems(
    *, o_elems: int, lse_elems: int, device, boot: bool = False, what: str = ""
) -> None:
    "Reserve arena capacity using element counts."
    device = torch.device(device)
    key = device_key(device)
    o_elems, lse_elems = int(o_elems), int(lse_elems)
    if boot:
        fo, fl = _BOOT_FLOOR.get(key, (0, 0))
        _BOOT_FLOOR[key] = (max(fo, o_elems), max(fl, lse_elems))
    arena = _ARENAS.get(key)
    if arena is not None and arena.o.numel() >= o_elems and arena.lse.numel() >= lse_elems:
        arena.boot_reserved = arena.boot_reserved or boot
        return
    if arena is not None and (arena.recorded or _capturing(device)):
        raise RuntimeError(
            "split-KV partial arena would have to grow "
            f"(o {arena.o.numel()} -> {o_elems} elems for {what}) but a captured "
            "graph already holds its storage. The widest verify shape must be reserved "
            "before capture (the boot sweep / prewarm do this); a shape wider than they "
            "reached is a boot-coverage gap, not a runtime request."
        )
    if arena is not None:
        logger.debug(
            "split-KV partial arena on %s grows %d -> %d fp32 elems (pre-capture)",
            key,
            arena.o.numel(),
            o_elems,
        )
    boot_reserved = boot or (arena is not None and arena.boot_reserved)
    if arena is not None:
        o_elems, lse_elems = max(o_elems, arena.o.numel()), max(lse_elems, arena.lse.numel())
    _ARENAS[key] = _Arena(device, o_elems, lse_elems, boot_reserved)


def reserved_partials(device) -> int:
    "fp32 partials a split may accumulate into on ``device``: what this process reserved, or none."
    arena = _ARENAS.get(device_key(device))
    return 0 if arena is None else int(arena.o.numel())


def prefill_split_rows(*, num_heads: int, head_dim: int, device) -> int:
    """Parts x token rows a prefill's partials may take; -1 while the arena may still grow."""
    arena = _ARENAS.get(device_key(device))
    if arena is None or not (arena.boot_reserved or arena.recorded):
        return -1
    o_row, lse_row = _elems(1, 1, num_heads, head_dim)
    return min(arena.o.numel() // o_row, arena.lse.numel() // lse_row)


_BOUND_STATE = None


def register_bound_hooks(binding_fn, partials_fn) -> None:
    """Register ``tkv.runtime.bound`` query hooks without an upward import."""
    global _BOUND_STATE
    _BOUND_STATE = (binding_fn, partials_fn)


def prefill_split_bound(*, num_tokens: int, num_heads: int, head_dim: int, device) -> int:
    "Return the maximum prefill split count supported by the arena, or zero when unbounded."
    o_row, lse_row = _elems(1, num_tokens, num_heads, head_dim)
    if _BOUND_STATE is not None and _BOUND_STATE[0]():
        # A bound launch's partials lie in the scratch stated for it, which counts these and no more. The
        # arena may have been reserved, or grown by a step run in between, since that was stated.
        stated = _BOUND_STATE[1]()
        stated = reserved_partials(device) if stated is None else stated
        return max(1, stated // max(1, o_row))
    arena = _ARENAS.get(device_key(device))
    if arena is None or not (arena.boot_reserved or arena.recorded):
        return 0
    return max(1, min(arena.o.numel() // max(1, o_row), arena.lse.numel() // max(1, lse_row)))


def fit_prefill_splits(
    num_splits: int, *, num_tokens: int, num_heads: int, head_dim: int, device
) -> int:
    "Return a prefill split count that fits without growing the arena."
    num_splits = max(1, int(num_splits))
    if num_splits == 1:
        return 1
    device = torch.device(device)
    key = device_key(device)
    fits = prefill_split_bound(
        num_tokens=num_tokens, num_heads=num_heads, head_dim=head_dim, device=device
    )
    if not fits or fits >= num_splits:
        return num_splits
    o_row, _ = _elems(1, num_tokens, num_heads, head_dim)
    if key not in _WARNED:
        _WARNED.add(key)
        logger.warning(
            "TKV int8 prefill: a %d-way split of %d tokens needs %d fp32 partial elems but "
            "%d are reserved for them on %s; such launches take %d splits "
            "(same output arithmetic per split, less parallelism).",
            num_splits,
            num_tokens,
            o_row * num_splits,
            fits * o_row,
            key,
            fits,
        )
    return fits


def get_split_scratch(
    *, num_splits: int, num_tokens: int, num_heads: int, head_dim: int, device, fill: bool = True
) -> tuple[torch.Tensor, torch.Tensor]:
    "Return scratch-buffer views for the requested split shape."
    device = torch.device(device)
    shape = (int(num_splits), int(num_tokens), int(num_heads), int(head_dim))
    if _BOUND_STATE is not None and _BOUND_STATE[0]():
        # A bound step's partials live in the scratch its caller owns, not in the shared arena.
        views = tuple(
            torch.empty(s, dtype=torch.float32, device=device) for s in (shape, shape[:3])
        )
        if fill:
            views[1].fill_(float("-inf"))
        return views
    reserve_split_scratch(
        num_splits=num_splits,
        num_tokens=num_tokens,
        num_heads=num_heads,
        head_dim=head_dim,
        device=device,
    )
    arena = _ARENAS[device_key(device)]
    views = arena.views.get(shape)
    if views is None:
        o_elems, lse_elems = _elems(*shape)
        views = (arena.o[:o_elems].view(shape), arena.lse[:lse_elems].view(shape[:3]))
        arena.views[shape] = views
    if _capturing(device):
        arena.recorded = True
    if fill:
        views[1].fill_(float("-inf"))
    return views


def release_split_scratch() -> None:
    "Release split-scratch arenas and their cached views."
    kept = {}
    for key, arena in _ARENAS.items():
        floor = _BOOT_FLOOR.get(key)
        if floor is not None and (arena.o.numel(), arena.lse.numel()) == floor:
            arena.views.clear()
            arena.recorded = False
            kept[key] = arena
    _ARENAS.clear()
    _ARENAS.update(kept)
    for key, (o_elems, lse_elems) in _BOOT_FLOOR.items():
        if key not in _ARENAS:
            _ARENAS[key] = _Arena(torch.device(key), o_elems, lse_elems, True)


def split_scratch_held_bytes(device) -> int:
    "Return the device bytes held by both arena buffers."
    arena = _ARENAS.get(device_key(device))
    if arena is None:
        return 0
    return split_scratch_bytes(int(arena.o.numel()), int(arena.lse.numel()))


def split_scratch_unfitted(device) -> bool:
    "True while a boot reservation on ``device`` is still the zero-byte floor a deployment's fit replaces."
    return _BOOT_FLOOR.get(device_key(device)) == (0, 0)


def split_scratch_fits(
    *, num_splits: int, num_tokens: int, num_heads: int, head_dim: int, device
) -> bool:
    """Check both existing buffers without growing them, even before first capture."""
    arena = _ARENAS.get(device_key(device))
    if arena is None:
        return False
    o, lse = _elems(num_splits, num_tokens, num_heads, head_dim)
    return arena.o.numel() >= o and arena.lse.numel() >= lse


def split_scratch_capacity(device) -> int:
    "Return the output buffer's capacity in fp32 elements."
    arena = _ARENAS.get(device_key(device))
    return int(arena.o.numel()) if arena is not None else 0


def reserve_split_scratch_for_deployment(
    *,
    max_num_batched_tokens: int,
    max_model_len: int,
    max_num_seqs: int,
    num_q_heads: int,
    num_kv_heads: int,
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    int8_prefill: bool,
    mtp_block_m: int,
    device,
    sliding_window: int = 0,
) -> int:
    "Reserve split-scratch capacity for a deployment and return its byte size."
    from tkv.kernels.cuda.prefill.split_demand import deployment_split_demand

    o_elems, lse_elems, _ = deployment_split_demand(
        max_num_batched_tokens=max_num_batched_tokens,
        max_model_len=max_model_len,
        max_num_seqs=max_num_seqs,
        num_q_heads=num_q_heads,
        num_kv_heads=num_kv_heads,
        head_dim=head_dim,
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        int8_prefill=int8_prefill,
        mtp_block_m=mtp_block_m,
        device=device,
        sliding_window=sliding_window,
    )
    if o_elems <= 0:
        return 0
    reserve_split_scratch_elems(o_elems=o_elems, lse_elems=lse_elems, device=device, boot=True)
    return split_scratch_bytes(o_elems, lse_elems)


def split_scratch_bytes(o_elems: int, lse_elems: int) -> int:
    """Device bytes the arena's two fp32 buffers hold at these element counts."""
    return (int(o_elems) + int(lse_elems)) * 4
