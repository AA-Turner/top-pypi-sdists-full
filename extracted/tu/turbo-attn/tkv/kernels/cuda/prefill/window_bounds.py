# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""The window a CuTe prefill is launched with, where a caller states one bound or none."""

from __future__ import annotations

#: Further than any key lies from a row. The kernel adds it to key positions in int32.
FAR = 1 << 30


def stated_window(
    causal: bool, left: int | None, right: int | None
) -> tuple[int | None, int | None]:
    """``(left, right)``: how many keys before and behind its own position a row sees, both stated or both None.

    The CUDA prefills read a bound of None or -1 as absent. The CuTe kernel has no such value: once one bound is
    stated it computes with both, and is built without the causal mask. An absent bound therefore gets the number
    that means the same: no limit, and on the right of a causal row the row itself."""
    left, right = (
        None if bound is None or int(bound) == -1 else int(bound) for bound in (left, right)
    )
    for bound in (left, right):
        if bound is not None and bound < 0:
            raise ValueError(
                f"turbo_prefill has no window bound {bound}: only the int8 prefill reads one below -1"
            )
    if left is None and right is None:
        return None, None
    if left is None:
        left = FAR
    if right is None:
        right = 0 if causal else FAR
    return left, right
