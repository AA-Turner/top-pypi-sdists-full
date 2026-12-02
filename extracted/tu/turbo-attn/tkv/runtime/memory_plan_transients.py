# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Estimate and report memory allocated outside the KV pool."

from __future__ import annotations

import logging
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from tkv.kernels.cuda.prefill.predec_scratch import (
    WALK_TILE_KEYS,
    predec_bytes_per_key,
    predec_scratch_bytes_for_deployment,
    predec_scratch_keys_for_deployment,
)
from tkv.runtime._autotune_ladder import (
    _AUTOTUNE_SPLITS,
    _AUTOTUNE_WIDE_SPLITS,
    splits_in_cell,
)
from tkv.runtime._autotune_sweep import _AUTOTUNE_SEQ_LEN_BUCKETS, _batch_grid
from tkv.runtime._autotune_warm import _scratch_n_pages

logger = logging.getLogger(__name__)

#: Floor of a captured OSCAR rotation buffer's row count
#: (``compress_store._oscar_apply`` / ``rotation._oscar_rotate``).
OSCAR_CAPTURE_MIN_ROWS = 64


def decode_partials_bytes(
    batch: int, splits: int, num_q_heads: int, head_dim: int, rows: int = 1
) -> int:
    "Return the bytes used by decode split-K partials."
    return 4 * int(batch) * int(splits) * int(rows) * int(num_q_heads) * (int(head_dim) + 2)


def decode_oscar_scratch_bytes(
    batch: int, num_q_heads: int, head_dim: int, rows: int = 1, itemsize: int = 2
) -> int:
    "Return the bytes used by OSCAR decode staging tensors."
    return 2 * int(batch) * int(rows) * int(num_q_heads) * int(head_dim) * int(itemsize)


def decode_partials_table_peak(
    table: Mapping[tuple[int, int], tuple], num_q_heads: int, head_dim: int, rows: int = 1
) -> int:
    "Return the peak decode partials size in a measured autotune table."
    peak = 0
    for (batch, _bucket), pick in table.items():
        peak = max(peak, decode_partials_bytes(batch, pick[1], num_q_heads, head_dim, rows))
    return peak


def decode_partials_worst_cell(max_num_seqs: int) -> tuple[int, int]:
    "Return the sweep-ladder batch and split counts with the largest product."
    best, cell = 0, (1, 1)
    for batch in _batch_grid(int(max_num_seqs)):
        for splits in (*_AUTOTUNE_SPLITS, *_AUTOTUNE_WIDE_SPLITS):
            if batch * splits > best and any(
                splits_in_cell(splits, batch, bucket) for bucket in _AUTOTUNE_SEQ_LEN_BUCKETS
            ):
                best, cell = batch * splits, (int(batch), int(splits))
    return cell


def decode_partials_ladder_ceiling(
    max_num_seqs: int, num_q_heads: int, head_dim: int, rows: int = 1
) -> int:
    "Return an upper bound on decode partials across the sweep ladder."
    batch, splits = decode_partials_worst_cell(max_num_seqs)
    return decode_partials_bytes(batch * splits, 1, num_q_heads, head_dim, rows)


def int8_q_scratch_bytes(
    total_q: int, num_q_heads: int, head_dim: int, batch: int, num_kv_heads: int
) -> int:
    "Return the scratch bytes required by int8 prefill."
    return (
        int(total_q) * int(num_q_heads) * int(head_dim)
        + 4 * int(total_q) * int(num_q_heads)
        + 4 * int(batch) * int(num_kv_heads)
    )


def oscar_capture_buffers_bytes(
    max_capture_rows: int,
    num_layers: int,
    num_q_heads: int,
    num_kv_heads: int,
    head_dim: int,
    itemsize: int = 2,
) -> int:
    "Return the bytes used by persistent OSCAR rotation buffers."
    rows = max(int(max_capture_rows), OSCAR_CAPTURE_MIN_ROWS)
    per_layer = (
        rows * int(head_dim) * int(itemsize) * (2 * int(num_kv_heads) + 2 * int(num_q_heads))
    )
    return int(num_layers) * per_layer


def mla_decompress_bytes(num_blocks: int, block_size: int, head_size: int) -> int:
    "Return the bytes used by the MLA fallback decode buffer."
    return int(num_blocks) * int(block_size) * int(head_size) * 2


def autotune_scratch_bytes(
    block_size: int, slot_elems: int, max_batch: int, elem_bytes: int = 1
) -> int:
    """The synthetic KV the boot sweep allocates and frees before capture
    (``_alloc_scratch_kv_cache``): :func:`_scratch_n_pages` pages, at most the
    sweep's scratch budget."""
    return (
        _scratch_n_pages(int(block_size), int(slot_elems), int(max_batch), int(elem_bytes))
        * int(block_size)
        * int(slot_elems)
        * int(elem_bytes)
    )


@dataclass(frozen=True)
class Transient:
    "Describe an allocation outside the KV pool and its lifetime."

    name: str
    nbytes: int
    when: str
    formula: str


