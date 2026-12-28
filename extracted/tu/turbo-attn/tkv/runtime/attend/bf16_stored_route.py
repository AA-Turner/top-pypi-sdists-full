# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""A paged codec prefill on the bf16-query kernel."""

from __future__ import annotations

import torch

from tkv.kernels.cuda.prefill import choice, stored_events, stored_prices, stored_scratch
from tkv.kernels.cuda.prefill.bf16_stored import StoredRows, unsupported_reason
from tkv.kernels.cuda.prefill.split_scratch import get_split_scratch
from tkv.kernels.cuda.prefill.turbo_attn_bf16_paged import bf16_paged_prefill, default_tile
from tkv.kernels.cuda_prefill_split_combine import prefill_split_combine

OWN, ONCE, IN_LOOP = 0, 1, 2

#: What a launch does: its choice, the pieces its keys are decoded in, and what of ``stored_events`` it owes.
Plan = tuple[choice.StoredChoice, tuple[tuple[int, int], ...], tuple[tuple[str, str], ...]]

_MEMO: dict[tuple, Plan] = {}
_MEMO_MAX = 4096


def choose(
    prices: choice.StoredPrices, q_lens: tuple[int, ...], kv_lens: tuple[int, ...], *, num_q_heads: int,
    num_kv_heads: int, head_dim: int, sms: int, all_own: bool, room: stored_scratch.Room, whole: bool = False,
    window_left: int = -1, causal: bool = True, form: int | None = None, splits: int = 1, pin: int = 0,
) -> choice.StoredChoice:  # fmt: skip
    """The form and parts of a launch, in ``pin`` parts where some form can. ``form``: price this one at ``splits`` parts
    instead."""
    ask = choice.StoredAsk(
        len(q_lens),
        num_q_heads,
        num_kv_heads,
        default_tile(head_dim)[1],
        window_left,
        causal,
        sms,
        all_own,
        whole,
        *room,
        pin,
    )
    out, lens = choice.StoredChoice(), (choice.int64s(q_lens), choice.int64s(kv_lens))
    if form is None:
        choice.library().stored(ask, prices, *lens, out)
    elif choice.library().stored_time(ask, prices, *lens, form, splits, out) < 0:
        out.us = -1.0
    return out


def pieces(kv_lens: tuple[int, ...], room_keys: int) -> tuple[tuple[int, int], ...]:
    lens, n = choice.int64s(kv_lens), len(kv_lens)
    lib = choice.library()
    out = (choice.Piece * lib.stored_pieces(lens, n, room_keys, None, 0))()
    lib.stored_pieces(lens, n, room_keys, out, len(out))
    return tuple((p.first, p.count) for p in out)


def _pin(asked: int) -> tuple[int, bool]:
    """The split count someone fixed (0: nobody), and whether a row may not depend on how its walk is cut."""
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import launch_flags

    flags = launch_flags()
    pin = flags.prefill_cute_split
    return (asked if asked > 1 else 0 if pin == "auto" else int(pin)), bool(flags.accept_invariant)


def _owed(chosen, best, room, q_lens, kv_lens) -> tuple[tuple[str, str], ...]:
    """The events of a launch chosen under ``room``. ``best`` is the choice had the scratch held all that partials may take."""
    out, step = [], f"{len(q_lens)} sequences, {sum(q_lens)} rows, {sum(kv_lens)} keys"
    if chosen.form != OWN and sum(kv_lens) > room.keys:
        way = f"in {chosen.pieces} pieces" if chosen.form == ONCE else "in every work group"
        out.append(
            (stored_events.KEYS_BEYOND_SCRATCH, f"{step}, room for {room.keys}; decoded {way}")
        )
    if (best.form, best.splits, best.pieces) != (chosen.form, chosen.splits, chosen.pieces):
        ran = f"{chosen.splits} parts instead of {best.splits}, form {chosen.form} instead of {best.form}"
        out.append(
            (
                stored_events.PARTIALS_BEYOND_SCRATCH,
                f"{step}, room for {room.rows} part rows; {ran}",
            )
        )
    return tuple(out)


def _plan(
    q, num_kv_heads, q_lens, kv_lens, all_own, asked, whole, window_left, causal, stored
) -> Plan:
    pin, invariant = _pin(asked)
    d, h_q = int(q.shape[-1]), int(q.shape[1])
    geometry = {"num_q_heads": h_q, "num_kv_heads": num_kv_heads, "head_dim": d}
    room = stored_scratch.room(device=q.device, **geometry)
    whole = whole or invariant
    key = (
        *geometry.values(),
        q.device,
        q_lens,
        kv_lens,
        all_own,
        pin,
        whole,
        window_left,
        causal,
        room,
        *stored,
    )
    hit = _MEMO.get(key)
    if hit is not None:
        return hit
    found = stored_prices.prices(
        device=q.device,
        **geometry,
        **dict(zip(("k_bits", "v_bits", "k_pairs", "v_pairs"), stored, strict=True)),
    )
    if len(_MEMO) >= _MEMO_MAX:
        _MEMO.clear()
    if found is None:
        why = f"head size {d}, {h_q} query and {num_kv_heads} KV heads on {q.device}"
        hit = _MEMO[key] = (
            choice.StoredChoice(IN_LOOP, 1, 1),
            (),
            ((stored_events.NO_PRICES, why),),
        )
        return hit
    given = dict(
        geometry, sms=torch.cuda.get_device_properties(q.device).multi_processor_count, all_own=all_own, room=room,
        whole=whole, window_left=window_left, causal=causal, pin=pin,
    )  # fmt: skip

    out = choose(found, q_lens, kv_lens, **given)
    most = stored_scratch.limit_rows(device=q.device, **geometry)
    held = room.rows < 0 or room.rows >= most
    best = (
        out
        if held
        else choose(found, q_lens, kv_lens, **given | {"room": room._replace(rows=most)})
    )
    owed = _owed(out, best, room, q_lens, kv_lens)
    hit = _MEMO[key] = (out, pieces(kv_lens, room.keys) if out.pieces > 1 else (), owed)
    return hit


