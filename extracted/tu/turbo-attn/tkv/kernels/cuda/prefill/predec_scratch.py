# SPDX-License-Identifier: Apache-2.0
"Scratch arena management for pre-decoded int8 prefill walks."

from __future__ import annotations

import ctypes
import logging
from typing import NamedTuple

import torch

from tkv.kernels.cuda.prefill import choice
from tkv.kernels.cuda.prefill.split_scratch import device_key

logger = logging.getLogger(__name__)


def predec_tile_keys(keys: int) -> int:
    "Return the tile-rounded number of keys needed for scratch."
    return choice.library().tile_keys(int(keys))


def predec_bytes_per_key(num_kv_heads: int, head_dim: int) -> int:
    """Scratch bytes one key costs: s8 K/V rows and three fp32 scales (kn, vn/log2, 1/vn) per KV head."""
    return choice.library().key_bytes(int(num_kv_heads), int(head_dim))


class _Arena:
    __slots__ = ("buf", "boot_reserved", "window_keys")

    def __init__(self, buf: torch.Tensor, boot_reserved: bool, window_keys: int = 0) -> None:
        self.buf = buf
        self.boot_reserved = boot_reserved
        # The piece width the arena was reserved for under the auto window
        # (0 = the base window).
        self.window_keys = int(window_keys)


#: Per device (:func:`~tkv.kernels.cuda.prefill.split_scratch.device_key`).
_ARENAS: dict[str, _Arena] = {}
#: Refusals already logged, so a long request stream says it once per reason.
_WARNED: set[tuple[str, str]] = set()


def _warn_once(device: str, reason: str, msg: str, *args, level: int = logging.WARNING) -> None:
    if (device, reason) not in _WARNED:
        _WARNED.add((device, reason))
        logger.log(level, msg, *args)


def reserve_predec_scratch(nbytes: int, device, *, window_keys: int = 0) -> None:
    "Reserve at least ``nbytes`` of scratch on ``device``."
    device = torch.device(device)
    key = device_key(device)
    arena = _ARENAS.get(key)
    if arena is not None and arena.buf.numel() >= nbytes:
        arena.boot_reserved = True
        arena.window_keys = int(window_keys)
        return
    _ARENAS[key] = _Arena(
        torch.empty(int(nbytes), dtype=torch.uint8, device=device), True, int(window_keys)
    )


def get_predec_scratch(nbytes: int, device) -> torch.Tensor | None:
    "Return an arena view, or ``None`` to use the in-loop build."
    device = torch.device(device)
    key = device_key(device)
    arena = _ARENAS.get(key)
    if arena is not None and arena.buf.numel() >= nbytes:
        return arena.buf[: int(nbytes)]
    if arena is not None and arena.boot_reserved:
        _warn_once(
            key,
            "reserve",
            "TKV int8 prefill: pre-decode scratch needs %d bytes but boot reserved %d "
            "on %s; calls this wide take the in-loop decode build (same output, slower).",
            nbytes,
            arena.buf.numel(),
            key,
            level=logging.INFO,
        )
        return None
    try:
        buf = torch.empty(int(nbytes), dtype=torch.uint8, device=device)
    except torch.OutOfMemoryError:
        _warn_once(
            key,
            "oom",
            "TKV int8 prefill: no memory for a %d-byte pre-decode scratch on %s; "
            "taking the in-loop decode build (same output, slower).",
            nbytes,
            key,
        )
        return None
    _ARENAS[key] = _Arena(buf, False)
    return buf


def predec_scratch_holds(nbytes: int, device) -> bool:
    "Return whether the arena can hold the requested scratch."
    arena = _ARENAS.get(device_key(device))
    return arena is None or not arena.boot_reserved or arena.buf.numel() >= int(nbytes)


def predec_scratch_reserved(device) -> int | None:
    """Bytes a boot reserved on ``device``, which is all a launch may take; None before one did."""
    arena = _ARENAS.get(device_key(device))
    return int(arena.buf.numel()) if arena is not None and arena.boot_reserved else None


def predec_scratch_capacity(device) -> int:
    """Bytes the arena on ``device`` holds (0 = none)."""
    arena = _ARENAS.get(device_key(device))
    return int(arena.buf.numel()) if arena is not None else 0


def reserved_window_keys(device) -> int:
    """The walk window a boot widened its reservation on ``device`` to (0 = not widened)."""
    arena = _ARENAS.get(device_key(device))
    return arena.window_keys if arena is not None and arena.boot_reserved else 0


def release_predec_scratch() -> None:
    "Release all pre-decoding scratch arenas."
    _ARENAS.clear()
    _WARNED.clear()


#: Keys per codec tile of the served builds (``DEFAULT_TILE["tile_n"]``): a
#: piece of a bounded walk owns whole tiles, so its bounds are multiples of it.
#: Pinned equal to the launcher's by ``tests/kernels/test_int8_prefill_predec_scratch.py``.
WALK_TILE_KEYS = 64


#: The window the auto default reserves before the KV pool is sized, and the
#: unit it widens by: the fixed default it replaces
#: (``docs/records/predecode-bounded-walk.md`` chose it).
PREDEC_WINDOW_BASE = 32768
#: ``TKV_PREFILL_INT8_PREDEC_WINDOW=auto``.
PREDEC_WINDOW_AUTO = -1


def predec_window_is_auto(flags=None) -> bool:
    """Whether the window is the auto default rather than an operator's value."""
    if flags is None:
        from tkv.config import tkv_flags

        flags = tkv_flags()
    return int(flags.prefill_int8_predec_window) == PREDEC_WINDOW_AUTO