@dataclass(frozen=True)
class TransientReport:
    """What :func:`unbudgeted_transients` found, by item."""

    items: tuple[Transient, ...]

    @property
    def persistent_bytes(self) -> int:
        """Bytes held for the process after capture."""
        return sum(t.nbytes for t in self.items if t.when == "after capture")

    @property
    def peak_per_call_bytes(self) -> int:
        "Return the largest per-call transient allocation size."
        return max((t.nbytes for t in self.items if t.when == "per call"), default=0)

    def describe(self) -> str:
        if not self.items:
            return "nothing"
        return "; ".join(
            f"{t.name} {t.nbytes / 2**20:.1f} MiB [{t.when}: {t.formula}]" for t in self.items
        )


def unbudgeted_transients(
    *,
    max_num_seqs: int,
    max_num_batched_tokens: int,
    num_q_heads: int,
    num_kv_heads: int,
    head_dim: int,
    num_layers: int,
    max_capture_rows: int | None = None,
    mtp_rows: int = 1,
    oscar: bool = False,
    int8_prefill: bool = False,
    decode_table: Mapping[tuple[int, int], tuple] | None = None,
    autotune_cache_shape: tuple[int, int, int] | None = None,
    activation_itemsize: int = 2,
) -> TransientReport:
    "Assemble the unbudgeted transient memory report for a deployment."
    h_q, h_kv, d = int(num_q_heads), int(num_kv_heads), int(head_dim)
    items: list[Transient] = []
    if decode_table:
        partials = decode_partials_table_peak(decode_table, h_q, d, mtp_rows)
        src = "max over the measured table of 4*B*S*M*H_q*(D+2)"
    else:
        partials = decode_partials_ladder_ceiling(max_num_seqs, h_q, d, mtp_rows)
        src = "ladder ceiling max(B*S)*4*M*H_q*(D+2), an upper bound before the table exists"
    items.append(Transient("decode_split_partials", partials, "per call", src))
    if oscar:
        items.append(
            Transient(
                "oscar_decode_staging",
                decode_oscar_scratch_bytes(max_num_seqs, h_q, d, mtp_rows, activation_itemsize),
                "per call",
                "if the store carries OSCAR: 2*B*M*H_q*D*itemsize (rotated Q, reduce output)",
            )
        )
        if max_capture_rows:
            items.append(
                Transient(
                    "oscar_capture_buffers",
                    oscar_capture_buffers_bytes(
                        max_capture_rows, num_layers, h_q, h_kv, d, activation_itemsize
                    ),
                    "after capture",
                    "if the store carries OSCAR: layers*max(rows,64)*D*itemsize*(2*H_kv+2*H_q)",
                )
            )
    if int8_prefill:
        items.append(
            Transient(
                "int8_q_scratch",
                int8_q_scratch_bytes(max_num_batched_tokens, h_q, d, max_num_seqs, h_kv),
                "per call",
                "T*H_q*D + 4*T*H_q + 4*B*H_kv, T=max_num_batched_tokens",
            )
        )
    if autotune_cache_shape is not None:
        bs, slot, elem = autotune_cache_shape
        items.append(
            Transient(
                "autotune_scratch",
                autotune_scratch_bytes(bs, slot, max_num_seqs, elem),
                "boot",
                "scratch pages * block_size * slot_elems * elem_bytes, capped at the sweep budget",
            )
        )
    return TransientReport(tuple(items))


def predec_arena_note(
    *, max_model_len: int, num_kv_heads: int, head_dim: int, max_num_seqs: int, window: int | None
) -> str:
    """One line naming the pre-decoded int8 arena's window and how a batch takes it."""
    keys = predec_scratch_keys_for_deployment(max_model_len, window, max_num_seqs)
    nbytes = predec_scratch_bytes_for_deployment(
        max_model_len=max_model_len,
        num_kv_heads=num_kv_heads,
        head_dim=head_dim,
        window=window,
        max_num_seqs=max_num_seqs,
    )
    return (
        f"pre-decode arena: window {keys} keys (min(max_num_seqs={max_num_seqs} x "
        f"max_model_len={max_model_len} in whole {WALK_TILE_KEYS}-key tiles, "
        f"TKV_PREFILL_INT8_PREDEC_WINDOW)), "
        f"{predec_bytes_per_key(num_kv_heads, head_dim)} B/key, {nbytes / 2**20:.1f} MiB; a "
        f"batch it cannot hold at once runs in sequence groups, each sequence pieced at the window"
    )


def log_unbudgeted_transients(
    report: TransientReport, notes: Iterable[str] = (), *, engine: str = ""
) -> None:
    """The boot log line, one INFO record for the report and one per note."""
    logger.info(
        "TKV memory allocated outside the KV pool and NOT booked (%s): %s",
        engine or "engine",
        report.describe(),
    )
    for note in notes:
        logger.info("TKV (%s): %s", engine or "engine", note)


__all__ = [
    "Transient",
    "TransientReport",
    "autotune_scratch_bytes",
    "decode_oscar_scratch_bytes",
    "decode_partials_bytes",
    "decode_partials_ladder_ceiling",
    "decode_partials_table_peak",
    "decode_partials_worst_cell",
    "int8_q_scratch_bytes",
    "log_unbudgeted_transients",
    "mla_decompress_bytes",
    "oscar_capture_buffers_bytes",
    "predec_arena_note",
    "unbudgeted_transients",
]
