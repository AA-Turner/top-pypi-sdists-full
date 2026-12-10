# SPDX-License-Identifier: Apache-2.0
"""The autotune fingerprint's table-grid part.

The tensor-core decode bodies stage a scalar side whose table is fp16-exact
once scaled as one term, and an fp32 table as three
(``exact_table_one_term`` in ``_turbo_attn_decode_mma_wide.cuh``). The same
binary serves both, at very different costs, so the boot sweep's pick between
bodies and split counts depends on the table. A table measured with one kind
must not be served to the other: the fingerprint names the scalar sides that
take the one-term arm. Empty when none does, so fp32 tables keep their keys.
"""

from __future__ import annotations

import weakref
from typing import Any

import torch

#: ``id(table)`` -> (weakref to the table, its version counter, the answer). The
#: fingerprint is read on every MTP pick, and a pick is resolved while a decode
#: graph is being recorded, where a device-to-host copy is refused: the answer
#: for a table is read from the device once, on the first (uncaptured) step that
#: asks, and an in-place write or a replaced table asks again.
_ONE_TERM_MEMO: dict[int, tuple[weakref.ref, int, bool]] = {}


def one_term_table(table: torch.Tensor) -> bool:
    """Whether every entry of ``table``, scaled as the decode bodies scale it
    (by the power of two landing its largest magnitude in [2^14, 2^15)), is an
    fp16 value. The host twin of ``exact_table_one_term``."""
    key = id(table)
    hit = _ONE_TERM_MEMO.get(key)
    if hit is not None and hit[0]() is table and hit[1] == table._version:
        return hit[2]
    answer = _one_term_table(table)
    _ONE_TERM_MEMO[key] = (
        weakref.ref(table, lambda _r, key=key: _ONE_TERM_MEMO.pop(key, None)),
        table._version,
        answer,
    )
    return answer


def _one_term_table(table: torch.Tensor) -> bool:
    t = table.detach().float().reshape(-1).cpu()
    if t.numel() == 0 or not bool(torch.isfinite(t).all()):
        return False
    mx = float(t.abs().max())
    if mx == 0.0:
        return True
    _m, e = torch.frexp(torch.tensor(mx, dtype=torch.float32))
    e = min(126, max(-125, int(e)))
    scaled = t * (2.0 ** (15 - e))
    return bool(torch.equal(scaled.half().float(), scaled))


def table_grid_fingerprint_fields(core: Any) -> tuple:
    """``()`` unless a scalar side's table takes the one-term arm; then
    ``("tables16", <sides>)``."""
    ops = getattr(core, "_ops", None)
    if ops is None:
        return ()
    sides = ""
    for side in ("k", "v"):
        if bool(getattr(ops, f"vq_mode_{side}", False)):
            continue
        table = getattr(ops, f"{side}_centroids", None)
        if isinstance(table, torch.Tensor) and one_term_table(table):
            sides += side
    return ("tables16", sides) if sides else ()