def predec_window_keys(flags=None) -> int:
    "Return the configured key limit for each pre-decoded walk piece; zero means unbounded."
    if flags is None:
        from tkv.config import tkv_flags

        flags = tkv_flags()
    w = int(flags.prefill_int8_predec_window)
    if w == PREDEC_WINDOW_AUTO:
        w = PREDEC_WINDOW_BASE
    return (w // WALK_TILE_KEYS) * WALK_TILE_KEYS if w > 0 else 0


def predec_window_for_spare(
    *, spare_bytes: int, max_model_len: int, bytes_per_key: int, flags=None
) -> int:
    "Return the pre-decoded walk window affordable from spare memory."
    base = predec_scratch_keys_for_deployment(max_model_len)
    whole = predec_tile_keys(max_model_len)
    if not predec_window_is_auto(flags) or base >= whole:
        return base
    afford = base + max(0, int(spare_bytes)) // max(1, int(bytes_per_key))
    if afford >= whole:
        return whole
    keys = base
    while keys * 2 <= afford and keys * 2 < whole:
        keys *= 2
    return keys


def predec_scratch_keys_for_deployment(
    max_model_len: int, window: int | None = None, max_num_seqs: int = 1
) -> int:
    "Return the scratch key capacity required for a deployment."
    w = predec_window_keys() if window is None else int(window)
    keys = predec_tile_keys(max(1, int(max_model_len)))
    if w <= 0:
        return keys
    return predec_tile_keys(min(keys * max(1, int(max_num_seqs)), w))


def predec_scratch_bytes_for_deployment(
    *,
    max_model_len: int,
    num_kv_heads: int,
    head_dim: int,
    window: int | None = None,
    max_num_seqs: int = 1,
) -> int:
    "Return the scratch arena size required for a deployment."
    return predec_scratch_keys_for_deployment(
        max_model_len, window, max_num_seqs
    ) * predec_bytes_per_key(num_kv_heads, head_dim)


def reserve_predec_scratch_for_deployment(
    *,
    max_model_len: int,
    num_kv_heads: int,
    head_dim: int,
    device,
    window: int | None = None,
    max_num_seqs: int = 1,
) -> int:
    """Reserve :func:`predec_scratch_bytes_for_deployment` on ``device``; returns its bytes."""
    nbytes = predec_scratch_bytes_for_deployment(
        max_model_len=max_model_len,
        num_kv_heads=num_kv_heads,
        head_dim=head_dim,
        window=window,
        max_num_seqs=max_num_seqs,
    )
    reserve_predec_scratch(nbytes, device)
    return nbytes


def walk_pieces(total_keys: int, window: int) -> list[tuple[int, int]]:
    "Return key ranges partitioning a walk; ``window`` must be a positive multiple of :data:`WALK_TILE_KEYS`."
    w = int(window)
    if w <= 0 or w % WALK_TILE_KEYS:
        raise ValueError(f"a walk window is a positive multiple of {WALK_TILE_KEYS}, got {window}")
    lib, piece = choice.library(), (ctypes.c_int64 * 2)()
    n, out = lib.pieces(int(total_keys), w), []
    for i in range(n):
        lib.piece(i, n, w, piece)
        out.append((piece[0], piece[1]))
    return out


class PredecPlan(NamedTuple):
    "Plan how a pre-decoded launch uses the scratch arena."

    window: int
    scratch: torch.Tensor | None
    group: int


def acquire_predec_scratch(
    *,
    keys: int,
    batch: int,
    bytes_per_key: int,
    device,
    window: int | None,
    pieceable: bool,
    groupable: bool = False,
    extra_bytes: int = 0,
) -> PredecPlan:
    "Choose a scratch arena plan for a pre-decoded launch."
    batch, per = max(1, int(batch)), int(bytes_per_key)
    key = device_key(device)
    arena = _ARENAS.get(key)
    # An arena no boot reserved has nothing to protect: it grows to hold the batch at once.
    reserved = arena is not None and arena.boot_reserved
    ask = choice.WalkAsk(
        keys=int(keys), batch=batch, key_bytes=per,
        window=predec_window_keys() if window is None else int(window),
        pieceable=int(pieceable), groupable=int(groupable), extra_bytes=int(extra_bytes),
        capacity=arena.buf.numel() if reserved else -1,
        # Widened at boot (predec_window_for_spare): piece at its width.
        widened_window=arena.window_keys
        if reserved and window is None and predec_window_is_auto()
        else 0,
    )  # fmt: skip
    plan = choice.WalkPlan()
    choice.library().walk(ask, plan)
    if not reserved:
        return PredecPlan(plan.window, get_predec_scratch(plan.bytes, device), batch)
    if plan.bytes:
        return PredecPlan(plan.window, arena.buf[: plan.bytes], plan.group)
    if pieceable and ask.window > 0 and ask.capacity < WALK_TILE_KEYS * per:
        _warn_once(
            key,
            "window",
            "TKV int8 prefill: the boot pre-decode reservation on %s (%d bytes) holds "
            "no whole %d-key tile; prefill takes the in-loop decode build (same output, slower).",
            key,
            ask.capacity,
            WALK_TILE_KEYS,
            level=logging.INFO,
        )
        return PredecPlan(0, None, batch)
    # A sequence's unpieced walk is wider than the reservation.
    return PredecPlan(0, get_predec_scratch(plan.wanted, device), batch)