def attend_stored(
    q: torch.Tensor,
    k_packed: torch.Tensor,
    v_packed: torch.Tensor,
    k_norm: torch.Tensor,
    v_norm: torch.Tensor,
    block_table: torch.Tensor,
    cu_q: torch.Tensor,
    cu_k: torch.Tensor,
    *,
    k_centroids: torch.Tensor,
    v_centroids: torch.Tensor,
    k_bits: int,
    v_bits: int,
    vq_mode_k: bool,
    vq_mode_v: bool,
    q_lens: tuple[int, ...] | None,
    kv_lens: tuple[int, ...] | None,
    fresh: tuple,
    block_sparse,
    num_splits: int,
    out: torch.Tensor | None,
    lse_out: torch.Tensor | None,
    **launch,
) -> torch.Tensor:
    """Attend ``q`` over its stored keys. ``fresh`` is the step's own keys, values, stored lengths and offsets, or
    four Nones. Raises for what the kernel does not read."""
    d = int(q.shape[-1])
    why = unsupported_reason(
        head_dim=d, k_bits=k_bits, v_bits=v_bits, vq_mode_k=vq_mode_k, vq_mode_v=vq_mode_v, q_dtype=q.dtype,
    )  # fmt: skip
    if block_sparse is not None:
        why = "a block-sparse key walk"
    if why is not None:
        raise NotImplementedError(f"the bf16-query prefill does not read {why}")
    rows = StoredRows(
        k_norm, v_norm, k_centroids, v_centroids, k_bits, v_bits, vq_mode_k, vq_mode_v, *fresh
    )
    at = {"cu_seqlens_q": cu_q, "cu_seqlens_k": cu_k}
    pages = {"block_table": block_table, "stored": rows}
    launch |= {"out": out, "lse_out": lse_out}
    if q_lens is None or kv_lens is None or torch.cuda.is_current_stream_capturing():
        # Lengths the host does not know, or that a graph will replay with others: what needs none of them.
        return bf16_paged_prefill(
            q, k_packed, v_packed, num_splits=max(1, num_splits), **at, **pages, **launch
        )
    h_kv = int(k_packed.shape[2])
    left, right = launch["window_size_left"], launch["window_size_right"]
    whole = any(
        x is not None for x in (left, right, lse_out, launch["attn_sink"], launch["ancestor_mask"])
    )
    all_own = fresh[0] is not None and q_lens == kv_lens
    chosen, cut, owed = _plan(
        q, h_kv, q_lens, kv_lens, all_own, num_splits, whole, -1 if left is None else int(left),
        bool(launch["causal"]), (k_bits, v_bits, vq_mode_k, vq_mode_v),
    )  # fmt: skip
    for event in owed:
        stored_events.note(*event)
    if chosen.form == IN_LOOP:
        return bf16_paged_prefill(
            q, k_packed, v_packed, num_splits=chosen.splits, **at, **pages, **launch
        )
    if chosen.form == OWN:
        # A key's row is its query's, so the kernel over plain keys reads them where the step made them.
        at["cu_seqlens_k"] = cu_q
        return bf16_paged_prefill(q, *fresh[:2], num_splits=chosen.splits, **at, **launch)
    room = {"num_kv_heads": h_kv, "head_dim": d, "device": q.device}
    if not cut:
        keys = stored_scratch.decoded(sum(kv_lens), **room)
        bf16_paged_prefill(q, k_packed, v_packed, decode_to=keys, **at, **pages)
        return bf16_paged_prefill(q, *keys, num_splits=chosen.splits, **at, **launch)
    # Each piece leaves partials, which join the one that holds the pieces before.
    n = int(chosen.splits)
    o, lse = get_split_scratch(
        num_splits=n + 1,
        num_tokens=int(q.shape[0]),
        num_heads=int(q.shape[1]),
        head_dim=d,
        device=q.device,
        fill=False,
    )
    out = launch["out"] = torch.empty_like(q) if out is None else out
    for i, piece in enumerate(cut):
        keys = stored_scratch.decoded(piece[1], **room)
        bf16_paged_prefill(q, k_packed, v_packed, decode_to=keys, keys=piece, **at, **pages)
        first = 0 if i == 0 else 1
        bf16_paged_prefill(
            q,
            *keys,
            num_splits=n,
            keys=piece,
            partials=(o[first : first + n], lse[first : first + n]),
            **at,
            **launch,
        )
        if i + 1 == len(cut):
            prefill_split_combine(o[: first + n], lse[: first + n], out, consume=True)
        elif first + n > 1:
            prefill_split_combine(o[: first + n], lse[: first + n], o[0], lse_out=lse[0])
    return out
