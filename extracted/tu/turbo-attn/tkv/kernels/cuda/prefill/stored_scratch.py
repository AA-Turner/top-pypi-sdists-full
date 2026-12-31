# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""The memory the bf16 prefill over stored keys takes: the keys decoded once for a step, and the partials of a walk in
parts. Every byte of it comes off the KV cache, so prices alone do not decide it: partials may take no more than a limit,
which the choice is given and a plan books at most. A launch the scratch cannot hold is not refused: its keys are decoded
in pieces, or by each work group for itself."""

from __future__ import annotations

from typing import NamedTuple

import torch

from tkv.kernels.cuda.prefill import choice, predec_scratch, split_scratch
from tkv.kernels.cuda.prefill.predec_scratch import predec_scratch_keys_for_deployment
from tkv.kernels.cuda.prefill.split_scratch import device_key
from tkv.kernels.cuda.prefill.turbo_attn_bf16_paged import default_tile

#: ``kOnce``, ``kMaxSplits``, ``kFewRowsSplits`` and ``kFewPartRows`` of ``_stored_choice.h``.
ONCE, MOST_PARTS, FEW_ROWS_PARTS, FEW_PART_ROWS = 1, 16, 128, 1024


def decoded_key_bytes(num_kv_heads: int, head_dim: int) -> int:
    """A key and its value in bf16, for every KV head."""
    return int(num_kv_heads) * 2 * int(head_dim) * 2


class Room(NamedTuple):
    keys: int  # keys the decode scratch holds
    rows: int  # parts x token rows the partials hold; -1: no bound


#: Bytes the partials of a boot's launches may take, by device.
_LIMITS: dict[str, int] = {}


def partials_limit(keys: int, *, num_kv_heads: int, head_dim: int, **_: int) -> int:
    """Bytes partials may take where up to ``keys`` keys are decoded at once: as much as those, so that cutting a walk
    never costs the KV cache more than decoding it once does."""
    return keys * decoded_key_bytes(num_kv_heads, head_dim)


def rows_within(nbytes: int, *, num_q_heads: int, head_dim: int, **_: int) -> int:
    """Parts x token rows whose partials take ``nbytes`` at most."""
    return nbytes // split_scratch.split_scratch_bytes(num_q_heads * head_dim, num_q_heads)


def limit_rows(*, device, **geometry: int) -> int:
    """Parts x token rows a launch may be chosen with, whatever the scratch holds."""
    limit = _LIMITS.get(device_key(device))
    if limit is None:
        limit = partials_limit(predec_scratch.PREDEC_WINDOW_BASE, **geometry)
    return rows_within(limit, **geometry)


def room(*, num_q_heads: int, num_kv_heads: int, head_dim: int, device) -> Room:
    """What a launch may take. Before a boot reserved anything the scratch grows, up to one window of keys."""
    per = decoded_key_bytes(num_kv_heads, head_dim)
    device = torch.device(device)
    reserved = predec_scratch.predec_scratch_reserved(device)
    held = split_scratch.prefill_split_rows(num_heads=num_q_heads, head_dim=head_dim, device=device)
    most = limit_rows(
        device=device, num_q_heads=num_q_heads, num_kv_heads=num_kv_heads, head_dim=head_dim
    )
    return Room(
        predec_scratch.PREDEC_WINDOW_BASE if reserved is None else reserved // per,
        most if held < 0 else min(held, most),
    )


def decoded(
    keys: int, *, num_kv_heads: int, head_dim: int, device
) -> tuple[torch.Tensor, torch.Tensor]:
    """Room for ``keys`` packed keys and their values. :func:`room` said that they fit."""
    nbytes = keys * decoded_key_bytes(num_kv_heads, head_dim)
    held = predec_scratch.get_predec_scratch(nbytes, device)
    if held is None:
        raise RuntimeError(f"the decode scratch does not hold the {keys} keys it was asked about")
    k, v = held.view(torch.bfloat16).view(2, keys, num_kv_heads, head_dim)
    return k, v


class Demand(NamedTuple):
    decoded_keys: int  # bytes
    partials: int
    o_elems: int
    lse_elems: int


def _bytes(
    keys: int, part_rows: int, *, num_q_heads: int, num_kv_heads: int, head_dim: int
) -> Demand:
    lse = part_rows * num_q_heads
    return Demand(
        keys * decoded_key_bytes(num_kv_heads, head_dim), split_scratch.split_scratch_bytes(lse * head_dim, lse),
        lse * head_dim, lse,
    )  # fmt: skip


def _sizes(most: int) -> list[int]:
    """1, 2, 4, 8, ... and ``most``."""
    return [*(1 << i for i in range((most - 1).bit_length())), most]


def _steps(rows: int, keys: int, seqs: int):
    """Steps of up to ``seqs`` sequences, ``rows`` rows together and ``keys`` keys each: even ones, one long sequence
    beside short ones, and prompts from their first token."""
    for n in _sizes(seqs):
        for each in _sizes(max(1, rows // n)):
            for longest in _sizes(keys):
                if longest < each:
                    continue
                yield [each] * n, [longest] * n
                if n > 1:
                    yield [each] * n, [longest] + [each] * (n - 1)
                    long = min(longest, rows - n + 1)
                    yield [long] + [1] * (n - 1), [longest] * n
            if each <= keys:
                yield [each] * n, [each] * n


def demand(
    prices: choice.StoredPrices, *, max_num_batched_tokens: int, max_model_len: int, max_num_seqs: int, sms: int,
    limit: int | None = None, **geometry: int,
) -> Demand:  # fmt: skip
    """What launches of up to this many rows, keys to a sequence and sequences choose to take at these prices, with
    partials of at most ``limit`` bytes (:func:`partials_limit`)."""
    room_keys = predec_scratch_keys_for_deployment(max_model_len, None, max_num_seqs)
    limit = partials_limit(room_keys, **geometry) if limit is None else limit
    most = rows_within(limit, **geometry)
    held = rows = 0
    lib, out = choice.library(), choice.StoredChoice()
    tile = default_tile(geometry["head_dim"])[1]
    for q_lens, kv_lens in _steps(max_num_batched_tokens, max_model_len, max_num_seqs):
        ask = choice.StoredAsk(
            len(q_lens), geometry["num_q_heads"], geometry["num_kv_heads"], tile, -1, 1, sms, q_lens == kv_lens, 0,
            room_keys, most,
        )  # fmt: skip
        lib.stored(ask, prices, choice.int64s(q_lens), choice.int64s(kv_lens), out)
        # A step stands for those of more rows, up to the next one here, which is twice as large.
        part_rows = out.parts * min(2 * sum(q_lens) - 1, max_num_batched_tokens)
        if out.splits > MOST_PARTS or out.splits & (out.splits - 1):
            part_rows = min(part_rows, FEW_PART_ROWS)
        rows = max(rows, min(most, part_rows))
        if out.form == ONCE:
            held = max(held, min(room_keys, sum(kv_lens)))
    return _bytes(held, rows, **geometry)


def ceiling(
    *, max_num_batched_tokens: int, max_model_len: int, max_num_seqs: int, limit: int | None = None, **geometry: int,
) -> Demand:  # fmt: skip
    """The most :func:`demand` can be at any prices: for a plan made before a card has said what its launches cost."""
    room_keys = predec_scratch_keys_for_deployment(max_model_len, None, max_num_seqs)
    total = max_model_len * max_num_seqs
    tiles = -(-max_model_len // default_tile(geometry["head_dim"])[1])

    def part_rows(parts: int) -> int:
        parts = parts + 1 if total > room_keys else parts if parts > 1 else 0
        return parts * max_num_batched_tokens

    limit = partials_limit(room_keys, **geometry) if limit is None else limit
    usual = 1 << (min(MOST_PARTS, tiles).bit_length() - 1)
    rows = max(part_rows(usual), min(part_rows(min(FEW_ROWS_PARTS, tiles)), FEW_PART_ROWS))
    rows = min(rows, rows_within(limit, **geometry))
    return _bytes(min(room_keys, total), rows, **geometry)


def demand_for_deployment(
    *, device, k_bits: int, v_bits: int, k_pairs: bool, v_pairs: bool, **shape: int
) -> Demand:
    """:func:`demand` at this card's prices, which are measured where no earlier boot did."""
    from tkv.kernels.cuda.prefill.stored_prices import prices

    geometry = {n: shape[n] for n in ("num_q_heads", "num_kv_heads", "head_dim")}
    found = prices(
        device=device, k_bits=k_bits, v_bits=v_bits, k_pairs=k_pairs, v_pairs=v_pairs, **geometry
    )
    if found is None:  # a launch without prices takes no scratch
        return Demand(0, 0, 0, 0)
    return demand(
        found, sms=torch.cuda.get_device_properties(device).multi_processor_count, **shape
    )


def reserve(device, *, decoded_keys: int, o_elems: int, lse_elems: int, limit: int) -> None:
    """Hold this much for good. Of nothing, every launch decodes for itself and is not cut. ``limit`` is what the
    partials were planned within."""
    _LIMITS[device_key(device)] = limit
    predec_scratch.reserve_predec_scratch(decoded_keys, device)
    split_scratch.reserve_split_scratch_elems(
        o_elems=o_elems, lse_elems=lse_elems, device=device, boot=True
    )
